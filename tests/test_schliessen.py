"""Q in der Tab-Übersicht: schliessen, angepinnte schlafen legen, nie geladene, nachfragen."""
from zen import *
KEYS = """const T=Cc['@mozilla.org/text-input-processor;1'].createInstance(Ci.nsITextInputProcessor);T.beginInputTransactionForTests(window);
const M={Alt:['AltLeft',18],Tab:['Tab',9],'œ':['KeyQ',81]};const K=k=>new window.KeyboardEvent('',{key:k,code:M[k][0],keyCode:M[k][1]});
const down=k=>T.keydown(K(k)),up=k=>T.keyup(K(k)),tap=k=>{down(k);up(k)};const c=window.ctrlTab;
const names=()=>c.tabList.map(t=>t.linkedBrowser.currentURI.spec.split('/').pop());const find=n=>[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/'+n));
const open=async()=>{down('Alt');tap('Tab');await sleep(900)};const sel=()=>c.selected?._tab?.linkedBrowser.currentURI.spec.split('/').pop();
const hover=n=>{const p=c.previews.find(p=>p._tab==find(n));p.dispatchEvent(new window.MouseEvent('mouseover',{bubbles:true,relatedTarget:c.previews[0]}))};
"""
res = []
def ok(label, cond, info): res.append(bool(cond)); print("ok   " if cond else "FEHLT", label, "" if cond else info)
base = serve(); z = Zen("q", prefs={"dom.require_user_interaction_for_beforeunload": False})
try:
    z.install(pack(ROOT + "/addon", TMP + "/q.xpi")); time.sleep(1)
    for n in range(1, 9): z.js("gBrowser.selectedTab=gBrowser.addTab(args[0],{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(500)", f"{base}/t{n}")
    z.js(KEYS + "gBrowser.pinTab(find('t3'));for(const [n,x] of [['t2',''],['t4','e.preventDefault()']])find(n).linkedBrowser.messageManager.loadFrameScript('data:,'+encodeURIComponent('content.addEventListener(\"beforeunload\",e=>{'+x+'})'),false);await sleep(500)")
    r = z.js(KEYS + "await open();const a=names();hover('t6');const h=sel();tap('œ');await sleep(500);const o=[a,h,names(),!!find('t6'),c.panel.state,sel()];tap('œ');await sleep(500);o.push(names(),sel(),c.panel.state);const s=sel();up('Alt');await sleep(600);o.push(s,gBrowser.selectedTab.linkedBrowser.currentURI.spec.split('/').pop());return o")
    ok("Hover + Q schliesst genau diesen Tab, Übersicht bleibt", r[1] == "t6" and r[2] == [x for x in r[0] if x != "t6"] and not r[3] and r[4] == "open", r)
    ok("nächster Tab ist ausgewählt, Q geht mehrfach", r[5] == "t5" and "t5" not in r[6] and r[8] == "open", r)
    ok("Loslassen wechselt zum ausgewählten", r[9] == r[10], r)
    r = z.js(KEYS + "await open();hover('t3');tap('œ');await sleep(1200);const t=find('t3');const o=[!!t,t?.pinned,t?.hasAttribute('pending'),names(),c.panel.state,!!sel()];up('Alt');await sleep(500);return o")
    ok("angepinnter Tab bleibt, schläft und verlässt die Übersicht", r[0] and r[1] and r[2] and "t3" not in r[3] and r[4] == "open" and r[5], r)
    r = z.js(KEYS + "gBrowser.selectedTab=find('t8');await sleep(400);await open();const p=c.previews[0];p.focus();tap('œ');await sleep(700);const o=[!!find('t8'),c.panel.state,sel()];const s=sel();up('Alt');await sleep(500);return [...o,s,gBrowser.selectedTab.linkedBrowser.currentURI.spec.split('/').pop()]")
    ok("aktuellen Tab schliessen: Übersicht bleibt bedienbar", not r[0] and r[1] == "open" and r[2] and r[3] == r[4], r)
    # Nicht geladene Tabs: normale wie nach jedem Neustart, angepinnte wie von Zen bei knappem Speicher entladen.
    for n, pin in (("n1", False), ("n2", True)):
        r = z.js(KEYS + """const t=gBrowser.addTab(args[0],{createLazyBrowser:true,lazyTabTitle:args[1],triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});
          if(args[2]){gBrowser.pinTab(t);t._lastUnloaded=Date.now()}await sleep(300);await open();const p=c.previews.find(p=>p._tab==t);p.dispatchEvent(new window.MouseEvent('mouseover',{bubbles:true,relatedTarget:c.previews[0]}));
          const lazy=t.hasAttribute('pending');tap('œ');await sleep(700);const o=[lazy,t.isConnected&&!t.closing,c.tabList.includes(t),c.panel.state];up('Alt');await sleep(500);return o""", f"{base}/{n}", n, pin)
        ok(f"nie geladener Tab, {'angepinnt' if pin else 'normal'}", r == [True, pin, False, "open"], r)
    r = z.js(KEYS + "gBrowser.selectedTab=find('t1');await sleep(400);await open();hover('t4');tap('œ');await sleep(1500);return [!!find('t4'),c.panel.state,gBrowser.selectedTab==find('t4'),!!document.querySelector('.dialogStack browser, .dialogBox, tab-modal-box')||!!gBrowser.getTabDialogBox(find('t4').linkedBrowser)._tabDialogManager?._dialogs?.length||!!gBrowser.getTabDialogBox(find('t4').linkedBrowser).getContentDialogManager()._dialogs.length]")
    ok("ungespeicherte Eingaben: Seite wird gezeigt und fragt nach", r == [True, "closed", True, True], r)
finally: z.quit()
print(("OK " if all(res) and len(res) == 8 else "FEHLER ") + f"{sum(res)}/8")
