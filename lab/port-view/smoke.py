"""Run with python smoke.py /path/to/controlcli and Playwright + Chrome."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright, expect


def sample(directory):
    path = str(directory / "port.sock")
    with socket.socket(socket.AF_UNIX) as server:
        server.settimeout(8)
        server.bind(path)
        server.listen(1)
        with subprocess.Popen([sys.argv[1], "--socket", path, "--view", "--op", "ports"],
                              stdout=subprocess.PIPE) as cli:
            with server.accept()[0] as peer:
                peer.settimeout(5)
                assert json.loads(peer.makefile("rb").readline()) == {"op": "ports"}
                port = dict(protocol="usb-fabric-r27/v1", id="xhci0/test",
                            device="keyboard", generation=9007199254740993,
                            held=True, occupied=True, state="available")
                peer.sendall((json.dumps(dict(ok=True, ports=[port])) + "\n").encode())
            raw, _ = cli.communicate(timeout=10)
            assert cli.returncode == 0
            obj = json.loads(raw)
            assert obj["generation"] == "9007199254740993"
            assert obj["state"] == "held" and obj["guest_proof"] == "unknown"
            return obj


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    fixture = sample(Path(tmp))
    browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
    errors = []
    for width in [360, 1280]:
        page = browser.new_page(viewport={"width": width, "height": 800}, offline=True)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(Path(__file__).with_name("index.html").resolve().as_uri())
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement !== document.body")
        expect(page.locator("#source")).to_have_text("Synthetic sample")
        for lang in ["de", "th", "en"]:
            page.select_option("#lang", lang)
            expect(page.locator("html")).to_have_attribute("lang", lang)
            for mode in ["light", "dark", "system"]:
                page.select_option("#mode", mode)
                if mode != "system":
                    expect(page.locator("html")).to_have_attribute("data-mode", mode)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,lang,mode)

        def upload(obj):
            page.locator("#file").set_input_files({
                "name": "sample.json", "mimeType": "application/json",
                "buffer": json.dumps(obj).encode()})

        upload(fixture)
        expect(page.locator("#port")).to_have_text("xhci0/test")
        expect(page.locator("#gen")).to_have_text("9007199254740993")
        expect(page.locator("#state")).to_contain_text("Do not reuse")
        upload(dict(fixture, freshness="stale"))
        expect(page.locator("#age")).to_have_text("Stale")
        expect(page.locator("#state")).to_contain_text("Do not reuse")
        upload(dict(fixture, freshness="stale", held=False, state="available"))
        expect(page.locator("#state")).to_have_text("Unknown")
        upload(dict(fixture, guest_proof="verified"))
        expect(page.locator("article")).to_be_hidden()
        page.locator("#sample").press("Enter")
        expect(page.locator("article")).to_be_visible()
        expect(page.locator("#port")).to_have_text("port-01")
        print(width, "PASS CLI export, keyboard, locales, themes, stale and invalid")
        page.close()
    browser.close()
    assert not errors, errors
