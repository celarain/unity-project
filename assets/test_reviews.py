"""Browser regression with isolated journal fixtures and an ephemeral HTTP port."""
import base64
import re
import json
import shutil
import subprocess
import tempfile
import threading
import http.client
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import card
import wiki_server as wiki

TEST_JS = r"""
window.addEventListener('error',event=>{document.body.dataset.failure=event.message})
const assert = (ok,name) => {if(!ok) throw Error(name)}
const step = Number(sessionStorage.step || 0)
sessionStorage.step = step+1
if(step===0){
  assert(!Object.hasOwn(catalog,'0004') && !document.querySelector('[data-number="0004"]'),'acknowledged review')
  localStorage.setItem(legacyKey,JSON.stringify(['0001','0003','0004']))
  assert(loadViews().size===1 && loadViews().has('0001'),'legacy marks only for the same delivery')
  localStorage.removeItem(legacyKey)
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
  const photo=document.querySelector('#n0001 .frame')
  assert(photo && photo.closest('.ticket').querySelector('.record'),'inline proof and note')
  const quickButton=document.querySelector('.quick-toggle')
  quickButton.click()
  assert(quickButton.getAttribute('aria-pressed')==='true' && photo.offsetWidth>0,'quick cover')
  assert(document.querySelector('#n0001 .record').offsetWidth===0 && views.size===2,'quick view preserves selection')
  const badge=document.querySelector('#n0001 .ticket-link .tag').getBoundingClientRect()
  const check=document.querySelector('#n0001 .view-label').getBoundingClientRect()
  assert(badge.right<=check.left,'status and review checkbox do not overlap')
  quickButton.click()
  assert(document.querySelector('#n0001 .record').offsetWidth>0,'notes restored')
  photo.click()
  const modal=document.querySelector('dialog.lightbox')
  assert(modal.open && modal.querySelector('img').src===photo.href,'open gallery')
  modal.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}))
  assert(modal.querySelector('img').src.endsWith('fixture2.png'),'next image')
  modal.close()
  modal.remove()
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
  all.click()
  assert(views.size===3,'mark legacy and versioned cards')
  location.href='/first.html'
} else if(step===5) {
  assert(delivery('0001')===1 && !toggles[0].checked,'legacy mark not inherited')
  assert(views.size===2 && views.has('0002') && views.has('0003'),'other deliveries preserved')
  toggles[0].click()
  location.href='/attached.html'
} else if(step===6) {
  assert(delivery('0001')===1 && toggles[0].checked && views.size===3,'attachment preserves mark')
  location.href='/resubmitted.html'
} else if(step===7) {
  assert(delivery('0001')===2 && !toggles[0].checked,'new submission unchecked without seeing archive')
  assert(reviewList()===(es?'Vistas:':'Viewed:')+'\n0002 Test 2\n0003 Test 3','copy current marks only')
  document.body.dataset.tested='success'
}
"""
def submissions(source):
    # Exercise the actual transitions in a temporary journal. The test browser
    # sees the details before and after each resubmission but never the archive.
    original = source.read_bytes()
    detail = "journal/cards/0001.html"
    def action(cmd, file="fixture.png"):
        card.update(SimpleNamespace(cmd=cmd, id=1, state="review", front=False,
                    proof=[source.parent/"img"/file], capture=[], caption=[]))
    try:
        action("seen")
        assert "0001" not in json.loads(wiki.render()["journal/reviews.json"])
        action("move")
        first = wiki.render()
        action("attach","extra.txt")
        attached = wiki.render()
        action("seen")
        action("move")
        resubmitted = wiki.render()
        assert attached["journal/revision.txt"] != resubmitted["journal/revision.txt"]
        assert json.loads(resubmitted["journal/reviews.json"])["0001"] == ["Test 1",False]
        return {"first.html":first[detail], "attached.html":attached[detail],
                "resubmitted.html":resubmitted[detail]}
    finally:
        source.write_bytes(original)


def run():
    chrome = (shutil.which("chrome") or shutil.which("google-chrome") or shutil.which("chromium")
              or r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    with tempfile.TemporaryDirectory() as temp:
        sandbox = Path(temp)
        for folder in ("docs", "tools"):
            shutil.copytree(wiki.ROOT/folder, sandbox/folder)
        (sandbox/"img").mkdir()
        for name in ("fixture.png","fixture2.png"):
            # Isolated fixtures, so tests don't depend on a particular card or a live server.
            (sandbox/"img"/name).write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
        (sandbox/"img/fixture.mp4").write_bytes(b"0123456789")
        data = {"cards":[dict(id=i, title="Test "+str(i), state="review" if i<4 else "doing",
                  changed="start", proofs=["img/fixture.txt"],lane="qa" if i<=2 else "sim",
                  notes=[],milestone="H1") for i in range(1,5)]}
        data["cards"][0].update(proofs=["img/fixture.txt","img/fixture.png","img/fixture2.png","img/fixture.mp4"],
            notes=[{"text":"Latest activity","time":"2026-01-01T10:00"}])
        (sandbox/"img/extra.txt").write_text("Supplementary evidence",encoding="utf8")
        data["cards"][2].update(delivery=1)
        data["cards"][-1].update(state="review",seen=True)
        for i,c in enumerate(data["cards"]):
            c["changed"]=f"2026-03-22T11:00:0{i}+01:00"
        source = sandbox/"cards.json"
        source.write_text(json.dumps(data),encoding="utf8")
        with (sandbox/"tools/wiki.js").open("a",encoding="utf8") as js:
            js.write(TEST_JS)
        with patch.object(card,"FILE",source), patch.object(wiki,"ROOT",sandbox), patch.object(wiki,"TOOLS",sandbox/"tools"), patch.object(wiki,"IDENTITY",sandbox/"identity.json"):
            with patch.object(card,"ROOT",sandbox):
                snapshots = submissions(source)
            before = wiki.pages()
            # A gallery is optional. Its link and the reload signal must appear without a build.
            stem = wiki.tr("Gallery","Galeria")
            gallery = sandbox/"docs"/(stem+".md")
            gallery.write_text('# Gallery test\n\n<div class="frames gallery-grid">\n'
                               '<a class="frame" href="/img/fixture.png">'
                               '<img alt="Fixture" src="/img/fixture.png"></a>\n</div>\n',encoding="utf8")
            pages = wiki.pages()
            pages.update(snapshots)
            revision = pages["journal/revision.txt"]
            assert revision != before["journal/revision.txt"]
            for key in ("index.html", wiki.J):
                assert f'href="/Docs/{stem}.html"'.encode() in pages[key]
                assert b'data-revision="'+revision+b'"' in pages[key]
                assert b'href="/builds/' not in pages[key]
            link=b'journal/cards/0004.html'
            assert link in pages[wiki.A]
            for key in [wiki.J,wiki.B,"journal/lanes/sim.html","index.html"]:
                assert link not in pages[key], key
            assert b'<b>3</b></summary>' in pages[wiki.J]
            for name in (wiki.J, wiki.B):
                body=pages[name]
                assert body.index(b'id="n0001"') < body.index(b'id="n0003"') < body.index(b'id="n0002"')
            assert [c["id"] for c in wiki.entries_for([
                dict(c,proofs=["img/fixture.png"]) for c in data["cards"][:3]], "review")]==[3,2,1]
            for name in (wiki.J, "journal/lanes/qa.html", "journal/cards/0001.html"):
                html=pages[name]
                assert html.index(b'img/fixture.png') < html.index(b'Latest activity')
                assert b'img/fixture2.png' in html
            assert b'img/fixture.png' in pages[wiki.B]
            assert b'film-2' in pages[wiki.J] and b'<video' not in pages[wiki.J]
            detail=pages['journal/cards/0001.html']
            assert b'<video controls' in detail and b'poster="/img/fixture.png"' in detail
            assert len(json.loads(pages["journal/reviews.json"]))==3
            server=wiki.ThreadingHTTPServer(("127.0.0.1",0),wiki.Wiki)
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                for value,status,body in [("bytes=2-5",206,b"2345"),("bytes=7-",206,b"789"),
                                           ("bytes=-2",206,b"89"),("bytes=11-",416,b"")]:
                    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                    conn.request("GET","/img/fixture.mp4",headers={"Range":value})
                    response=conn.getresponse()
                    assert response.status==status and response.read()==body, value
                    conn.close()
                # The test page drives the real buttons through consecutive page loads.
                url=f"http://127.0.0.1:{server.server_port}/journal/board.html"
                result=subprocess.run([chrome,"--headless","--disable-gpu","--disable-background-networking",
                    "--no-first-run","--disable-extensions","--mute-audio","--user-data-dir="+str(sandbox/"profile"),
                    "--virtual-time-budget=8500","--dump-dom",url],capture_output=True,timeout=45)
                current=json.loads(source.read_text("utf8"))
                assert current == data, current
                failure = re.search(rb'data-failure="([^"]+)"', result.stdout)
                assert b'data-tested="success"' in result.stdout, failure[1] if failure else result.stderr[-400:]
                print("OK - browser selection, reload, filter, all, detail, clipboard, delivery marks, clear and unchanged journal.")
            finally:
                server.shutdown()
                server.server_close()
if __name__=="__main__":
    run()
