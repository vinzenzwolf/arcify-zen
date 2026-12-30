"""Option+Tab nach einem Neustart: normale Tabs sind da, obwohl nicht geladen, angepinnte erst nach Benutzung."""
from zen import *
JS = "const c=window.ctrlTab;const name=t=>t?.linkedBrowser?.currentURI.spec.split('/').pop();const find=n=>[...gBrowser.tabs].find(t=>name(t)==n);const list=()=>c.tabList.map(name).sort();"
base = serve(); z = Zen("offene-neustart")
try:
    z.install(pack(ROOT + "/addon", TMP + "/offene-neustart.xpi")); time.sleep(1)
    vor = z.js(JS + "for(const n of ['t1','t2','t3','p1','p2']){gBrowser.selectedTab=gBrowser.addTab(args[0]+'/'+n,{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});await sleep(500)}gBrowser.pinTab(find('p1'));gBrowser.pinTab(find('p2'));gBrowser.selectedTab=find('t1');await sleep(18000);return list()", base)
    z.quit(); z = Zen("offene-neustart", fresh=False); time.sleep(4)
    nach, geladen = z.js(JS + "return [list(),[...gBrowser.tabs].filter(t=>!t.hasAttribute('pending')).map(name)]")
    benutzt = z.js(JS + "gBrowser.selectedTab=find('p1');await sleep(1200);gBrowser.selectedTab=find('t2');await sleep(500);c.open();await sleep(1500);const o=[c.panel.state,c.previews.filter(p=>p._tab&&!p.hidden).map(p=>name(p._tab)).sort()];c.close();return o")
finally: z.quit()
print("vorher", vor, "| nach Neustart", nach, "geladen", geladen, "| p1 benutzt", benutzt)
print("OK" if vor == ["p1", "p2", "t1", "t2", "t3"] and nach == ["t1", "t2", "t3"] and benutzt == ["open", ["p1", "t1", "t2", "t3"]] else "FEHLER")
