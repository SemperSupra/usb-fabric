"""Read the actual CLI snapshots written by protected_signed_hid_verify.sh."""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect


def records(log):
    for line in log.splitlines():
        if line.startswith("PORT_VIEW_JSON "):
            _, op, raw = line.split(" ", 2)
            yield op, raw, json.loads(raw)


def validate(rows):
    required = [(op, state) for state in ("available", "quarantined")
                for op in ("status", "ports")]
    if [(op, obj["state"]) for op, _, obj in rows[:4]] != required:
        raise ValueError("missing or reordered lifecycle")
    for start in (0, 2):
        if rows[start][2] != rows[start + 1][2]:
            raise ValueError("status/ports disagree")


if __name__ == "__main__":
    rows = list(records(Path(sys.argv[1]).read_text()))
    validate(rows)
    for bad in (rows[:3], list(reversed(rows[:4]))):
        try:
            validate(bad)
        except ValueError:
            continue
        raise RuntimeError("accepted incomplete or reversed observations")
    labels = {"available": "Reported available", "quarantined": "Quarantined"}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True)
        for width in (360, 1280):
            for op, raw, obj in rows[:4]:
                page = browser.new_page(viewport={"width": width, "height": 800}, offline=True)
                page.goto(Path(sys.argv[2]).resolve().as_uri())
                page.locator("#file").set_input_files({
                    "name": "port.json", "mimeType": "application/json", "buffer": raw.encode()})
                for field, value in (("state", labels[obj["state"]]), ("port", obj["id"]),
                                     ("gen", obj["generation"]), ("age", "Unknown")):
                    expect(page.locator("#" + field)).to_have_text(value)
                page.close()
                print("NATIVE_VIEW_PASS", width, op, obj["state"])
        browser.close()
