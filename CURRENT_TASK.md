# Current work — USB Connection Fabric

Read [AGENTS.md](AGENTS.md) and [issue #3](https://github.com/SemperSupra/usb-fabric/issues/3) for current claims and receipts. Check the latest main revision before starting. Source integration via #44 and #32 is complete. Licensing, publication and production release remain separate decisions.

## Developer preview

From a clean disposable Linux checkout, start with the [staging instructions](lab/port-view/README.md). Verify the two-file inventory, rollback and guest-visible results separately. An offline viewer import is not continuous monitoring. Never convert an observation into a lease.

## Remaining acceptance

- Native profile [#7](https://github.com/SemperSupra/usb-fabric/issues/7) needs independent freshness and guest-evidence binding before verified state can be displayed. Keep HELD on uncertainty.
- Managed profile [#11](https://github.com/SemperSupra/usb-fabric/issues/11) retains its own first-admission, recovery and network qualification gates.
- Check operational journeys independently for humans, automation and reasoning actors. Preserve negative results and distinguish fixture, guest and physical evidence.

## Historical source checks

The [P0 manifest](docs/migration/p0-prerequisite-convergence.json) describes the earlier combined candidate. Run `python3 -B qualification/verify-p0-convergence.py` and `python3 -B qualification/verify-three-kernel-adoption.py` only at their historical #21 baseline `3c1f75ddd728e1edeca4891e0cfc00b1f294e79c`. Later source includes the reviewed #29 diagnostics change. Requalify current source independently.
