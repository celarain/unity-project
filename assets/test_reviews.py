"""Browser regression with isolated journal fixtures and an ephemeral HTTP port."""
import json
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
import card
import wiki_server as wiki

TEST_JS = r"""
const assert = (ok,name) => {if(!ok) throw Error(name)}
const step = Number(sessionStorage.step || 0)
sessionStorage.step = step+1
if(step===0){
  assert(toggles.length===3 && bar.hidden,'initial selection')
  toggles[0].click()
  assert(views.size===1,'one')
  location.reload()
} else if(step===1){
  assert(toggles[0].checked && views.size===1,'persistence')
  lane.value='qa'
  lane.dispatchEvent(new Event('change'))
  all.click()
  assert(views.size===2,'department')
  all.click()
  assert(views.size===0,'clear department')
  lane.value=''
  lane.dispatchEvent(new Event('change'))
  all.click()
  assert(views.size===3,'mark all')
  location.href='/journal/cards/0002.html'
} else if(step===2) {
  assert(views.size===3 && toggles.length===1 && toggles[0].checked,'detail')
  toggles[0].click()
  location.href='/journal/index.html'
} else if(step===3) {
  const expected=(es?'Vistas:':'Viewed:')+'\n0001 Test 1\n0003 Test 3'
  assert(reviewList()===expected,'format')
  list.click()
  assert(document.querySelector('dialog textarea').value===expected,'manual copy')
  document.querySelector('dialog button').click()
  // Do not change the user's clipboard during testing.
  let clipboardText = ''
  Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{
    clipboardText = text
  }}})
  copy.click()
  assert(clipboardText===expected,'clipboard')
  clear.click()
  assert(views.size===0 && bar.hidden,'clear')
  location.reload()
} else if(step===4) {
  assert(views.size===0 && bar.hidden,'persist clear')
  document.body.dataset.tested='success'
}
"""
def run():
    chrome = shutil.which("chrome") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    with tempfile.TemporaryDirectory() as temp:
        sandbox = Path(temp)
        for folder in ("docs", "tools"):
            shutil.copytree(wiki.ROOT/folder, sandbox/folder)
        data = {"cards":[dict(id=i, title="Test "+str(i), state="review" if i<4 else "doing",
                  changed="start", proofs=["img/fixture.txt"],lane="qa" if i<=2 else "sim",
                  notes=[],milestone="H1") for i in range(1,5)]}
        source = sandbox/"cards.json"
        source.write_text(json.dumps(data),encoding="utf8")
        with (sandbox/"tools/wiki.js").open("a",encoding="utf8") as js:
            js.write(TEST_JS)
        with patch.object(card,"FILE",source), patch.object(wiki,"ROOT",sandbox), patch.object(wiki,"TOOLS",sandbox/"tools"):
            server=wiki.ThreadingHTTPServer(("127.0.0.1",0),wiki.Wiki)
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                # The test page drives the real buttons through consecutive page loads.
                url=f"http://127.0.0.1:{server.server_port}/journal/board.html"
                result=subprocess.run([chrome,"--headless","--disable-gpu","--disable-background-networking",
                    "--no-first-run","--disable-extensions","--mute-audio","--user-data-dir="+str(sandbox/"profile"),
                    "--virtual-time-budget=8500","--dump-dom",url],capture_output=True,timeout=45)
                current=json.loads(source.read_text("utf8"))
                assert current == data, current
                assert b'data-tested="success"' in result.stdout, result.stderr[-400:]
                print("OK - browser selection, reload, filter, all, detail, clipboard format, clear and unchanged journal.")
            finally:
                server.shutdown()
                server.server_close()
if __name__=="__main__":
    run()
