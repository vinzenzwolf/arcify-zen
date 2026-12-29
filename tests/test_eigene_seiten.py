"""Ein in Container 0 gesperrtes Plugin darf dort seine eigene Seite benutzen,
fremde Seiten aber weiterhin nicht sehen (so richtet sich 1Password ein)."""
import shutil
from zen import *
base = serve(); port = base.rsplit(":", 1)[1].strip("/")
src = TMP + "/own-src"; shutil.rmtree(src, ignore_errors=True); shutil.copytree(ROOT + "/tests/own-addon", src)
s = open(src + "/bg.js").read(); open(src + "/bg.js", "w").write(s.replace("PORT", port))
z = Zen("eigen")
try:
    ctx = z.js("const {ContextualIdentityService:C}=ChromeUtils.importESModule('moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs');return C.create('Work','fingerprint','blue').userContextId")
    z.install(pack(ROOT + "/addon", TMP + "/eigen-arc.xpi"))
    z.js("const {publicContainers}=ChromeUtils.importESModule('chrome://arcify/content/isolation.sys.mjs');Services.prefs.setStringPref('extensions.userContextIsolation.own@test.restricted',JSON.stringify(publicContainers().filter(c=>c!=args[0])))", ctx)
    z.js("gBrowser.selectedTab=gBrowser.addTab(args[0],{userContextId:0,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(1500)", base + "/geheim")
    z.install(pack(src, TMP + "/own.xpi")); time.sleep(2)
    z.js("gBrowser.selectedTab=gBrowser.addTab(args[0],{userContextId:0,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(4500)", base + "/geheim2")
    # Eigene Seite öffnet erlaubt, danach lädt im selben Tab eine Webseite.
    first = z.js("const t=gBrowser.tabs.find(t=>t.linkedBrowser.currentURI.spec.endsWith('/page.html'));const c=t.userContextId;t.linkedBrowser.loadURI(Services.io.newURI(args[0]),{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(1500);return c", base + "/anmeldung")
    # Dieselbe Seite von Hand im gesperrten Container.
    z.js("gBrowser.addTab(WebExtensionPolicy.getByID('own@test').getURL('page.html'),{userContextId:0,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(1500)")
    out = z.js("const {ExtensionStorageIDB:I}=ChromeUtils.importESModule('resource://gre/modules/ExtensionStorageIDB.sys.mjs');const e=WebExtensionPolicy.getByID('own@test').extension;const p=I.getStoragePrincipal(e);const c=await I.open(p,false);return (await c.get('out')).out")
    tabs = z.js("return gBrowser.tabs.map(t=>[t.linkedBrowser.currentURI.spec,t.userContextId])")
finally: z.quit()
print(out, tabs)
want = {
    "eigene Seite öffnet im erlaubten Container": first == ctx,
    "Plugin bleibt nach Wechsel zur Webseite dabei": any(u.endswith("/anmeldung") for u in out["updated"]),
    "eigene Seite sichtbar": out.get("senderTab") and out.get("getOwn", "").endswith("/page.html"),
    "Webseite des Plugins im erlaubten Container": any(u.endswith("/vomplugin") and c == ctx for u, c in tabs),
    "erlaubte Seite sichtbar": any(u.endswith("/vomplugin") for u in out.get("query", [])),
    "fremde Seiten verborgen": "query" in out and not any("geheim" in u for u in out["query"] + out["updated"]),
}
print("OK" if all(want.values()) else "FEHLER", want)
