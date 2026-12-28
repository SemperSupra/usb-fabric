# USB Connection Fabric

Connection authority for virtual and managed USB devices. The intended product owns the versioned resource/lease contract, durable journal, native QEMU backend and managed USB/IP broker. Native and managed are separate release profiles.

**Status: pre-release evaluation available; integrated product source acceptance and release are pending.**

## Try the current evaluation

- [Linux guest USB keyboard evaluation](lab/linux-usb-demo/README.md): reproducible isolated QEMU/Linux workset with guest USB enumeration and functional keyboard observation.
- [QEMU USB evaluation image](lab/qemu-usb-demo/README.md): standalone public evaluation fixture.

These evaluations exercise stock virtual devices, not a released Fabric service. Follow the fixture instructions on a disposable environment. Build and verify the evidence checksums before interpreting results. The lab README describes prerequisites, limitations and evidence outputs. No physical peripheral, managed USB/IP, tablet functional input, or production authorization is asserted by the current default branch.

## Product scope and priorities

- First planned profile: native QEMU HID, with independently accepted installation, lifecycle and compatibility evidence.
- Follow-on profile: managed Linux USB/IP, separately qualified.
- Excluded: network enforcement service, appliance fleet scheduler, application consent UI, private evidence or credentials.

The product migration and integration remain tracked in [#3](https://github.com/SemperSupra/usb-fabric/issues/3). Existing candidate and evaluation history remains intact; source and evidence remain authoritative at their existing locations until verified cutover. No product release or production use is authorized by this README.

## Contributing

Use issue-linked branches and reviewed pull requests. Preserve exact source provenance, negative evidence, resource and cleanup receipts. Use only admitted zero-incremental-cost execution; private source never enters public runners. No production, physical HIL or release promotion by evaluation.
