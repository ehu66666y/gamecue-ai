"""Offline smoke test for the shipped WASM file, with Python Playwright and Edge."""
import argparse
from pathlib import Path
import tempfile
import zipfile

from playwright.sync_api import sync_playwright

FILES = {"README.md", "NOTICE", "LICENSE", "Godot-LICENSE.txt", "Godot-COPYRIGHT.txt",
         "NotoSansSC-OFL.txt", "index.html"}


def check(page, url, lang, scene):
    page.goto(url + "#" + lang + "/" + scene)
    page.wait_for_function("document.querySelector('output')?.textContent === '' && window.Engine !== undefined",
                           timeout=20000)
    page.wait_for_timeout(650)
    page.locator("a[aria-current]").wait_for()
    assert page.locator("a[aria-current]").get_attribute("href") == "#" + lang + "/" + scene
    assert page.locator("footer span").text_content().startswith("教学示例" if lang == "zh" else "Teaching example")
    assert "@VERSION@" not in page.locator("footer small").text_content()
    box = page.locator("canvas").bounding_box()
    width = 1280 if scene == "first" else 1000
    scale = box["width"] / width

    def area(x, y, w, h):
        return page.screenshot(clip=dict(x=box["x"] + x * scale, y=box["y"] + y * scale,
                                         width=w * scale, height=h * scale))

    def click(x, y):
        page.mouse.click(box["x"] + x * scale, box["y"] + y * scale)
        page.wait_for_timeout(250)

    # Compare static UI regions. Rain and animated characters are deliberately outside them.
    if scene == "first":
        before = area(833, 500, 360, 43)
        click(980, 284)
        click(980, 342)
        click(980, 402)
        preview = area(833, 500, 360, 43)
        assert preview != before, "No selection after the breakfast aside"
        click(980, 570)
        click(980, 640)
        assert area(833, 500, 360, 43) != preview, "Stale selection survived the swap"
        click(980, 402)
        click(980, 640)
        assert area(833, 500, 360, 43) != preview, "Missing handoff feedback"
    if scene == "habits":
        score = area(15, 480, 170, 50)
        click(720, 407)
        assert score != area(15, 480, 170, 50), "Hidden visitor still scored"
        click(720, 407)
        assert score == area(15, 480, 170, 50), "Score was not restored"
        host = area(415, 480, 200, 50)
        click(910, 407)
        assert host != area(415, 480, 200, 50), "Hands-full veto not reflected"
        assert score == area(15, 480, 170, 50), "Hands changed the classifier input"
    if scene == "crowd":
        click(400, 230)
        page.keyboard.press("Space")
    print(lang, scene, "OK", flush=True)


def verify(path):
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive, sync_playwright() as pw:
        assert set(archive.namelist()) == FILES and archive.testzip() is None
        url = Path(archive.extract("index.html", tmp)).as_uri()
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--enable-unsafe-swiftshader"])
        errors = []
        for lang in ["zh", "en"]:
            for scene in ["first", "habits", "cabin", "crowd"]:
                page = browser.new_page(offline=True, viewport={"width": 1366, "height": 860})
                page.on("request", lambda r: errors.append(r.url[:90]) if not r.url.startswith((url, "blob:", "data:")) else None)
                page.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(str(e)[:200]))
                try:
                    check(page, url, lang, scene)
                finally:
                    page.close()
                    assert not errors, errors
        browser.close()
        print("8 offline scenes checked. No external requests or browser errors.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    verify(parser.parse_args().archive)
