import shutil, time
from zen import *
OPEN = """const [url,ctx]=args;const t=gBrowser.addTab(url,{userContextId:ctx,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});
gBrowser.selectedTab=t;for(let i=0;i<80&&!(t.linkedBrowser.currentURI.spec==url&&!t.hasAttribute('busy'));i++)await sleep(100);await sleep(400);"""
MARKS = """const out={};for(const t of window.gZenWorkspaces.allStoredTabs){const b=t.linkedBrowser;if(!b.currentURI.spec.startsWith('http')||!b.browsingContext)continue;
 b.messageManager.loadFrameScript('data:,sendAsyncMessage("marks",[...content.document.documentElement.getAttributeNames()])',false);
 out[b.currentURI.spec.split('/').pop()]=await new Promise(r=>{const l=m=>{b.messageManager.removeMessageListener('marks',l);r(m.data)};b.messageManager.addMessageListener('marks',l)});}return out;"""
APPLE = "password-manager-firefox-extension@apple.com"; ONE = "{d634138d-c276-4fc8-924b-40a0ea21d284}"; UBO = "ubo@test"
def fake(id, tag):
    d = f"{TMP}/fake-{PART}-{tag}"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(ROOT + "/tests/spy-addon", d)
    for f in os.listdir(d):
        s = open(f"{d}/{f}").read().replace("spy@test", id).replace('"Spy"', f'"{tag}"').replace("spy-", tag + "-"); open(f"{d}/{f}", "w").write(s)
    return pack(d, f"{TMP}/{PART}-{tag}.xpi")
results = []
def ok(label, cond, info=""):
    results.append(bool(cond)); print("ok   " if cond else "FEHLT", label, "" if cond else info)
base = serve(); PART = sys.argv[1]; z = Zen("all-" + PART)
def switch(name): z.js("const w=window.gZenWorkspaces;await w.changeWorkspace(w.getWorkspaces().find(s=>s.name==args[0]));await sleep(700);", name)
def bar(): return z.js("return [...document.querySelectorAll('#zen-overflow-extensions-list [data-extensionid]')].filter(n=>n.getBoundingClientRect().width>0).map(n=>n.getAttribute('data-extensionid')).filter((x,i,a)=>a.indexOf(x)==i).sort()")
def rows(): return z.js("""window.gURLBar.blur();document.getElementById('cmd_newNavigatorTab').doCommand();await sleep(1200);
  const r=[...document.querySelectorAll('#urlbar .urlbarView-row')].filter(r=>r.getBoundingClientRect().height>0).map(r=>[r.result.payload.title,r.result.type,r.result.providerName]);
  return r;""")
def closebar(): z.js("window.gURLBar.view.close();window.gURLBar.blur();await sleep(300)")
def marks(label):
    m = z.js(MARKS)
    for page, yes, no in (("privat1", ["apple", "ubo"], ["one"]), ("uni1", ["apple", "ubo"], ["one"]), ("work1", ["one", "ubo"], ["apple"])):
        got = m.get(page)
        if got is None: ok(f"{label}: {page} geladen", False, m); continue
        ok(f"{label}: {page} nur {'+'.join(yes)}", all({y+'-static', y+'-dynamic'} <= set(got) for y in yes) and not any(g.startswith(n + '-') for g in got for n in no), got)
try:
    ctx = z.js("""const {ContextualIdentityService:C}=ChromeUtils.importESModule('moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs');
      for(const c of C.getPublicIdentities())C.remove(c.userContextId);return C.create('Work','fingerprint','blue').userContextId;""")
    z.js("""const w=window.gZenWorkspaces;await w.promiseInitialized;const f=w.getActiveWorkspaceFromCache();f.name='Uni';w.saveWorkspace(f);
      await w.createAndSaveWorkspace('Privat',undefined,false,0);await w.createAndSaveWorkspace('Arbeit',undefined,false,args[0]);await sleep(500);""", ctx)
    # Reihenfolge wie im echten Profil: Plugins zuerst, Arcify Zen zuletzt.
    z.install(fake(APPLE, "apple")); z.install(fake(UBO, "ubo"))
    switch("Uni")
    z.js(OPEN, base + "/logo", 0); z.js("window.gZenPinnedTabManager.addToEssentials(gBrowser.selectedTab);await sleep(300)")
    print("Arcify Zen:", z.install(pack(ROOT + "/addon", TMP + f"/arcify-zen-{PART}.xpi"))); time.sleep(1.5)
    z.install(fake(ONE, "one")); time.sleep(1)
    st = z.js("return ChromeUtils.importESModule('chrome://arcify/content/main.sys.mjs').status"); ok("alle Funktionen gestartet", set(st.values()) == {"ok"} and len(st) == 5, st)
    ok("Logo-Tab ist normaler angepinnter Tab", z.js("const t=[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/logo'));return t&&t.pinned&&!t.hasAttribute('zen-essential')&&!!t.getAttribute('zen-workspace-id')"))
    for sp, c, pages in (("Privat", 0, ["privat1"]), ("Arbeit", ctx, ["work1"]), ("Uni", 0, ["uni1", "uni2", "uni3", "uni4"])):
        switch(sp)
        for p in pages: z.js(OPEN, f"{base}/{p}", c)
    marks("frisch")
    def saw(id): return z.js("return document.querySelector(`.unified-extensions-item[data-extensionid='${CSS.escape(args[0])}'] .unified-extensions-item-action-button`)?.getAttribute('tooltiptext')||''".replace("CSS.escape(args[0])", "args[0]"), id)
    a1, a2 = saw(APPLE), saw(ONE)
    ok("Hintergrund: Apple sieht nichts von Arbeit", "uni1" in a1 and "work1" not in a1, a1)
    ok("Hintergrund: 1Password sieht nur Arbeit", "work1" in a2 and "uni1" not in a2 and "privat1" not in a2, a2)
    b = bar(); ok("Leiste Uni: Apple + uBlock", b == sorted([APPLE, UBO]), b)
    z.shot(TMP + "/shot-uni.png")
    switch("Arbeit"); b = bar(); ok("Leiste Arbeit: 1Password + uBlock", b == sorted([ONE, UBO]), b); z.shot(TMP + "/shot-solar.png")
    if PART == "bedienung":
        switch("Uni")
        z.js("""for(const n of ['uni2','uni4','uni1']){gBrowser.selectedTab=[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/'+n));await sleep(250);}
      gBrowser.removeTab([...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/uni3')));await sleep(400);""")
        r = rows(); z.shot(TMP + "/shot-ctrlt.png"); titles = [x[0] for x in r]
        ok("Ctrl+T: zuletzt genutzt, dann geschlossen", [t for t in titles if t.startswith("uni")][-4:] in (["uni1", "uni4", "uni2", "uni3"], ["uni4", "uni2", "uni3"]) and "work1" not in titles, r)
        closebar()
        KEYS = """const T=Cc['@mozilla.org/text-input-processor;1'].createInstance(Ci.nsITextInputProcessor);T.beginInputTransactionForTests(window);
          const K=k=>new window.KeyboardEvent('',{key:k,code:{Control:'ControlLeft',Alt:'AltLeft',Shift:'ShiftLeft',Tab:'Tab'}[k],keyCode:{Control:17,Alt:18,Shift:16,Tab:9}[k]});
          const down=k=>T.keydown(K(k)),up=k=>T.keyup(K(k)),tab=()=>{down('Tab');up('Tab')};const c=window.ctrlTab,w=window.gZenWorkspaces;"""
        SEL = "gBrowser.selectedTab=[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/uni1'));await sleep(400);"
        ct = z.js(KEYS + SEL + """down('Alt');tab();await sleep(900);
          const list=c.tabList.map(t=>t.label);const panel=c.panel.state;const first=c.selected._tab?.label;
          const previews=c.previews.filter(p=>p._tab).map(p=>!!p._canvas.querySelector('canvas,img:not(.ctrlTab-placeholder)'));
          tab();await sleep(200);const second=c.selected._tab?.label;up('Alt');await sleep(700);
          return {list,panel,first,second,previews,now:gBrowser.selectedTab.label,after:c.panel.state,space:w.getActiveWorkspaceFromCache().name};""")
        ok("Option+Tab: Übersicht offen, letzte Nutzung", ct["panel"] == "open" and ct["list"][:3] == ["uni1", "uni4", "uni2"], ct)
        ok("Option+Tab: weiterdrücken und loslassen wechselt", ct["first"] == "uni4" and ct["second"] == "uni2" == ct["now"] and ct["after"] == "closed" and ct["space"] == "Uni", ct)
        ok("Option+Tab: Vorschaubilder", ct["previews"] and all(ct["previews"]), ct)
        q = z.js(KEYS + SEL + "const before=c.tabList[1].label;down('Alt');tab();up('Alt');await sleep(500);return [before,gBrowser.selectedTab.label,c.panel.state]")
        ok("Option+Tab kurz: springt zum vorigen Tab", q[0] == q[1] and q[2] == "closed", q)
        r = z.js(KEYS + SEL + "const last=c.tabList.at(-1).label;down('Alt');down('Shift');tab();up('Shift');await sleep(600);const s=c.selected._tab?.label;up('Alt');await sleep(500);return [last,s,gBrowser.selectedTab.label]")
        ok("Option+Shift+Tab: beginnt hinten", r[0] == r[1] == r[2], r)
        cy = z.js(KEYS + """const name=()=>w.getActiveWorkspaceFromCache().name;const order=w.getWorkspaces().map(s=>s.name);const seen=[name()];
          for(let i=0;i<3;i++){down('Control');tab();up('Control');await sleep(900);seen.push(name());}
          down('Control');down('Shift');tab();up('Shift');up('Control');await sleep(900);seen.push(name());return {order,seen,panel:c.panel.state};""")
        o, i = cy["order"], cy["order"].index("Uni")
        ok("Ctrl+Tab: Workspaces im Kreis, mit Shift zurück", cy["seen"] == [o[i], o[(i+1)%3], o[(i+2)%3], o[i], o[i-1]] and cy["panel"] == "closed", cy)
    else:
        switch("Arbeit"); z.js("gBrowser.selectedTab=[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/work1'));await sleep(2500)")
        z.quit(); z = Zen("all-" + PART, fresh=False)
        # Sofort nach dem Start laden: hier würde ein Wettlauf auffallen.
        z.js("const w=window.gZenWorkspaces;await w.promiseInitialized;await w.changeWorkspace(w.getWorkspaces().find(s=>s.name=='Arbeit'));let t;for(let i=0;i<50&&!t;i++){t=w.allStoredTabs.find(t=>t.linkedBrowser.currentURI.spec.endsWith('/work1'));await sleep(100);}gBrowser.selectedTab=t;await sleep(2500);")
        m = z.js(MARKS); ok("Neustart, sofort Arbeit: Apple bleibt draussen", "work1" in m and not any(g.startswith("apple") for g in m["work1"]) and "one-static" in m["work1"], m)
        a1 = saw(APPLE); ok("Neustart, Hintergrund: Apple sieht nichts von Arbeit", "work1" not in a1, a1)
        st = z.js("return ChromeUtils.importESModule('chrome://arcify/content/main.sys.mjs').status"); ok("Neustart: Funktionen", set(st.values()) == {"ok"}, st)
        for sp, p in (("Privat", "privat1"), ("Arbeit", "work1"), ("Uni", "uni1")):
            switch(sp); z.js("const t=[...gBrowser.tabs].find(t=>t.linkedBrowser.currentURI.spec.endsWith('/'+args[0]));if(t){gBrowser.selectedTab=t;await sleep(1500);}", p)
        marks("nach Neustart"); b = bar(); ok("Neustart: Leiste Uni", b == sorted([APPLE, UBO]), b)
        z.js(OPEN, z.js("return WebExtensionPolicy.getByID('arcify-zen@local').getURL('options.html')"), 0); time.sleep(1); z.shot(TMP + "/shot-options.png")
        z.js("await ChromeUtils.importESModule('chrome://arcify/content/settings.sys.mjs').setAllowed(args[0],0,true);await sleep(800)", ONE)
        z.js(OPEN, base + "/live", 0); m = z.js(MARKS)["live"]; ok("Regel live erlaubt: 1Password auch in Uni", "one-static" in m and "one-dynamic" in m, m)
        ok("Regel live: Kachel erscheint", ONE in bar(), bar())
        z.js("await ChromeUtils.importESModule('chrome://arcify/content/settings.sys.mjs').setAllowed(args[0],0,false);await sleep(800)", ONE)
        z.js(OPEN, base + "/live2", 0); m = z.js(MARKS)["live2"]; ok("Regel live gesperrt", not any(g.startswith("one") for g in m), m)
        u = z.js("""const {AddonManager:A}=ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs');await (await A.getAddonByID('arcify-zen@local')).uninstall();await sleep(500);
          const P=Services.prefs;return [P.getBoolPref('browser.ctrlTab.sortByRecentlyUsed'),P.getIntPref('zen.view.overflow-webext-toolbar-threshold'),P.prefHasUserValue('extensions.userContextIsolation.enabled'),document.querySelectorAll('[arcify-hidden]').length]""")
        ok("Deinstallation räumt auf", u == [False, 55, False, 0], u)
except Exception as e:
    ok("Testlauf", False, e); print(e)
finally: z.quit()
print("OK" if all(results) else "FEHLER", f"{sum(results)}/{len(results)}")
