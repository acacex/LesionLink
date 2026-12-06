"""Run with the installed QA Python containing Playwright; only contact loopback."""
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.request
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
PIN = "c84bba2d78fe4c387ce72c6a960ad1bc383714f48cdcf62c3304e6b6c422d520"
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
env = dict(os.environ, LESIONLINK_RUNTIME_ROOT=str(ROOT/"public_demo"),
           LESIONLINK_RUNTIME_DESCRIPTOR_SHA256=PIN, HF_HUB_OFFLINE="1",
           HF_HOME=str(ROOT/".judge-venv/hf-cache"), STREAMLIT_BROWSER_GATHER_USAGE_STATS="false")
process = subprocess.Popen([str(ROOT/".judge-venv/Scripts/python.exe"), "-I", "-B", "-m", "streamlit",
                            "run", "dashboard/app.py", "--server.address=127.0.0.1",
                            f"--server.port={port}", "--server.headless=true", "--server.fileWatcherType=none",
                            "--server.enableCORS=true", "--server.enableXsrfProtection=true",
                            "--server.enableStaticServing=false", "--client.toolbarMode=viewer",
                            "--client.showErrorDetails=none"], cwd=ROOT, env=env)
try:
    for _ in range(100):
        try:
            with urllib.request.urlopen(url+"/_stcore/health",timeout=1) as response:
                assert response.status == 200 and response.read() == b"ok"
            break
        except OSError:
            time.sleep(.2)
    else:
        raise RuntimeError("Loopback service did not start")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--disable-background-networking"])
        pages = []
        errors = []
        for width in (1280, 390):
            ctx = browser.new_context(viewport={"width": width, "height": 900})
            ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url+"/") else r.abort())
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            expect(page.get_by_role("button", name="Find Similar Images")).to_be_visible(timeout=45000)
            pages.append(page)
        page, mobile = pages
        preview = mobile.locator('[data-testid="stImage"] img').first
        old_src = preview.get_attribute("src")
        mobile.get_by_role("combobox").click()
        mobile.get_by_role("combobox").press("ArrowDown")
        mobile.get_by_role("combobox").press("Enter")
        expect(preview).not_to_have_attribute("src",old_src,timeout=10000)
        for p in pages:
            p.get_by_role("button", name="Find Similar Images").click()
        for p in pages:
            expect(p.get_by_text("5 ranked candidates", exact=True)).to_be_visible(timeout=180000)
            expect(p.locator(".rank-heading")).to_have_count(5)
            assert p.locator(".scoreline b").count() == 5
            assert p.get_by_text("Reveal Validation Ground Truth").count() == 0
            assert p.locator('[data-testid="stException"]').count() == 0
            assert p.locator('[data-testid="stImage"] img').evaluate_all("(imgs)=>imgs.length===6 && imgs.every(i=>i.complete && i.naturalWidth>0)")
        for p in pages:
            print("rendered", p.locator(".scoreline b").all_text_contents(), flush=True)
        expect(page.locator(".scoreline b").first).to_have_text("0.9165")
        expect(mobile.locator(".scoreline b").first).to_have_text("0.9148")
        page.wait_for_function("window.__lesionlinkSequenceDebugV14?.status === 'completed'", timeout=45000)
        assert page.evaluate("window.__lesionlinkScrollGateDebugV14.enabled === false")
        mobile.emulate_media(reduced_motion="reduce")
        mobile.get_by_role("combobox").click()
        mobile.get_by_role("combobox").press("ArrowDown")
        mobile.get_by_role("combobox").press("ArrowDown")
        mobile.get_by_role("combobox").press("Enter")
        mobile.get_by_role("button", name="Find Similar Images").click()
        expect(mobile.locator(".scoreline b").first).to_have_text("0.9233", timeout=45000)
        mobile.wait_for_function("window.__lesionlinkRuntimeDebugV14?.motionEnabled === false")
        for p in pages:
            assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        previous_result_id = page.locator(".results-scroll-target").get_attribute("id")
        before = page.locator(".scoreline b").all_text_contents()
        page.get_by_role("button", name="Find Similar Images").click()
        expect(page.locator(".results-scroll-target")).not_to_have_attribute("id", previous_result_id, timeout=45000)
        expect(page.locator(".scoreline b")).to_have_text(before)
        for label in ("Model Evaluation","About LesionLink","Try Retrieval"):
            page.get_by_text(label, exact=True).first.click()
            if label == "Try Retrieval":
                expect(page.get_by_role("button",name="Find Similar Images")).to_be_visible()
            else:
                expect(page.get_by_role("heading",name=label,exact=True)).to_be_visible()
        assert not errors, errors
        browser.close()
        print("PASS loopback health, two independent desktop/mobile sessions, different queries, six decoded images, five scores, repeat search, navigation, no reveal control or page errors")
finally:
    process.terminate()
    process.wait(timeout=20)
