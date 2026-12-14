"""Optional browser acceptance. Reuses the local Playwright and Edge setup from tests/playground.py."""
import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile
from playwright.sync_api import sync_playwright


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(browser, url, language, viewport, output):
    errors=[]
    page=browser.new_page(offline=True,viewport=viewport)
    page.on("request",lambda r:errors.append(r.url[:85]) if not r.url.startswith((url,"data:","blob:")) else None)
    page.on("console",lambda m:errors.append(m.text[:200]) if m.type=="error" else None)
    page.on("pageerror",lambda e:errors.append(str(e)[:200]))
    try:
        page.goto(url+"#"+language)
        page.wait_for_function("document.querySelector('output')?.textContent === '' && window.Engine !== undefined",timeout=30000)
        page.wait_for_timeout(750)
        check(page.locator("#lesson").text_content().startswith("双人" if language=="zh" else "Offline"),"language")
        canvas=page.locator("canvas")
        box=canvas.bounding_box()
        scale=box["width"]/1280
        check(abs(box["height"]-800*scale)<1,"canvas stretched")

        def shot(x,y,w,h):
            return page.screenshot(clip=dict(x=box["x"]+x*scale,y=box["y"]+y*scale,width=w*scale,height=h*scale))

        def save(key):
            if output:
                output.mkdir(exist_ok=True,parents=True)
                page.screenshot(path=output/f"{language}-{key}.png")

        def click(x,y):
            page.mouse.click(box["x"]+x*scale,box["y"]+y*scale)
            page.wait_for_timeout(220)

        def label():
            return shot(40,556,870,78)

        def change(old,step):
            end=monotonic()+5
            while monotonic()<end:
                page.wait_for_timeout(120)
                fresh=label()
                if fresh!=old:
                    return fresh
            save("failure")
            raise ValueError("No visible transition at "+step)

        save("start")
        title=shot(64,10,145,45)
        before=label()
        page.keyboard.press("z")
        page.wait_for_timeout(350)
        check(title!=shot(64,10,145,45),"in-engine language did not switch")
        page.keyboard.press("z")
        page.wait_for_timeout(350)
        check(title==shot(64,10,145,45),"language did not restore")
        page.keyboard.press("h")
        shared=change(before,"share")
        click(360,685)
        change(shared,"blind")
        page.wait_for_timeout(1250)
        visible=label()
        page.keyboard.press("v")
        preview=change(visible,"preview")
        check(preview not in (before,shared),"preview returned to the initial state")
        save("preview")
        click(920,680)
        moving=change(preview,"confirm")
        page.keyboard.press("Escape")
        stopped=change(moving,"stop")
        check(stopped!=preview,"stop preserved old consent")
        save("stop")
        page.keyboard.press("p")
        change(stopped,"revoke")
        page.keyboard.press("r")
        page.wait_for_timeout(450)
        check(label()==before,"restart did not reproduce the opening prompt")
        check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"horizontal overflow")
        print(language,viewport,"offline controls OK",flush=True)
    finally:
        page.close()
        check(not errors,str(errors[:6]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--screens",type=Path)
    opt=p.parse_args()
    with TemporaryDirectory() as work, ZipFile(opt.archive) as archive, sync_playwright() as pw:
        check(archive.testzip() is None and set(archive.namelist())=={
            "README.md","NOTICE","LICENSE","Godot-LICENSE.txt","Godot-COPYRIGHT.txt",
            "NotoSansSC-OFL.txt","index.html"},"archive")
        html=archive.read("index.html").decode()
        policy=html.split('Content-Security-Policy" content="',1)[1].split('"',1)[0]
        blocks=re.findall(r"<script>(.*?)</script>",html,flags=re.S)
        check(len(blocks)==2 and "connect-src 'none'" in policy,"offline policy")
        for block in blocks:
            check("'sha256-"+b64encode(sha256(block.encode()).digest()).decode()+"'" in policy,"script digest")
        url=Path(archive.extract("index.html",work)).as_uri()
        browser=pw.chromium.launch(channel="msedge",headless=True,args=["--enable-unsafe-swiftshader"])
        try:
            run(browser,url,"zh",dict(width=1280,height=900),opt.screens)
            run(browser,url,"en",dict(width=1024,height=768),opt.screens)
        finally:
            browser.close()
        print("GLASSHOUSE_WEB_OK")


if __name__=="__main__":
    main()
