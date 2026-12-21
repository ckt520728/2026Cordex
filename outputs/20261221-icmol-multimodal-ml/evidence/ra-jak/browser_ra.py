"""以本機 Chrome 驗證 V1 連結、下載與離線結構檢視。"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json

out=Path(__file__).resolve().parent
with sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome",headless=True)
    ctx=b.new_context(viewport={"width":1440,"height":1024})
    errors=[]
    page=ctx.new_page()
    page.set_default_timeout(6000)
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("http://127.0.0.1:8765/?case=V1")
    page.locator("#raLink").wait_for()
    with page.expect_download() as event:
        page.locator("#raLink a[download]").click()
    assert event.value.path().read_bytes()==(out/"RA-JAK-AlphaFold.html").read_bytes()
    page.goto("http://127.0.0.1:8765/reference/ra")
    page.wait_for_selector("#pae")
    page.screenshot(path=out/"PTX3.png")
    ctx.set_offline(True)
    page.goto((out/"RA-JAK-AlphaFold.html").as_uri())
    canvas=page.locator("#backbone")
    snapshot=lambda:canvas.evaluate("c=>c.toDataURL()")
    for acc,span,score in (("P26022","175–381","76.75"),("O95750","51–170","79.81"),("Q16552","53–125","84.31")):
        page.locator(f'#choices button[value="{acc}"]').click()
        assert score in page.inner_text("#proteinInfo")
        assert span==page.inner_text("#range")
        used=canvas.evaluate("""c=>{
          const {width:w,height:h}=c,px=c.getContext('2d').getImageData(0,0,w,h).data
          let left=w,right=0,top=h,bottom=0
          for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(px[4*(y*w+x)+3]){
           left=Math.min(x,left);right=Math.max(x,right);top=Math.min(y,top);bottom=Math.max(y,bottom)
          }
          return Math.max((right-left)/w,(bottom-top)/h)
        }""")
        assert .73<used<.99,(acc,used)
        pic=snapshot()
        canvas.press("ArrowRight")
        assert pic!=snapshot()
        page.click("#focusDomain")
        assert snapshot()!=pic
        if acc=="P26022":
            page.screenshot(path=out/"PTX3-domain.png",full_page=True)
        page.hover("#pae")
        assert " Å" in page.inner_text("#readout")
        page.click("#focusDomain")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.screenshot(path=out/"mobile.png")
    assert not errors,errors
    print("PASS")
    (out/"browser_ra.json").write_text(json.dumps(dict(download=True,offline=True,rotation=True,
        mobile=True,selection=3,domain=True,pae=True,page_errors=errors),indent=2),encoding="utf8")
    b.close()
