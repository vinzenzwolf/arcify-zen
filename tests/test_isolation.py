import sys, time
from zen import *
OPEN = """const [url,ctx]=args;const t=gBrowser.addTab(url,{userContextId:ctx,triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});
gBrowser.selectedTab=t;for(let i=0;i<80&&!(t.linkedBrowser.currentURI.spec==url&&!t.hasAttribute('busy'));i++)await sleep(100);await sleep(700);"""
MARKS = """const out={};for(const t of gBrowser.tabs){const b=t.linkedBrowser;if(!b.currentURI.spec.startsWith('http')||!b.browsingContext)continue;
 b.messageManager.loadFrameScript('data:,sendAsyncMessage("marks",[...content.document.documentElement.getAttributeNames()])',false);
 out[b.currentURI.spec.split('/').pop()]=await new Promise(r=>{const l=m=>{b.messageManager.removeMessageListener('marks',l);r(m.data)};b.messageManager.addMessageListener('marks',l)});}return out;"""
SEEN = """const {ExtensionParent}=ChromeUtils.importESModule('resource://gre/modules/ExtensionParent.sys.mjs');
 const e=WebExtensionPolicy.getByID('spy@test').extension;const v=[...e.views].find(v=>v.viewType=='background');
 return e.testSeen??null;"""
base = serve(); plus = "--without" not in sys.argv
name = "iso" if plus else "iso-control"
z = Zen(name)
fails = []
try:
    if plus: print("Arcify Zen:", z.install(pack(ROOT + "/addon", TMP + "/arcify-zen.xpi")))
    ctx = z.js("""const {ContextualIdentityService:C}=ChromeUtils.importESModule('moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs');return C.create('Work','fingerprint','blue').userContextId;""")
    z.js("Services.prefs.setBoolPref('extensions.userContextIsolation.enabled',true);Services.prefs.setStringPref('extensions.userContextIsolation.spy@test.restricted',JSON.stringify([args[0]]));", ctx)
    print("Spy:", z.install(pack(ROOT + "/tests/spy-addon", TMP + "/spy.xpi")), "Container", ctx)
    time.sleep(1)
    z.js(OPEN, base + "/erlaubt", 0); z.js(OPEN, base + "/gesperrt", ctx)
    def check(label):
        m = z.js(MARKS); print(label, m)
        if not {"spy-static", "spy-dynamic"} <= set(m.get("erlaubt", [])): fails.append(label + ": Plugin fehlt im erlaubten Container")
        if {"spy-static", "spy-dynamic"} & set(m.get("gesperrt", ["spy-static"])): fails.append(label + ": Skript lief im gesperrten Container")
    check("frisch")
    time.sleep(2); z.quit()
    z = Zen(name, fresh=False)
    if plus: print("Status:", z.js("return ChromeUtils.importESModule('chrome://arcify/content/main.sys.mjs').status;"))
    time.sleep(2)
    print("wiederhergestellt", z.js("return [...gBrowser.tabs].map(t=>[t.linkedBrowser.currentURI.spec,t.userContextId,t.hasAttribute('pending')])"))
    z.js("for(const t of [...gBrowser.tabs]){if(t.hasAttribute('pending')){gBrowser.selectedTab=t;await sleep(1500);}}")
    check("nach Neustart")
finally:
    z.quit()
print("FEHLER " + "; ".join(fails) if fails else "OK")
