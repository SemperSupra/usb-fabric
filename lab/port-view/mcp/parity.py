"""Linux synthetic observational parity. Usage: python -B parity.py STAGE_ROOT.

Requires the MCP lab SDK, Playwright and Chrome. No source on this wire
establishes guest verification or freshness, so neither is simulated as true.
"""
import asyncio
import json
from pathlib import Path
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.async_api import async_playwright, expect


async def run(stage, sock):
    cli = stage / "bin/r26ctl"
    viewer = stage / "share/port-view/index.html"
    adapter = Path(__file__).with_name("observations.py").resolve()
    calls = []
    port = {}

    async def serve(reader, writer):
        try:
            request = json.loads(await asyncio.wait_for(reader.readline(), 5))
            calls.append(request)
            msg = {"ok": False}
            if request == {"op": "status"}:
                msg = dict(ok=True, state=port["state"], port=port)
            if request == {"op": "ports"}:
                msg = dict(ok=True, ports=[port])
            writer.write(json.dumps(msg).encode() + b"\n")
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    async def read(op, *flags):
        proc = await asyncio.create_subprocess_exec(
            str(cli), "--socket", str(sock), "--op", op, *flags,
            stdout=asyncio.subprocess.PIPE)
        data, _ = await proc.communicate()
        assert proc.returncode == 0
        return json.loads(data)

    params = StdioServerParameters(command=sys.executable, args=[
        "-B", str(adapter), "--client", str(cli), "--socket", str(sock)])
    server = await asyncio.start_unix_server(serve, path=sock)
    cases = [
        ("available", False, False, "available", "Reported available"),
        ("available", True, True, "held", "Held · Do not reuse"),
        ("attached", False, True, "attached", "Reported attached"),
        ("quarantined", False, True, "quarantined", "Quarantined"),
    ]
    async with server, stdio_client(params) as streams, async_playwright() as pw:
        browser = await pw.chromium.launch(channel="chrome", chromium_sandbox=True)
        page = await browser.new_page(offline=True)
        await page.goto(viewer.as_uri())
        async with ClientSession(*streams) as session:
            await session.initialize()
            assert sorted(t.name for t in (await session.list_tools()).tools) == ["usb_ports", "usb_status"]
            refused = await session.call_tool("usb_attach", {})
            assert refused.isError and not calls
            count = 0
            for order in (cases, cases[::-1]):
                for state, held, occupied, reported, label in order:
                    for op in ("status", "ports"):
                        count += 1
                        generation = 2**53 + count
                        port = dict(protocol="usb-fabric-r27/v1", id="xhci0/test",
                                    device="keyboard", generation=generation,
                                    held=held, occupied=occupied, state=state)
                        raw = await read(op)
                        assert raw["ok"] and (raw["port"] if op == "status" else raw["ports"][0]) == port
                        wanted = dict(schema="usb-fabric/port-view/v1", id="xhci0/test",
                                      device="keyboard", generation=str(generation),
                                      held=held, state=reported, freshness="unknown", guest_proof="unknown")
                        view = await read(op, "--view")
                        assert view == wanted
                        reply = await session.call_tool("usb_" + op, {})
                        assert not reply.isError and reply.structuredContent == wanted
                        assert calls == [{"op": op}] * 3
                        calls.clear()
                        await page.locator("#file").set_input_files({
                            "name": "sample.json", "mimeType": "application/json",
                            "buffer": json.dumps(view).encode()})
                        await expect(page.locator("#gen")).to_have_text(str(generation))
                        await expect(page.locator("#port")).to_have_text("xhci0/test")
                        await expect(page.locator("#state")).to_have_text(label)
                        await expect(page.locator("#age")).to_have_text("Unknown")
            assert count == 16
            print("OBSERVATION_PARITY_PASS 16 scenarios x 4 interfaces, unknown tool refused")
        await browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(asyncio.wait_for(run(Path(sys.argv[1]).resolve(strict=True),
                                         Path(tmp) / "fixture.sock"), 120))
