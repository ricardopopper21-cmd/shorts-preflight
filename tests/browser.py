"""Offline editor smoke test. Run with Python, Playwright, Chromium and FFmpeg."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "Shorts-Preflight.html").as_uri()


def check_editor(browser, folder, width, height):
    page = browser.new_page(viewport={"width": width, "height": height})
    page.set_default_timeout(8000)
    errors, requests = [], []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("request", lambda r: requests.append(r.url) if r.url.startswith("http") else None)
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(APP)
    expect(page.locator("#score")).to_have_text("3 to review")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=str(ROOT / f"preview-{width}.png"), full_page=True)
    page.click("#repair")
    expect(page.locator("#plan")).to_contain_text("trim 200 ms")
    page.click("#apply")
    expect(page.locator("#score")).to_have_text("1 to review")
    page.check("#filter")
    page.locator(".cue:visible").click()
    page.fill("#editText", "Sunrise!")
    page.click("#apply")
    expect(page.locator("#score")).to_have_text("Checks passed")
    page.click("#undo")
    expect(page.locator("#score")).to_have_text("1 to review")
    page.click("#shift")
    page.check("#drift")
    page.fill("#finalDelta", "100")
    page.click("#apply")
    page.select_option("#format", "VTT")
    with page.expect_download() as downloaded:
        page.click("#save")
    out = downloaded.value.path().read_text(encoding="utf-8")
    assert out.startswith("WEBVTT") and "00:00:09.600" in out
    # Exercise real local media and subtitle import, including simultaneous selection.
    page.set_input_files("#files", [folder / "test.webm", ROOT / "examples/clean.srt"])
    expect(page.locator("#fileName")).to_contain_text("90 × 160")
    expect(page.locator("#score")).to_have_text("1 to review")
    page.click("#play")
    page.wait_for_function("document.querySelector('video').currentTime > 0.05")
    page.click("#paste")
    page.fill("#pasted", "1\n00:00:00,000 --> 00:00:00,900\n<img src=x>")
    page.click("#apply")
    expect(page.locator("#words")).to_have_text("<img src=x>")
    assert page.locator("#words img").count() == 0
    assert not errors, errors
    assert not requests, requests
    page.close()
    print(f"Passed at {width} x {height}")


if __name__ == "__main__":
    with sync_playwright() as pw, TemporaryDirectory() as temp:
        folder = Path(temp)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "color=size=90x160:rate=30:duration=1", "-c:v", "libvpx",
                        str(folder / "test.webm")], check=True)
        browser = pw.chromium.launch()
        for viewport in [(1200, 920), (390, 844)]:
            check_editor(browser, folder, *viewport)
        browser.close()
