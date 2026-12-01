"""Petit service local de mesures matérielles pour le fond d'écran Lively « Maison · verre dépoli ».

GET  http://127.0.0.1:8766/stats        -> JSON (valeurs actuelles, pics, historique 120 s)
POST http://127.0.0.1:8766/reset-peaks  -> remet les pics à zéro
GET  /media/art, POST /media/{toggle,next,prev} -> lecture en cours sur le PC

Configuration optionnelle : sysmon.config.json à côté de ce script (voir sysmon.config.example.json).

Sources : psutil (CPU, RAM, disques, réseau), nvidia-smi (GPU),
          HWiNFO "Gadget" (registre HKCU\\Software\\HWiNFO64\\VSB) si activé, pour la température CPU etc.
"""
import json
import os
import re
import subprocess
import threading
import time
import winreg
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sysmon.config.json")
try:
    with open(CONFIG_PATH, encoding="utf-8") as _f:
        CONFIG = json.load(_f)
except (OSError, ValueError):
    CONFIG = {}

PORT = int(CONFIG.get("port", 8766))

# Noms des valeurs HWiNFO à lire (expressions régulières, insensibles à la casse).
# Ajustables dans sysmon.config.json > "hwinfo" si ta carte mère / ton GPU les nomme autrement.
HW = {
    "cpu_temp": r"Tctl|Tdie|CPU Package|CPU \(Tctl",
    "cpu_clock": r"Core Clocks \(avg\)|Average Effective Clock|Core Effective Clocks",
    "cpu_power": r"CPU Package Power|CPU PPT",
    "gpu_sensor": r"GPU \[#|NVIDIA|GeForce|Radeon",          # nom du capteur (groupe) du GPU dans HWiNFO
    "gpu_load": r"GPU (Core )?(Load|Utilization)|GPU D3D Usage",
    "gpu_temp": r"^GPU Temperature$",
    "gpu_power": r"^GPU Power$|Total Board Power|GPU PPT|^GPU Power \(Total\)",
    "gpu_clock": r"^GPU Clock$",
    "gpu_vram": r"GPU Memory Allocated|GPU D3D Memory Dedicated",
    "gpu_fan": r"^GPU Fan\d*$",
    "pump": r"Pump|Pompe|AIO",
    "cpu_fan": r"CPU",
}
HW.update(CONFIG.get("hwinfo") or {})
HIST = 120
NO_WINDOW = 0x08000000

lock = threading.Lock()
data = {"cpu": {}, "gpu": {}, "ram": {}, "disk": {}, "net": {}, "hwinfo": [], "uptime": 0}
hist = {k: deque(maxlen=HIST) for k in ("cpu", "gpu", "ram", "disk_r", "disk_w", "net_down", "net_up", "cpu_temp", "gpu_temp",
                                         "cpu_power", "gpu_power", "srv_cpu", "srv_net_down", "srv_net_up")}
peaks = {}
peaks_since = time.time()


def peak(name, value):
    if value is None:
        return
    p = peaks.get(name)
    if p is None or value > p["v"]:
        peaks[name] = {"v": value, "t": time.time()}


def cpu_name():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
    except OSError:
        return ""


CPU_NAME = cpu_name()


# ---------------- GPU : nvidia-smi en continu (un seul processus) ----------------
GPU_FIELDS = ["name", "utilization.gpu", "temperature.gpu", "memory.used", "memory.total",
              "power.draw", "clocks.gr", "fan.speed"]


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def gpu_loop():
    while True:
        try:
            proc = subprocess.Popen(
                ["nvidia-smi", "--query-gpu=" + ",".join(GPU_FIELDS), "--format=csv,noheader,nounits", "-lms", "1000"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=NO_WINDOW)
            for line in proc.stdout:
                parts = [p.strip() for p in line.split(",")]
                if len(parts) != len(GPU_FIELDS):
                    continue
                g = {"name": parts[0], "load": num(parts[1]), "temp": num(parts[2]),
                     "vram_used": num(parts[3]), "vram_total": num(parts[4]),
                     "power": num(parts[5]), "clock": num(parts[6]), "fan": num(parts[7])}
                with lock:
                    data["nv"] = g
        except FileNotFoundError:
            with lock:
                data["nv"] = {"error": "nvidia-smi introuvable"}
            return
        except Exception:
            pass
        time.sleep(5)


# ---------------- HWiNFO Gadget (registre) ----------------
def read_hwinfo():
    out = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\HWiNFO64\VSB") as k:
            vals = {}
            i = 0
            while True:
                try:
                    n, v, _ = winreg.EnumValue(k, i)
                except OSError:
                    break
                vals[n] = v
                i += 1
        idx = sorted({int(m.group(1)) for n in vals for m in [re.match(r"Label(\d+)$", n)] if m})
        for j in idx:
            out.append({"sensor": vals.get(f"Sensor{j}", ""), "label": vals.get(f"Label{j}", ""),
                        "value": vals.get(f"Value{j}", ""), "raw": num(str(vals.get(f"ValueRaw{j}", "")).replace(",", "."))})
    except OSError:
        pass
    return out


def pick(hw, pattern, sensor=None):
    for h in hw:
        if sensor and not re.search(sensor, h["sensor"], re.I):
            continue
        if re.search(pattern, h["label"], re.I) and h["raw"] is not None:
            return h["raw"]
    return None


def pick_all(hw, pattern, sensor=None):
    return [h["raw"] for h in hw if h["raw"] is not None and re.search(pattern, h["label"], re.I)
            and (not sensor or re.search(sensor, h["sensor"], re.I))]


def drive_activity(hw):
    out = {}
    for h in hw:
        m = re.search(r"\[([A-Z]:)", h["sensor"])
        if m and re.search(r"Total Activity", h["label"], re.I) and h["raw"] is not None:
            out[m.group(1)] = h["raw"]
    return out


# ---------------- Homeserver : script de mesure envoyé par SSH, exécuté en mémoire ----------------
SRV_CFG = CONFIG.get("server") or {}
SSH_HOST = SRV_CFG.get("ssh_host") or ""        # alias ~/.ssh/config avec clé (connexion sans mot de passe)
SRV_MOUNTS = SRV_CFG.get("mounts") or [{"path": "/", "label": "Système"}]
SRV_PROBE = r'''
import glob, json, os, re, socket, subprocess, threading, time
def rd(p):
    try:
        with open(p) as f: return f.read()
    except OSError: return ""
def cpu_times():
    out = []
    for l in rd("/proc/stat").splitlines():
        if l.startswith("cpu"):
            v = list(map(int, l.split()[1:8])); out.append((sum(v), v[3] + v[4]))
    return out
def iface():
    for l in rd("/proc/net/route").splitlines()[1:]:
        f = l.split()
        if len(f) > 1 and f[1] == "00000000": return f[0]
    return "eth0"
IF = iface()
def net():
    for l in rd("/proc/net/dev").splitlines():
        if l.strip().startswith(IF + ":"):
            f = l.split(":", 1)[1].split(); return int(f[0]), int(f[8])
    return 0, 0
def dio():
    r = w = 0
    for l in rd("/proc/diskstats").splitlines():
        f = l.split()
        if len(f) > 9 and re.fullmatch(r"nvme\d+n\d+|sd[a-z]", f[2]): r += int(f[5]); w += int(f[9])
    return r * 512, w * 512
def temps():
    t = {}
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        v = rd(h + "/temp1_input").strip()
        if v: t[rd(h + "/name").strip()] = int(v) / 1000
    return t
cpu_name = next((l.split(":", 1)[1].strip() for l in rd("/proc/cpuinfo").splitlines() if l.startswith("model name")), "")
slow = {"fs": [], "docker": {}}
def slow_loop():
    while True:
        try:
            o = subprocess.run(["timeout", "5", "df", "-B1", "--output=target,size,used"] + __MOUNTS__, capture_output=True, text=True).stdout
            fs = []
            for l in o.splitlines()[1:]:
                f = l.split()
                if len(f) == 3 and int(f[1]) > 0: fs.append({"mount": f[0], "size": int(f[1]), "used": int(f[2]), "pct": round(int(f[2]) / int(f[1]) * 100, 1)})
            slow["fs"] = fs
            st = subprocess.run(["docker", "ps", "-a", "--format", "{{.State}}"], capture_output=True, text=True).stdout.split()
            top = []
            for l in subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}"], capture_output=True, text=True).stdout.splitlines():
                n, c, m = (l.split("|") + ["", "", ""])[:3]
                try: top.append({"name": n, "cpu": float(c.rstrip("%")), "mem": m.split("/")[0].strip()})
                except ValueError: pass
            top.sort(key=lambda x: -x["cpu"])
            slow["docker"] = {"running": st.count("running"), "total": len(st), "top": top[:4]}
        except Exception as e:
            slow["err"] = str(e)
        time.sleep(20)
threading.Thread(target=slow_loop, daemon=True).start()
pc, pn, pd, pt = cpu_times(), net(), dio(), time.time()
while True:
    time.sleep(2)
    c, n, d, t = cpu_times(), net(), dio(), time.time()
    dt = max(t - pt, 0.001)
    pcts = [round(100 * (1 - (b[1] - a[1]) / max(b[0] - a[0], 1)), 1) for a, b in zip(pc, c)]
    mi = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in rd("/proc/meminfo").splitlines() if l.split()[1:2] and l.split()[1].isdigit()}
    tp = temps()
    print(json.dumps({"host": socket.gethostname(), "cpu_name": cpu_name, "cpu": pcts[0], "cores": pcts[1:],
        "load": [float(x) for x in rd("/proc/loadavg").split()[:3]],
        "mem": {"total": mi.get("MemTotal", 0), "used": mi.get("MemTotal", 0) - mi.get("MemAvailable", 0)},
        "temp": {"cpu": tp.get("coretemp") or tp.get("k10temp") or tp.get("cpu_thermal"), "nvme": tp.get("nvme")},
        "net": {"down": (n[0] - pn[0]) / dt / 1e6, "up": (n[1] - pn[1]) / dt / 1e6},
        "disk": {"read": (d[0] - pd[0]) / dt / 1e6, "write": (d[1] - pd[1]) / dt / 1e6},
        "uptime": float(rd("/proc/uptime").split()[0]), "fs": slow["fs"], "docker": slow["docker"]}), flush=True)
    pc, pn, pd, pt = c, n, d, t
'''


def ssh_exe():
    import shutil
    return shutil.which("ssh") or r"C:\Program Files\Git\usr\bin\ssh.exe"


def srv_loop():
    import os
    env = dict(os.environ, HOME=os.environ.get("USERPROFILE", ""))
    delay = 5
    while True:
        try:
            proc = subprocess.Popen([ssh_exe(), "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=10",
                                     "-o", "ServerAliveCountMax=3", SSH_HOST, "python3 -u -"],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    text=True, creationflags=NO_WINDOW, env=env)
            proc.stdin.write(SRV_PROBE.replace("__MOUNTS__", json.dumps([m["path"] for m in SRV_MOUNTS])))
            proc.stdin.close()
            for line in proc.stdout:
                try:
                    s = json.loads(line)
                except ValueError:
                    continue
                s["ts"] = time.time()
                labels = {m["path"]: m.get("label") for m in SRV_MOUNTS}
                for f in s.get("fs", []):
                    f["label"] = labels.get(f["mount"])
                delay = 5
                with lock:
                    data["srv"] = s
                    hist["srv_cpu"].append(s["cpu"])
                    hist["srv_net_down"].append(round(s["net"]["down"], 3))
                    hist["srv_net_up"].append(round(s["net"]["up"], 3))
                    for k, v in (("srv_cpu", s["cpu"]), ("srv_temp", s["temp"].get("cpu")), ("srv_net_down", s["net"]["down"]),
                                 ("srv_net_up", s["net"]["up"]),
                                 ("srv_ram", s["mem"]["used"] / s["mem"]["total"] * 100 if s["mem"]["total"] else None)):
                        peak(k, v)
            proc.wait()
        except Exception:
            pass
        time.sleep(delay)
        delay = min(delay * 2, 60)


# ---------------- boucle principale ----------------
def main_loop():
    psutil.cpu_percent(percpu=True)
    last_disk, last_net, last_t = psutil.disk_io_counters(), psutil.net_io_counters(), time.time()
    usage, usage_t = [], 0
    while True:
        time.sleep(1)
        now = time.time()
        dt = max(now - last_t, 0.001)
        cores = psutil.cpu_percent(percpu=True)
        cpu = sum(cores) / len(cores) if cores else 0
        vm = psutil.virtual_memory()
        d, n = psutil.disk_io_counters(), psutil.net_io_counters()
        r = (d.read_bytes - last_disk.read_bytes) / dt / 1e6
        w = (d.write_bytes - last_disk.write_bytes) / dt / 1e6
        down = (n.bytes_recv - last_net.bytes_recv) / dt / 1e6
        up = (n.bytes_sent - last_net.bytes_sent) / dt / 1e6
        last_disk, last_net, last_t = d, n, now

        if now - usage_t > 15:
            usage = []
            for p in psutil.disk_partitions():
                if "fixed" not in p.opts and not p.fstype:
                    continue
                try:
                    u = psutil.disk_usage(p.mountpoint)
                    usage.append({"mount": p.mountpoint.rstrip("\\"), "used": u.used, "total": u.total, "pct": u.percent})
                except OSError:
                    pass
            usage_t = now

        hw = read_hwinfo()
        cpu_temp = pick(hw, HW["cpu_temp"])
        cpu_clock = pick(hw, HW["cpu_clock"])
        cpu_power = pick(hw, HW["cpu_power"])
        nv = HW["gpu_sensor"]
        rpm = pick_all(hw, HW["gpu_fan"], nv)
        rpm = [v for v in rpm if v > 100] or rpm  # ignore les doublons en %
        # ventilateurs : toutes les valeurs HWiNFO en tr/min, classées CPU / GPU / boîtier
        fans = []
        for h in hw:
            if h["raw"] is None or not str(h["value"]).strip().upper().endswith("RPM"):
                continue
            grp = ("gpu" if re.search(nv, h["sensor"], re.I) else "pump" if re.search(HW["pump"], h["label"], re.I)
                   else "cpu" if re.search(HW["cpu_fan"], h["label"], re.I) else "case")
            fans.append({"group": grp, "label": h["label"], "rpm": h["raw"]})
        acts = drive_activity(hw)
        for dr in usage:
            dr["act"] = acts.get(dr["mount"])

        with lock:
            g = dict(data.get("nv", {}))
            if not g.get("name") or g.get("error"):
                # pas de nvidia-smi (GPU AMD / Intel) : tout vient de HWiNFO
                gs = next((h["sensor"] for h in hw if re.search(nv, h["sensor"], re.I)), "")
                g = {"name": re.sub(r"^GPU \[#\d+\]:\s*", "", gs).strip(" :"), "load": pick(hw, HW["gpu_load"], nv),
                     "temp": pick(hw, HW["gpu_temp"], nv), "clock": pick(hw, HW["gpu_clock"], nv),
                     "vram_used": pick(hw, HW["gpu_vram"], nv), "vram_total": None, "fan": None}
            hw_gpu_power = pick(hw, HW["gpu_power"], nv)
            if hw_gpu_power is not None:
                g["power"] = hw_gpu_power
            g["hv_volt"] = pick(hw, r"12VHPWR Voltage", nv)
            g["hv_power"] = pick(hw, r"12VHPWR Power", nv)
            g["mem_clock"] = pick(hw, r"GPU Memory Clock", nv)
            g["fan_rpm"] = round(sum(rpm) / len(rpm)) if rpm and max(rpm) > 100 else None
            data["gpu"] = g
            data["cpu"] = {"name": CPU_NAME, "load": round(cpu, 1), "cores": [round(c) for c in cores], "temp": cpu_temp,
                           "clock": cpu_clock, "power": cpu_power}
            data["ram"] = {"used": vm.used, "total": vm.total, "pct": vm.percent}
            data["disk"] = {"read": round(r, 2), "write": round(w, 2), "drives": usage}
            data["net"] = {"down": round(down, 3), "up": round(up, 3)}
            data["hwinfo"] = hw
            data["fans"] = fans
            for grp in ("cpu", "gpu", "pump"):
                rpms = [f["rpm"] for f in fans if f["group"] == grp]
                if rpms:
                    peak(grp + "_fan", max(rpms))
            data["uptime"] = int(now - psutil.boot_time())
            vram_pct = (g.get("vram_used") or 0) / g["vram_total"] * 100 if g.get("vram_total") else None
            for k, v in (("cpu", cpu), ("gpu", g.get("load")), ("ram", vm.percent), ("disk_r", r), ("disk_w", w),
                         ("net_down", down), ("net_up", up), ("cpu_temp", cpu_temp), ("gpu_temp", g.get("temp")),
                         ("cpu_power", cpu_power), ("gpu_power", g.get("power"))):
                hist[k].append(None if v is None else round(v, 2))
            for k, v in (("cpu", cpu), ("cpu_temp", cpu_temp), ("cpu_power", cpu_power), ("gpu", g.get("load")),
                         ("gpu_temp", g.get("temp")), ("gpu_power", g.get("power")), ("gpu_fan_pct", g.get("fan")), ("vram", vram_pct),
                         ("ram", vm.percent), ("disk_r", r), ("disk_w", w), ("net_down", down), ("net_up", up)):
                peak(k, v)


# ---------- lecture en cours sur le PC (contrôles média de Windows : Spotify, navigateur, etc.) ----------
media_art = {"h": None, "bytes": b"", "type": "image/png"}
media_loop_ref = {"loop": None, "mgr": None}
APP_NAMES = {"spotify": "Spotify", "chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "vlc": "VLC",
             "zunemusic": "Lecteur multimédia", "music.ui": "Musique", "applemusic": "Apple Music", "deezer": "Deezer",
             "tidal": "Tidal", "foobar": "foobar2000", "plex": "Plex"}


def app_name(aumid):
    low = (aumid or "").lower()
    for k, v in APP_NAMES.items():
        if k in low:
            return v
    return ""


async def media_pick(mgr):
    best = None
    for se in mgr.get_sessions():
        st = int(se.get_playback_info().playback_status)  # 4 = lecture, 5 = pause
        rank = 2 if st == 4 else 1 if st == 5 else 0
        if rank and (best is None or rank > best[0]):
            best = (rank, se, st)
    return best


async def media_once(mgr):
    from winrt.windows.storage.streams import Buffer, InputStreamOptions
    best = await media_pick(mgr)
    if not best:
        with lock:
            data["pc_media"] = None
        return
    _, se, st = best
    pr = await se.try_get_media_properties_async()
    tl = se.get_timeline_properties()
    key = f"{pr.title}|{pr.artist}|{pr.album_title}"
    if pr.thumbnail and media_art["h"] != key:
        try:
            stream = await pr.thumbnail.open_read_async()
            buf = Buffer(stream.size)
            await stream.read_async(buf, stream.size, InputStreamOptions.READ_AHEAD)
            raw = bytes(memoryview(buf))
            media_art.update(h=key, bytes=raw, type="image/png" if raw[:4] == b"\x89PNG" else "image/jpeg")
        except Exception:
            media_art.update(h=key, bytes=b"")
    elif not pr.thumbnail:
        media_art.update(h=key, bytes=b"")
    dur = tl.end_time.total_seconds() if tl.end_time else 0
    pos = tl.position.total_seconds() if tl.position else 0
    try:
        upd = tl.last_updated_time.timestamp()
    except Exception:
        upd = time.time()
    with lock:
        data["pc_media"] = {
            "app": app_name(se.source_app_user_model_id), "title": pr.title, "artist": pr.artist, "album": pr.album_title,
            "playing": st == 4, "pos": pos, "dur": dur, "upd": upd if 0 < upd <= time.time() + 5 else time.time(),
            "art": str(abs(hash(key)) % 10 ** 9) if media_art["bytes"] else None,
        }


def media_loop():
    import asyncio
    try:
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MM
    except Exception:
        return  # module absent : pas de musique PC, le reste fonctionne

    async def run():
        mgr = await MM.request_async()
        media_loop_ref["mgr"] = mgr
        while True:
            try:
                await media_once(mgr)
            except Exception:
                pass
            await asyncio.sleep(1)

    loop = asyncio.new_event_loop()
    media_loop_ref["loop"] = loop
    loop.run_until_complete(run())


def media_cmd(cmd):
    import asyncio
    loop, mgr = media_loop_ref["loop"], media_loop_ref["mgr"]
    if not loop or not mgr:
        return False

    async def go():
        best = await media_pick(mgr)
        if not best:
            return False
        se = best[1]
        fn = {"toggle": se.try_toggle_play_pause_async, "next": se.try_skip_next_async, "prev": se.try_skip_previous_async}[cmd]
        ok = await fn()
        await asyncio.sleep(0.25)
        await media_once(mgr)
        return ok

    return asyncio.run_coroutine_threadsafe(go(), loop).result(timeout=5)


# Lively (WebView2) sert le fond d'écran sous un hôte virtuel du type https://42633d45707de1b6.localhost :
# tout *.localhost pointe obligatoirement vers la machine elle-même, donc on l'accepte.
LOCAL_ORIGIN = re.compile(r"^(null|file://|https?://(([a-z0-9-]+\.)*localhost|127\.0\.0\.1)(:\d+)?)$")


class Handler(BaseHTTPRequestHandler):
    # Seule la page du fond d'écran (fichier local : Origin « null ») ou une page servie en local peut lire et commander
    # le service. L'en-tête Host est vérifié contre le DNS rebinding (un site qui se ferait passer pour 127.0.0.1).
    def _allowed(self):
        host = (self.headers.get("Host") or "").lower()
        origin = self.headers.get("Origin")
        if host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}") or (origin is not None and not LOCAL_ORIGIN.match(origin)):
            self.send_response(403); self.send_header("Content-Length", "0"); self.end_headers()
            return False
        return True

    def _head(self, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin") or "null")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def do_OPTIONS(self):
        if self._allowed():
            self._head(204)

    def do_GET(self):
        if not self._allowed():
            return
        if self.path.startswith("/media/art"):
            if not media_art["bytes"]:
                self._head(404); return
            self.send_response(200)
            self.send_header("Content-Type", media_art["type"])
            self.send_header("Cache-Control", "max-age=86400")
            self.end_headers()
            self.wfile.write(media_art["bytes"]); return
        if self.path.split("?")[0] != "/stats":
            self._head(404); return
        with lock:
            body = dict({k: v for k, v in data.items() if k != "nv"}, hist={k: list(v) for k, v in hist.items()}, peaks=peaks, peaks_since=peaks_since)
            if "srv" in data:
                body["srv_age"] = round(time.time() - data["srv"]["ts"], 1)
            out = json.dumps(body).encode()
        self._head()
        self.wfile.write(out)

    def do_POST(self):
        global peaks_since
        if not self._allowed():
            return
        if self.path.startswith("/media/"):
            cmd = self.path.split("/")[2]
            if cmd not in ("toggle", "next", "prev"):
                self._head(404); return
            try:
                ok = media_cmd(cmd)
            except Exception:
                ok = False
            self._head()
            self.wfile.write(json.dumps({"ok": bool(ok)}).encode()); return
        if self.path != "/reset-peaks":
            self._head(404); return
        with lock:
            peaks.clear()
            peaks_since = time.time()
        self._head()
        self.wfile.write(b'{"ok":true}')

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False   # Windows : une 2e instance ne peut pas partager le port


if __name__ == "__main__":
    # Lancé à l'ouverture de session puis toutes les 5 min par la tâche planifiée : s'il tourne déjà, on s'arrête.
    import socket
    with socket.socket() as probe:
        probe.settimeout(0.5)
        if probe.connect_ex(("127.0.0.1", PORT)) == 0:
            raise SystemExit(0)
    threading.Thread(target=gpu_loop, daemon=True).start()
    threading.Thread(target=main_loop, daemon=True).start()
    data["srv_enabled"] = bool(SSH_HOST)
    if SSH_HOST:
        threading.Thread(target=srv_loop, daemon=True).start()
    threading.Thread(target=media_loop, daemon=True).start()
    Server(("127.0.0.1", PORT), Handler).serve_forever()
