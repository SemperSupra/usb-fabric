# Inspect a USB port snapshot

This Linux developer preview contains a command-line client and an offline HTML viewer. You can try the viewer without running a VM. The client needs a separately running, authorized local test controller for real observations. The package does not install a controller, USB driver or service.

## See the sample

Open [index.html](index.html) locally in Chrome. The initial synthetic keyboard is held. Switch English, German or Thai and try the light, dark and system themes. Loading a local file replaces the sample. The page makes no network requests and cannot attach or release a device.

## Stage from the repository root

Use a clean Linux amd64 checkout with Python 3.10+ and Go 1.23+ installed locally. Only the standard libraries and sibling Go sources are needed for staging. The following commands create a private temporary directory and a new subdirectory for the two files.

```sh
work=$(mktemp -d) || exit 1
python3 -B lab/port-view/stage.py --stage "$work/preview" || exit 1
"$work/preview/bin/r26ctl" --help
printf 'Open %s in Chrome\n' "$work/preview/share/port-view/index.html"
```

Staging refuses an existing destination. For a disposable two-build comparison and negative inventory tests, run `python3 -B lab/port-view/stage.py` without arguments. To test synthetic same-generation and expiration cases, run `python3 -B lab/port-view/witness_cases.py`. This checks the expected evidence rules separately from the controller.

## Export and inspect

Set `SOCKET` to an authorized lab controller Unix socket. From the same shell, only import the file if the command succeeds.

```sh
if "$work/preview/bin/r26ctl" --socket "${SOCKET:?Set the lab socket path}" --op ports --view > "$work/port.json"; then
    printf 'Select %s in the viewer\n' "$work/port.json"
else
    rm -f -- "$work/port.json"
    printf 'No valid observation. Check the controller and socket.\n' >&2
fi
```

Use `status` for the single port. Both read operations yield one `usb-fabric/port-view/v1` object for this single-port profile. Never combine `--view` with `--batch`. Exit 2 indicates incorrect usage. Exit 3 indicates execution failure. Scripts and reasoning actors should reject a nonzero exit, malformed JSON or an unsupported schema. Keep generation as a decimal string. It cannot identify a lease by itself.

**Held** means do not reuse. **Reported available** describes a prior observation and cannot authorize a connection. Freshness and guest proof are unknown on this wire. Even a valid file can be old. The viewer does not automatically refresh. An expired observation cannot establish current availability. The raw controller response without `--view` is a different format.

## Remove this stage

Close the page. From the same shell, if you no longer need this export, remove only the named files and empty directories.

```sh
(
  cd "${work:?Use the staging shell}" || exit 1
  rm -f -- port.json preview/bin/r26ctl preview/share/port-view/index.html
  rmdir preview/share/port-view preview/share preview/bin preview
) && rmdir "$work"
```

No guest image, test key, broker or actuator is part of the staged pair. No production trust or physical USB claim is made.
