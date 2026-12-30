"""Option+Tab zeigt dieselben Tabs als offen wie Zen: normale immer, angepinnte nur benutzte. Alle passen auf den Bildschirm."""
from zen import *
KEYS = """const T=Cc['@mozilla.org/text-input-processor;1'].createInstance(Ci.nsITextInputProcessor);T.beginInputTransactionForTests(window);
const M={Alt:['AltLeft',18],Tab:['Tab',9]};const K=k=>new window.KeyboardEvent('',{key:k,code:M[k][0],keyCode:M[k][1]});
const down=k=>T.keydown(K(k)),up=k=>T.keyup(K(k)),tap=k=>{down(k);up(k)};const c=window.ctrlTab;const name=t=>t?.linkedBrowser?.currentURI.spec.split('/').pop();
const P=Services.scriptSecurityManager.getSystemPrincipal();"""
LAZY = "for(let i=1;i<=3;i++){const t=gBrowser.addTab(args[0]+'/schlaf'+i,{createLazyBrowser:true,lazyTabTitle:'schlaf'+i,triggeringPrincipal:P});gBrowser.pinTab(t)}await sleep(300);"
ADD = "for(let i=args[1];i<=args[2];i++){gBrowser.selectedTab=gBrowser.addTab(args[0]+'/t'+i,{triggeringPrincipal:P});await sleep(250)}await sleep(500);"
SHOW = """down('Alt');tap('Tab');await sleep(1500);const s=window.screen,r=c.panel.getBoundingClientRect(),shown=c.previews.filter(p=>p._tab&&!p.hidden);
const inside=shown.every(p=>{const q=p.getBoundingClientRect();return q.width>0&&q.left>=r.left-1&&q.right<=r.right+1&&q.top>=r.top-1&&q.bottom<=r.bottom+1});
const o={state:c.panel.state,names:shown.map(p=>name(p._tab)),inside,w:r.width,h:r.height,sw:s.availWidth,sh:s.availHeight,perRow:c.previewsPerRow};up('Alt');await sleep(500);return o"""
res = []
def ok(label, cond, info): res.append(bool(cond)); print("ok   " if cond else "FEHLT", label, info if not cond else "")
base = serve(); z = Zen("offene")
try:
    z.install(pack(ROOT + "/addon", TMP + "/offene.xpi")); time.sleep(1)
    z.js(KEYS + ADD + "for(const t of [...gBrowser.tabs])if(!name(t).startsWith('t'))gBrowser.removeTab(t);" + LAZY, base, 1, 1)
    r = z.js(KEYS + "down('Alt');tap('Tab');await sleep(600);const o=[c.panel.state,name(gBrowser.selectedTab)];up('Alt');await sleep(300);return [...o,name(gBrowser.selectedTab)]")
    ok("nur ein offener Tab: nichts passiert", r == ["closed", "t1", "t1"], r)
    z.js(KEYS + ADD, base, 2, 2)
    r = z.js(KEYS + "tap('Alt');down('Alt');tap('Tab');await sleep(600);const o=[c.panel.state,name(gBrowser.selectedTab)];up('Alt');await sleep(300);return o")
    ok("zwei offene: springt direkt zum anderen, weckt keinen angepinnten", r == ["closed", "t1"], r)
    have = 2
    for n in (4, 14, 30, 49):
        z.js(KEYS + ADD, base, have + 1, n); have = n
        r = z.js(KEYS + SHOW)
        ok(f"{n} offene: genau diese, alle sichtbar", r["state"] == "open" and sorted(r["names"]) == sorted(f"t{i}" for i in range(1, n + 1)) and r["inside"] and r["w"] <= r["sw"] and r["h"] <= r["sh"], r)
        print("     ", {k: r[k] for k in ("perRow", "w", "h", "sw", "sh")})
    FIND = "const find=n=>[...gBrowser.tabs].find(t=>name(t)==n);const has=n=>c.tabList.map(name).includes(n);"
    r = z.js(KEYS + FIND + "gBrowser.selectedTab=find('schlaf1');await sleep(1000);gBrowser.selectedTab=find('t1');await sleep(500);const o=[has('schlaf1')];const p=find('schlaf1');await gBrowser.prepareDiscardBrowser(p);o.push(gBrowser.discardBrowser(p));p.updateLastUnloadedByTabUnloader();o.push(p.hasAttribute('pending'),has('schlaf1'));return o")
    ok("angepinnter Tab: benutzt ist offen, auch wenn Zen ihn wegen Speicher entlädt", r == [True, True, True, True], r)
    r = z.js(KEYS + FIND + "gBrowser.selectedTab=find('schlaf1');await sleep(1000);await window.gZenPinnedTabManager.onCloseTabShortcut(new window.Event('x'),find('schlaf1'));await sleep(1000);return [!!find('schlaf1'),has('schlaf1'),has('schlaf2')]")
    ok("angepinnter Tab: von Hand geschlossen ist zu", r == [True, False, False], r)
finally: z.quit()
print(("OK " if all(res) and len(res) == 8 else "FEHLER ") + f"{sum(res)}/8")
