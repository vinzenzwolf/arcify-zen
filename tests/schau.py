"""Fotografiert die Tab-Übersicht. Panels fehlen in Headless-Bildern, deshalb
wird der Inhalt in ein normales Element gleicher ID gelegt. Aufruf: schau.py light|dark [mod.css]
Mit ANZAHL=30 davor: so viele offene Tabs."""
import colorsys, http.server
from zen import *
mode, mod = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
class Page(H):
    def do_GET(self):
        n = int("".join(c for c in self.path if c.isdigit()) or 0)
        col = "#%02x%02x%02x" % tuple(int(255 * c) for c in colorsys.hls_to_rgb(n * .13 % 1, .5, .6))
        if "ico" in self.path:
            b = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="16" height="16" rx="4" fill="{col}"/></svg>'.encode(); ct = "image/svg+xml"
        else:
            body = "" if n in (3, 6) else f"<header style='background:{col};color:#fff;padding:40px;font-size:44px'>Seite {n}</header>" + "<p style='margin:30px;font-size:24px'>Lorem ipsum dolor sit amet, consetetur sadipscing.</p>" * 6
            b = f"<!doctype html><meta charset=utf-8><title>Seite {n}, ein etwas längerer Titel zum Kürzen</title><link rel=icon href='/ico{n}'><body style='margin:0;font-family:sans-serif'>{body}".encode(); ct = "text/html"
        self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(b)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=srv.serve_forever, daemon=True).start()
name = f"schau-{mode}{'-mod' if mod else ''}"
z = Zen(name, prefs={"ui.systemUsesDarkTheme": int(mode == "dark"), "zen.view.window.scheme": 0 if mode == "dark" else 1})
try:
    z.install(pack(ROOT + "/addon", f"{TMP}/{name}.xpi"))
    if mod: z.js("const f=args[0].replace(/\\/\\*\\*\\n    --psu/,'--psu').replace(/\\n\\/\\*\\*\\/\\n/,'\\n');Cc['@mozilla.org/zen/mods-backend;1'].getService(Ci.nsIZenModsBackend).rebuildModsStyles(f)", open(mod).read())
    z.js("""for(let i=1;i<=args[1];i++){const t=gBrowser.addTab(args[0]+'/s'+i,{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});gBrowser.selectedTab=t;await sleep(450);}""", f"http://127.0.0.1:{srv.server_port}", int(os.environ.get("ANZAHL", 9)))
    # Tabs, die seit dem Start nie geladen wurden.
    z.js("""for(const i of [7,4]){const t=gBrowser.tabs.find(t=>t.linkedBrowser.currentURI.spec.endsWith('/s'+i));gBrowser.discardBrowser(t,true);t.__thumbnail=null;}
      for(const i of [10,11]){const t=gBrowser.addTab(args[0]+'/s'+i,{createLazyBrowser:true,lazyTabTitle:'Nie geladen '+i,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});t.setAttribute('image',args[0]+'/ico'+i);}
      await sleep(300)""", f"http://127.0.0.1:{srv.server_port}")
    print(z.js("""const c=window.ctrlTab;c.open();c.advanceFocus(true);await sleep(2500);const r=c.panel.getBoundingClientRect();
      const info={ungeladen:c.previews.filter(p=>p._tab?.hasAttribute('pending')).length,panel:[r.width,r.height],offen:c.panel.state,showAll:c.showAllButton.hidden,blank:c.previews.map(p=>p.hasAttribute('arcify-blank')).slice(0,9)};
      const cards=c.previews.filter(p=>p._tab).map(p=>{const q=e=>e.getBoundingClientRect();const a=q(p._canvas),f=q(p._favicon),l=q(p._label);return [Math.round(q(p).width),Math.round(a.width),Math.round(a.height),Math.round(f.left-a.left),Math.round((f.top+f.height/2)-(l.top+l.height/2))].join()});
      info.karten=[...new Set(cards)];
      const v=document.createXULElement('vbox');const cont=c.previewsContainer;const w=r.width;const sel=c.previews[2];c.panel.id='x';v.id='ctrlTab-panel';
      v.append(cont);document.getElementById('browser').append(v);
      v.style.cssText='position:fixed;z-index:9999;left:50px;top:130px;width:'+(w-48)+'px;';const st=document.createElement('style');
      window.windowUtils.loadSheetUsingURIString('data:text/css,'+encodeURIComponent('#ctrlTab-panel{background:var(--panel-background)!important;padding:12px!important;border-radius:20px;box-shadow:var(--panel-shadow);border:1px solid var(--panel-border-color);box-sizing:border-box}'),window.windowUtils.AGENT_SHEET);
      sel.focus();await sleep(300);return info"""))
    z.shot(f"{TMP}/{name}.png")
finally: z.quit()
