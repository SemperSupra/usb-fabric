"""Linux integration check with the real CLI and an isolated single-port fixture."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(root, cli):
    path = root / "port.sock"
    calls = []
    port = dict(protocol="usb-fabric-r27/v1", id="xhci0/test", device="keyboard",
                generation=9007199254740993, state="available", held=True, occupied=True)

    async def fixture(reader, writer):
        try:
            request = json.loads(await asyncio.wait_for(reader.readline(), timeout=5))
            calls.append(request)
            msg = {"ok": False, "error": "fixture refusal"}
            if len(calls) <= 4:
                if request == {"op": "status"}:
                    msg = dict(ok=True, state="available", port=port)
                elif request == {"op": "ports"}:
                    msg = dict(ok=True, ports=[port])
            writer.write(json.dumps(msg).encode() + b"\n")
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    fixture_server = await asyncio.start_unix_server(fixture, path=path)
    params = StdioServerParameters(command=sys.executable, args=[
        "-B", str(Path(__file__).with_name("observations.py")),
        "--client", str(cli), "--socket", str(path)])
    async with fixture_server, stdio_client(params) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert sorted(t.name for t in tools) == ["usb_ports", "usb_status"]
            assert all(t.annotations.readOnlyHint and not t.inputSchema.get("properties") for t in tools)
            for op in ("status", "ports"):
                proc = await asyncio.create_subprocess_exec(
                    str(cli), "--socket", str(path), "--op", op, "--view",
                    stdout=asyncio.subprocess.PIPE)
                data, _ = await proc.communicate()
                assert proc.returncode == 0
                expected = json.loads(data)
                answer = await session.call_tool("usb_" + op, {})
                assert not answer.isError and answer.structuredContent == expected, answer
                assert expected["held"] and expected["state"] == "held"
                assert expected["generation"] == "9007199254740993"
                assert expected["guest_proof"] == expected["freshness"] == "unknown"
            denied = await session.call_tool("usb_status", {})
            assert denied.isError and "fixture refusal" not in str(denied)
            assert calls == [{"op": o} for o in ("status", "status", "ports", "ports", "status")]
            print("MCP_READ_ONLY_PARITY_PASS tools=2 reads=2 refusal=1 synthetic_only")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(asyncio.wait_for(run(Path(tmp), Path(sys.argv[1]).resolve(strict=True)), 60))
