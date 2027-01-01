# Current work — USB Connection Fabric

Read [AGENTS.md](AGENTS.md) and [issue #3](https://github.com/SemperSupra/usb-fabric/issues/3) for current claims and receipts. Check the latest main revision before starting. Source integration via #44 and #32 is complete. Licensing, publication and production release remain separate decisions.

## Developer preview

From a clean disposable Linux checkout, start with the [staging instructions](lab/port-view/README.md). Verify the two-file inventory, rollback and guest-visible results separately. An offline viewer import is not continuous monitoring. Never convert an observation into a lease.

## Native v3 opt-in for new installations only (#7)

Linux library callers must independently verify a new installation, retain exclusive host ownership, and provision a stable private directory (0700, same owner, absolute canonical path, hard links and directory sync supported). Only then call `Store.PersistNativeBoundHeld(0, identity, pinnedPublicKey)` with release sequence 1. Success creates v3 HELD. It grants no input or lease. Existing paths are conflicts. Leave legacy installations unchanged. Never infer first installation from missing state, migrate records, or fall back to another reader.

On restart use `ReadNativeBoundHeld` with independently sourced launch and key pins. Fence on any error or uncertainty, including missing files, partial writes and failed sync. Preserve evidence and keep HELD. Older readers cannot use v3. No automatic rollback or recovery. The preview installer does not provision journals.

From `experiments/usb-fabric-r26/integrated` run `go test -race -count=10 -run 'TestNativeInstall|TestReopenNativeHeld' ./heldledger` on Linux.

## Remaining acceptance

- Native profile [#7](https://github.com/SemperSupra/usb-fabric/issues/7) needs independent freshness and guest-evidence binding before verified state can be displayed. Keep HELD on uncertainty.
- Managed profile [#11](https://github.com/SemperSupra/usb-fabric/issues/11) retains its own first-admission, recovery and network qualification gates.
- Check operational journeys independently for humans, automation and reasoning actors. Preserve negative results and distinguish fixture, guest and physical evidence.

## Historical source checks

The [P0 manifest](docs/migration/p0-prerequisite-convergence.json) describes the earlier combined candidate. Run `python3 -B qualification/verify-p0-convergence.py` and `python3 -B qualification/verify-three-kernel-adoption.py` only at their historical #21 baseline `3c1f75ddd728e1edeca4891e0cfc00b1f294e79c`. Later source includes the reviewed #29 diagnostics change. Requalify current source independently.
