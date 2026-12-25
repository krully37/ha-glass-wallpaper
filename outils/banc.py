"""Banc d'essai : charge une page de fond dans Edge (même moteur que WebView2), applique des variantes CSS/JS
et mesure chacune. La fenêtre est posée derrière toutes les autres, sans prendre le focus.

  python banc.py page.html variantes.json [--secondes 8] [--config config.js] [--ecran -2560,0,2560,1440] [--capture dossier]
variantes.json : {"nom": {"css": "...", "js": "..."}}. Le fichier de config (jeton) n'est servi que sur 127.0.0.1.
"""
import argparse, asyncio, base64, ctypes, http.server, json, os, shutil, subprocess, tempfile, threading, time, urllib.request
from ctypes import wintypes
from pathlib import Path
import psutil, websockets
import mesure

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
u32 = ctypes.windll.user32


def serve(page, config):
    root = Path(page).resolve().parent
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(s, *a): super().__init__(*a, directory=str(root))
        def translate_path(s, p):
            p = p.split("?")[0]
            if p == "/config.js" and config: return str(config)
            if p == "/": return str(Path(page).resolve())
            return super().translate_path(p)
        def end_headers(s): s.send_header("Cache-Control", "no-store"); super().end_headers()
        def log_message(s, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def place(pids, x, y, w, h):
    """Zone cliente = écran entier, fenêtre au fond de la pile."""
    found = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hw, _):
        pid = wintypes.DWORD(); u32.GetWindowThreadProcessId(hw, ctypes.byref(pid))
        c = ctypes.create_unicode_buffer(64); u32.GetClassNameW(hw, c, 64)
        if pid.value in pids and c.value.startswith("Chrome_WidgetWin") and u32.IsWindowVisible(hw): found.append(hw)
        return True
    u32.EnumWindows(cb, 0)
    for hw in found: u32.SetWindowPos(wintypes.HWND(hw), wintypes.HWND(1), x, y, w, h, 0x10)
    return found


class Cdp:
    def __init__(s, ws): s.ws, s.n = ws, 0
    async def __call__(s, method, **params):
        s.n += 1; me = s.n
        await s.ws.send(json.dumps({"id": me, "method": method, "params": params}))
        while True:
            m = json.loads(await asyncio.wait_for(s.ws.recv(), 30))
            if m.get("id") == me:
                if "error" in m: raise RuntimeError(f"{method}: {m['error']}")
                return m["result"]
    async def js(s, code):
        r = await s("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r: raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", "?"))
        return r["result"].get("value")


async def main(a):
    variants = json.loads(Path(a.variantes).read_text(encoding="utf-8"))
    if a.seulement: variants = {k: v for k, v in variants.items() if k in a.seulement.split(",")}
    x, y, w, h = map(int, a.ecran.split(","))
    port = serve(a.page, a.config); prof = tempfile.mkdtemp(prefix="banc-edge-")
    dbg = 9333
    edge = subprocess.Popen([EDGE, f"--user-data-dir={prof}", f"--remote-debugging-port={dbg}", "--no-first-run", "--no-default-browser-check",
        "--disable-features=CalculateNativeWinOcclusion,msEdgeStartupBoost", "--disable-background-mode", "--disable-extensions", "--disable-sync",
        "--disable-backgrounding-occluded-windows", "--autoplay-policy=no-user-gesture-required", "--no-startup-window", *a.drapeaux])
    try:
        port_ok, tabs = False, []
        for _ in range(60):
            time.sleep(.25)
            try:
                v = json.load(urllib.request.urlopen(f"http://127.0.0.1:{dbg}/json/version"))["webSocketDebuggerUrl"]
                async with websockets.connect(v) as b:       # fenêtre ouverte en arrière-plan : ne prend jamais le focus
                    if not port_ok: await Cdp(b)("Target.createTarget", url=f"http://127.0.0.1:{port}/{a.requete}", newWindow=True, background=True, left=x, top=y, width=w, height=h); port_ok = True
                time.sleep(.8)
                tabs = [t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{dbg}/json")) if t["type"] == "page" and str(port) in t["url"]]
                if tabs: break
            except OSError: pass
        async with websockets.connect(tabs[0]["webSocketDebuggerUrl"], max_size=None) as ws:
            c = Cdp(ws); pids = [p.pid for p in mesure.tree(edge.pid)]
            place(pids, x, y, w, h); time.sleep(.6)
            iw, ih = await c.js("[innerWidth,innerHeight]")
            place(pids, x - (w - iw) // 2, y - (h - ih), w + (w - iw), h + (h - ih)); time.sleep(a.attente)
            print("zone", await c.js("innerWidth+'x'+innerHeight+' @'+devicePixelRatio"), flush=True)
            await c("Performance.enable")
            await c.js("window.__s=document.createElement('style');document.head.append(__s);window.__r=0;0")
            if a.compte: await c.js("(function f(){__r++;requestAnimationFrame(f)})();0")
            for name, v in variants.items():
                await c.js(f"__s.textContent={json.dumps(v.get('css', ''))};0")
                if v.get("js"): await c.js(v["js"] + ";0")
                await asyncio.sleep(1.5)
                m0 = {x["name"]: x["value"] for x in (await c("Performance.getMetrics"))["metrics"]}
                r = await asyncio.to_thread(mesure.mesure, a.secondes, {"page": mesure.tree(edge.pid)})
                if v.get("dit"): print("   ", await c.js(v["dit"]))
                m1 = {x["name"]: x["value"] for x in (await c("Performance.getMetrics"))["metrics"]}
                dt = m1["Timestamp"] - m0["Timestamp"]; g = r["groupes"]["page"]
                per = lambda k: 100 * (m1[k] - m0[k]) / dt
                print(f"{name:26} GPU {g['gpu']:6.2f} (norm {g['gpu_norm']:6.2f}) %  CPU {g['cpu']:6.1f} %  | fil principal {per('TaskDuration'):5.1f} script {per('ScriptDuration'):4.1f} style {per('RecalcStyleDuration'):4.1f} mise en page {per('LayoutDuration'):4.1f} | {r['mhz']} MHz total {r['gpu_total']} % {r['devant'][0][0]} {g['cpu_par_role']}", flush=True)
                if a.capture:
                    d = Path(a.capture); d.mkdir(parents=True, exist_ok=True)
                    s = await c("Page.captureScreenshot", format="png")
                    (d / f"{name}.png").write_bytes(base64.b64decode(s["data"]))
            await c("Browser.close")
    finally:
        try: edge.wait(5)
        except subprocess.TimeoutExpired:
            for p in mesure.tree(edge.pid): p.kill()
        time.sleep(.5); shutil.rmtree(prof, ignore_errors=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("page"); p.add_argument("variantes"); p.add_argument("--secondes", type=float, default=8)
    p.add_argument("--config"); p.add_argument("--ecran", default="-2560,0,2560,1440"); p.add_argument("--capture"); p.add_argument("--seulement")
    p.add_argument("--requete", default=""); p.add_argument("--attente", type=float, default=5); p.add_argument("--drapeaux", nargs="*", default=[]); p.add_argument("--compte", action="store_true")
    asyncio.run(main(p.parse_args()))
