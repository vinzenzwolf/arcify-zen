"""Startet ein getrenntes, unsichtbares Zen mit Wegwerfprofil und steuert es."""
import base64, http.server, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = os.environ.get("ZEN_TEST_TMP") or os.path.join(tempfile.gettempdir(), "arcify-zen-test")
os.makedirs(TMP, exist_ok=True)
PREFS = {
    "xpinstall.signatures.required": False, "extensions.experiments.enabled": True,
    "app.update.enabled": False, "app.update.auto": False, "app.update.disabledForTesting": True,
    "datareporting.policy.dataSubmissionEnabled": False, "toolkit.telemetry.enabled": False,
    "browser.shell.checkDefaultBrowser": False, "zen.welcome-screen.seen": True,
    "extensions.update.enabled": False, "browser.sessionstore.resume_from_crash": True,
    "browser.startup.page": 3, "extensions.autoDisableScopes": 0,
}

def pack(src, out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(src):
            for f in sorted(files):
                if not f.startswith("."):
                    p = os.path.join(base, f); z.write(p, os.path.relpath(p, src))
    return out

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        title = self.path.strip("/") or "start"
        b = f"<!doctype html><title>{title}</title><body style='font:40px sans-serif'><h1>{title}</h1>".encode()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

def serve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}"

class Zen:
    def __init__(self, name, fresh=True, prefs=None):
        self.dir = f"{TMP}/profile-{name}"
        if fresh: shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(self.dir, exist_ok=True)
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]
        with open(self.dir + "/user.js", "w") as f:
            for k, v in {**PREFS, **(prefs or {}), "marionette.port": self.port}.items():
                f.write(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n")
        self.log = open(f"{TMP}/zen-{name}.log", "w")
        self.p = subprocess.Popen(["/Applications/Zen.app/Contents/MacOS/zen", "--headless", "-no-remote", "-profile", self.dir,
            "--marionette"],
            stdout=self.log, stderr=subprocess.STDOUT, env={**os.environ, "MOZ_REMOTE_ALLOW_SYSTEM_ACCESS": "1"})
        end = time.time() + 40
        while True:
            try: self.s = socket.create_connection(("127.0.0.1", self.port), 2); break
            except OSError:
                if time.time() > end or self.p.poll() is not None: raise RuntimeError("Zen startet nicht, siehe " + self.log.name)
                time.sleep(.3)
        self.s.settimeout(45); self.buf = b""; self.n = 0
        try:
            self._read()
            self.cmd("WebDriver:NewSession", {"capabilities": {"alwaysMatch": {}}})
            self.cmd("Marionette:SetContext", {"value": "chrome"})
        except Exception:
            self.p.kill(); raise
    def _read(self):
        while b":" not in self.buf: self.buf += self._recv()
        n, rest = self.buf.split(b":", 1); n = int(n)
        while len(rest) < n: rest += self._recv()
        self.buf = rest[n:]; return json.loads(rest[:n])
    def _recv(self):
        d = self.s.recv(65536)
        if not d: raise RuntimeError("Verbindung zu")
        return d
    def cmd(self, name, params):
        self.n += 1; b = json.dumps([0, self.n, name, params]).encode()
        self.s.sendall(str(len(b)).encode() + b":" + b); r = self._read()
        if r[2]: raise RuntimeError(r[2].get("message"))
        return r[3]
    def js(self, body, *args):
        src = ("const done=arguments[arguments.length-1];const args=[...arguments].slice(0,-1);"
               "const window=Services.wm.getMostRecentWindow('navigator:browser');const {gBrowser,document}=window;"
               "const sleep=ms=>new Promise(r=>window.setTimeout(r,ms));"
               "(async()=>{" + body + "})().then(v=>done({v:v===undefined?null:v}),e=>done({e:String(e)+' '+(e.stack||'')}));")
        r = self.cmd("WebDriver:ExecuteAsyncScript", {"script": src, "args": list(args), "scriptTimeout": 40000, "sandbox": "system", "newSandbox": True})["value"]
        if "e" in r: raise RuntimeError(r["e"])
        return r["v"]
    def install(self, xpi):
        return self.js("""const {AddonManager}=ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs');
          const f=Cc['@mozilla.org/file/local;1'].createInstance(Ci.nsIFile);f.initWithPath(args[0]);
          const i=await AddonManager.getInstallForFile(f);const a=await i.install();await a.startupPromise;return [a.id,a.isActive,a.signedState,a.temporarilyInstalled];""", xpi)
    def shot(self, path):
        open(path, "wb").write(base64.b64decode(self.cmd("WebDriver:TakeScreenshot", {"full": False})["value"]))
    def quit(self):
        try: self.cmd("Marionette:Quit", {"flags": ["eForceQuit"]})
        except Exception: pass
        try: self.p.wait(15)
        except subprocess.TimeoutExpired: self.p.kill()
