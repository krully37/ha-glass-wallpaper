"""Coût GPU et CPU des fonds Lively (ou d'une autre arborescence de processus).

  python mesure.py [--secondes 20] [--repete 1] [--pid PID ...] [--json]

GPU : compteurs Windows « GPU Engine » (3D + Compute), en % du temps de la carte, par processus.
Le % dépend de la fréquence du GPU : « GPU norm. » le ramène à la fréquence maximale de la carte.
CPU : % d'un seul cœur, somme de tous les processus du fond (lecteur Lively + WebView2).
« dwm » est le coût du bureau entier (fonds + fenêtres), donné pour comparaison.
"""
import argparse, collections, ctypes, json, re, subprocess, sys, threading, time
from ctypes import wintypes
import psutil

pdh = ctypes.windll.pdh
FMT = 0x200 | 0x8000   # double, sans plafond à 100


class VAL(ctypes.Structure):
    _fields_ = [("status", wintypes.DWORD), ("v", ctypes.c_double)]


class ITEM(ctypes.Structure):
    _fields_ = [("name", wintypes.LPWSTR), ("val", VAL)]


class Pdh:
    def __init__(self, path):
        self.q, self.c = ctypes.c_void_p(), ctypes.c_void_p()
        pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q))
        rc = pdh.PdhAddEnglishCounterW(self.q, path, None, ctypes.byref(self.c))
        if rc:
            sys.exit(f"compteur indisponible {path} : {rc & 0xffffffff:#x}")

    def collect(self):
        pdh.PdhCollectQueryData(self.q)

    def items(self):
        size, n = wintypes.DWORD(), wintypes.DWORD()
        pdh.PdhGetFormattedCounterArrayW(self.c, FMT, ctypes.byref(size), ctypes.byref(n), None)
        buf = ctypes.create_string_buffer(size.value or 1)
        if pdh.PdhGetFormattedCounterArrayW(self.c, FMT, ctypes.byref(size), ctypes.byref(n), buf):
            return []
        arr = ctypes.cast(buf, ctypes.POINTER(ITEM))
        return [(arr[i].name, arr[i].val.v) for i in range(n.value) if arr[i].val.status in (0, 1)]


def tree(pid):
    p = psutil.Process(pid)
    return [p] + p.children(recursive=True)


def lively_groups():
    out = {}
    for p in psutil.process_iter(["name", "cmdline"]):
        if p.info["name"] == "Lively.Player.WebView2.exe":
            m = re.search(r"wallpapers[\\/]([^\\/]+)[\\/]", " ".join(p.info["cmdline"] or []))
            out[m.group(1) if m else f"fond {p.pid}"] = tree(p.pid)
    return out


def cpu(procs):
    t = {}
    for p in procs:
        try:
            c = p.cpu_times(); t[p.pid] = c.user + c.system
        except psutil.Error:
            pass
    return t


def role(p):
    try: m = re.search(r"--type=([\w-]+)", " ".join(p.cmdline()))
    except psutil.Error: return "?"
    return m.group(1) if m else "hôte"


def foreground():
    u = ctypes.windll.user32; pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
    try: return psutil.Process(pid.value).name()
    except psutil.Error: return "?"


def mesure(secs, groups):
    clocks, fg, stop = [], collections.Counter(), threading.Event()
    smi = subprocess.Popen(["nvidia-smi", "--query-gpu=clocks.gr,clocks.max.gr,utilization.gpu", "--format=csv,noheader,nounits", "-lms", "500"],
                           stdout=subprocess.PIPE, text=True, creationflags=0x08000000)
    threading.Thread(target=lambda: [clocks.append([float(x) for x in l.split(",")]) for l in smi.stdout], daemon=True).start()
    def watch():
        while not stop.wait(0.5): fg[foreground()] += 1
    threading.Thread(target=watch, daemon=True).start()
    q = Pdh(r"\GPU Engine(*)\Utilization Percentage")
    gpu, par_type, parts = collections.defaultdict(float), collections.defaultdict(float), 0
    q.collect(); t0 = time.perf_counter(); c0 = {g: cpu(p) for g, p in groups.items()}
    n = max(1, round(secs / 2))                       # tranches de 2 s : une tranche sans aucune donnée est ignorée
    for _ in range(n):
        time.sleep(secs / n); q.collect(); its = q.items()
        if not any(v > 0 for _, v in its): continue
        parts += 1
        for name, v in its:
            m = re.match(r"pid_(\d+)_.*engtype_(.*)", name)
            if not m: continue
            if m.group(2) in ("3D", "Compute", "Compute_0", "Compute_1"): gpu[int(m.group(1))] += v
            par_type[(int(m.group(1)), m.group(2))] += v
    for d in (gpu, par_type):
        for key in d: d[key] /= max(1, parts)
    t1 = time.perf_counter(); c1 = {g: cpu(p) for g, p in groups.items()}
    smi.terminate(); stop.set()
    mhz = sum(c[0] for c in clocks) / max(1, len(clocks)); mx = clocks[0][1] if clocks else mhz or 1
    k = mhz / mx
    res = {"mhz": round(mhz), "gpu_total": round(sum(c[2] for c in clocks) / max(1, len(clocks)), 1), "devant": fg.most_common(2), "groupes": {}}
    for g, procs in groups.items():
        cp = sum(c1[g].get(p, 0) - c0[g][p] for p in c0[g] if p in c1[g]) / (t1 - t0) * 100
        gp = sum(gpu.get(p.pid, 0) for p in procs)
        roles = collections.defaultdict(float)
        for p in procs:
            if p.pid in c0[g] and p.pid in c1[g]: roles[role(p)] += (c1[g][p.pid] - c0[g][p.pid]) / (t1 - t0) * 100
        autre = {t: round(sum(par_type.get((p.pid, t), 0) for p in procs), 2) for t in {t for _, t in par_type}}
        res["groupes"][g] = {"gpu": round(gp, 2), "gpu_norm": round(gp * k, 2), "cpu": round(cp, 1), "cpu_par_role": {r: round(v, 1) for r, v in roles.items() if v >= .1}, "moteurs": {t: v for t, v in autre.items() if v > .05}}
    return res


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--secondes", type=float, default=20); a.add_argument("--repete", type=int, default=1)
    a.add_argument("--pid", type=int, nargs="*"); a.add_argument("--json", action="store_true"); a = a.parse_args()
    groups = {str(p): tree(p) for p in a.pid} if a.pid else lively_groups()
    dwm = [p for p in psutil.process_iter(["name"]) if p.info["name"] == "dwm.exe"]
    groups["dwm"] = dwm
    for _ in range(a.repete):
        r = mesure(a.secondes, groups)
        if a.json: print(json.dumps(r, ensure_ascii=False)); continue
        print(f"GPU {r['mhz']} MHz, charge totale {r['gpu_total']} %, devant : {r['devant']}")
        for g, v in r["groupes"].items(): print(f"  {g:12} GPU {v['gpu']:6.2f} %  norm. {v['gpu_norm']:6.2f} %  CPU {v['cpu']:6.1f} % d'un cœur  {v['cpu_par_role']}")
