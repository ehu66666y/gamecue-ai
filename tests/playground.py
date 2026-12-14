"""Offline smoke test for the shipped WASM file, with Python Playwright and Edge."""
import argparse
from base64 import b64encode
import hashlib
import re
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
    assert page.locator("nav a").count() == 6
    assert page.locator("canvas").get_attribute("aria-label") == page.locator("a[aria-current]").text_content()
    width = 1280 if scene in ("first", "shelter") else 1000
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
    if scene == "shelter":
        # Text-only regions, away from the moving blind, chime, rainfall and clock.
        def evidence():
            return area(401, 411, 143, 36)
        def permission():
            return area(1062, 679, 187, 36)
        def receipt():
            return area(722, 464, 438, 29)
        def changed(read, original):
            for _ in range(28):
                page.wait_for_timeout(100)
                current = read()
                if current != original:
                    return current
            raise AssertionError("Unchanged shelter display: " + read.__name__)
        screen, allowed, hidden = evidence(), permission(), receipt()
        plays = page.evaluate("window.chimePlayback.length")
        page.keyboard.press("l")
        page.wait_for_function("count => window.chimePlayback.length > count", arg=plays, timeout=5000)
        played = page.evaluate("window.chimePlayback.at(-1)")
        assert played["duration"] > 0.9 and played["level"] > 0, played
        page.keyboard.press("p")
        page.wait_for_timeout(200)
        assert receipt() == hidden, "A blind preview must not arm"
        page.keyboard.press("w")
        changed(evidence, screen)
        page.wait_for_timeout(650)
        ready = receipt()
        assert ready != hidden, "Sight alone did not reveal a permitted object"
        page.keyboard.press("p")
        changed(receipt, ready)
        page.keyboard.press("c")
        page.wait_for_timeout(120)
        page.keyboard.press("Escape")
        page.wait_for_timeout(320)
        stopped = receipt()
        assert stopped not in (ready, hidden)
        page.wait_for_timeout(2600)
        assert receipt() == stopped, "The earlier check survived a cancellation"
        page.keyboard.press("h")
        changed(permission, allowed)
        page.keyboard.press("h")
        page.wait_for_timeout(300)
        assert permission() == allowed, "Restoring host permission failed"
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
        html = archive.read("index.html").decode("utf8")
        policy = html.split('Content-Security-Policy" content="', 1)[1].split('"', 1)[0]
        blocks = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
        assert len(blocks) == 2 and "connect-src 'none'" in policy
        assert "'unsafe-inline'" not in policy.split("script-src ", 1)[1].split(";", 1)[0]
        for block in blocks:
            key = b64encode(hashlib.sha256(block.encode()).digest()).decode("ascii")
            assert f"'sha256-{key}'" in policy
        url = Path(archive.extract("index.html", tmp)).as_uri()
        browser = pw.chromium.launch(channel="msedge", headless=True, args=["--enable-unsafe-swiftshader"])
        errors = []
        for lang in ["zh", "en"]:
            for scene in ["shelter", "first", "habits", "cabin", "crowd"]:
                page = browser.new_page(offline=True, viewport={"width": 1366, "height": 860})
                if scene == "shelter":
                    # Observe only buffers scheduled by the offline game. Do not
                    # request a microphone, read system audio or change volume.
                    page.add_init_script("""(() => {
                        window.chimePlayback = [];
                        const start = AudioBufferSourceNode.prototype.start;
                        AudioBufferSourceNode.prototype.start = function(...args) {
                            const result = start.apply(this, args);
                            if (this.buffer) {
                                const samples = this.buffer.getChannelData(0);
                                let level = 0;
                                for (const s of samples) level = Math.max(level, Math.abs(s));
                                window.chimePlayback.push({duration:this.buffer.duration, level});
                            }
                            return result;
                        };
                    })()""")
                page.on("request", lambda r: errors.append(r.url[:90]) if not r.url.startswith((url, "blob:", "data:")) else None)
                page.on("console", lambda m: errors.append(m.text[:200]) if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(str(e)[:200]))
                try:
                    check(page, url, lang, scene)
                finally:
                    page.close()
                    assert not errors, errors
        browser.close()
        print("10 offline scene and language pairs checked. No external requests or browser errors.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    verify(parser.parse_args().archive)
