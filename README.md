# USB Connection Fabric

Fabric coordinates device leases and attachment across two profiles, native QEMU HID and managed Linux USB/IP. This repository contains pre-release source and a Linux developer preview. Production use and physical hardware support remain unqualified.

## Try the preview

Open [the viewer](lab/port-view/index.html) locally to explore a synthetic example without a VM. To build the client and stage the viewer from a clean Linux checkout with Python 3.10+ and Go 1.23+, follow the [quick start](lab/port-view/README.md).

- **Operators** can import a snapshot, inspect the reported port state and see whether reuse is on hold. The viewer has no live controls.
- **Automation** can run `python3 -B lab/port-view/stage.py` for two disposable builds, inventory checks and cleanup.
- **Reasoning actors** can consume `r26ctl --socket "$SOCKET" --op ports --view` against an authorized local test controller. Require a successful exit and the supported JSON schema. A snapshot provides no authorization. Missing freshness and guest evidence remain unknown.

The stage includes only the CLI and the HTML viewer. The controller, guest image and test identities stay outside that package.

## Reproduce the experiments

- [Linux guest keyboard and tablet](lab/linux-usb-demo/README.md) checks guest-visible events.
- [Standalone QEMU USB evaluation](lab/qemu-usb-demo/README.md) covers a separate virtual-device fixture.
- [Integration source](experiments/usb-fabric-r26/integrated) contains the host controller and native test harness.

These results do not establish remote USB/IP acceptance. See [current work](CURRENT_TASK.md), [issue #3](https://github.com/SemperSupra/usb-fabric/issues/3) and [contributor instructions](AGENTS.md).
