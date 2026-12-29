"""Bricht je ein Modul absichtlich und prüft, dass nur diese Funktion ausfällt.
Installiert ausserdem wie der Nutzer: Schalter erst im laufenden Zen umlegen."""
import shutil, sys
from zen import *
broken = sys.argv[1]
src = f"{TMP}/broken-{broken}"; shutil.rmtree(src, ignore_errors=True); shutil.copytree(ROOT + "/addon", src)
if broken != "nichts":
    f = f"{src}/content/{broken}.sys.mjs"; s = open(f).read()
    # wie nach einem Zen-Update, das eine interne Funktion entfernt
    open(f, "w").write(s.replace("  start(", "  start(...a) { throw new Error('Test'); },\n  unused("))
z = Zen("ausfall-" + broken, prefs={"xpinstall.signatures.required": True, "extensions.experiments.enabled": False})
try:
    xpi = pack(src, f"{TMP}/broken-{broken}.xpi")
    try: z.install(xpi); before = "installiert"
    except RuntimeError: before = "abgelehnt"
    os.remove(z.dir + "/user.js")
    z.js("Services.prefs.setBoolPref('xpinstall.signatures.required',false);Services.prefs.setBoolPref('extensions.experiments.enabled',true);")
    got = z.install(xpi)
    st = z.js("await sleep(500);return ChromeUtils.importESModule('chrome://arcify/content/main.sys.mjs').status")
    alive = z.js("window.document.getElementById('cmd_newNavigatorTab').doCommand();for(let i=0;i<50&&!window.gURLBar.focused;i++)await sleep(100);return window.gURLBar.focused")
finally: z.quit()
want = {k: k != broken for k in ("isolation", "keys", "overview", "bar", "recent")}
good = before == "abgelehnt" and got[1] and {k: v == "ok" for k, v in st.items()} == want and alive
print("OK" if good else "FEHLER", broken, "| vor dem Umlegen:", before, "|", st, "| Zen bedienbar:", alive)
