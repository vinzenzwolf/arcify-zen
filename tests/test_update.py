"""Update von einer älteren xpi: python3 tests/test_update.py alt.xpi"""
from zen import *
STATE = """await sleep(1500);const m=ChromeUtils.importESModule('chrome://arcify/content/main.sys.mjs').status;
return {status:m,karte:window.ctrlTab.canvasWidth,max:Services.prefs.getIntPref('browser.ctrlTab.maxPreviews'),perRow:window.ctrlTab.previewsPerRow}"""
z = Zen("update")
try:
    z.install(sys.argv[1]); print("alt", z.js(STATE))
    print(z.install(pack(ROOT + "/addon", TMP + "/update-neu.xpi"))); print("neu ohne Neustart", z.js(STATE))
    z.quit(); z = Zen("update", fresh=False); got = z.js(STATE); print("nach Neustart", got)
finally: z.quit()
print("OK" if got["karte"] == 200 and got["max"] == 49 and set(got["status"].values()) == {"ok"} and "overview" in got["status"] else "FEHLER")
