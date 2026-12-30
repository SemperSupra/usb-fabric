# Local MCP observation trial

This optional lab uses Python 3.12 and the MCP Python SDK. Keep it separate from the two-file preview. Run in an isolated virtual environment on Linux. From the repository root with a trusted staged client at an absolute path:

```sh
python -m pip install 'mcp==1.29.0'
python -B lab/port-view/mcp/smoke.py "$CLIENT"
```

The smoke test creates a disposable synthetic socket. A local stdio client may start `python -B lab/port-view/mcp/observations.py --client "$CLIENT" --socket "$SOCKET"` with operator-selected absolute paths to the trusted binary and the authorized lab controller. Use only a read-only controller identity. The two tools accept no parameters and never request an operation other than status or ports. No network listener, remote registration or live connection control is included. Respect HELD and unknown evidence. Neither a generation nor a successful read grants access.
