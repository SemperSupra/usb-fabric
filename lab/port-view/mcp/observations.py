"""Local read-only MCP laboratory adapter for a trusted staged CLI."""
import argparse
from pathlib import Path
import subprocess
from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_id: Literal["usb-fabric/port-view/v1"] = Field(alias="schema")
    id: str = Field(min_length=1)
    device: str = Field(min_length=1)
    generation: str = Field(pattern=r"^(0|[1-9][0-9]{0,19})$")
    state: Literal["available", "reserved", "attached", "held", "quarantined", "unknown"]
    held: bool
    freshness: Literal["unknown", "stale"]
    guest_proof: Literal["unknown"]


def serve(client: Path, socket: Path):
    server = FastMCP("USB Fabric observations")
    hints = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

    def read(op):
        try:
            result = subprocess.run(
                [str(client), "--socket", str(socket), "--op", op, "--view"],
                capture_output=True, check=True, timeout=28)
            view = Observation.model_validate_json(result.stdout)
            if (view.state == "held") != view.held or int(view.generation) >= 2**64:
                raise ValueError
            if view.freshness == "stale" and not view.held and view.state != "unknown":
                raise ValueError
            return view.model_dump(by_alias=True)
        except (OSError, ValueError, subprocess.SubprocessError):
            raise RuntimeError("Observation unavailable. No action authorized.") from None

    @server.tool(annotations=hints, structured_output=True)
    def usb_status() -> dict[str, object]:
        """Read one reported port state. No freshness, guest verification or grant."""
        return read("status")

    @server.tool(annotations=hints, structured_output=True)
    def usb_ports() -> dict[str, object]:
        """Inspect the single port profile. A held port must not be reused."""
        return read("ports")

    server.run(transport="stdio")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", type=Path, required=True)
    parser.add_argument("--socket", type=Path, required=True)
    args = parser.parse_args()
    if not args.client.is_absolute() or not args.socket.is_absolute():
        parser.error("use absolute paths")
    serve(args.client.resolve(strict=True), args.socket)
