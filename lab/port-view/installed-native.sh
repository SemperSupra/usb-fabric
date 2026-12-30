#!/usr/bin/env bash
# From a clean Linux disposable checkout with Docker, Go, Python, Chrome and Playwright.
set -Eeuo pipefail
cd "$(git rev-parse --show-toplevel)"
test -z "$(git status --porcelain --untracked-files=all)"
export GITHUB_WORKSPACE="$PWD"
export GITHUB_SHA="$(git rev-parse HEAD)"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
lab=lab/port-view
python3 -B "$lab/stage.py" --stage "$work/install"
export PREVIEW_CLIENT="$work/install/bin/r26ctl"
page="$work/install/share/port-view/index.html"
sha256sum "$PREVIEW_CLIENT" "$page" > "$work/files"
# Keep the existing guest, identities, oracles and isolation flags intact.
# The same freshly staged client must be used for all three scenarios.
python3 - "$work/native.sh" <<'PY'
from pathlib import Path
import sys
src = Path("experiments/usb-fabric-r26/integrated/protected_signed_hid_verify.sh").read_text()
needle = "docker run --rm --network none --read-only"
if src.count(needle) != 3 or src.count("docker run ") != 3:
    raise SystemExit("review changed native harness before adapting")
mount = ' --mount "type=bind,src=$PREVIEW_CLIENT,dst=/guest/r26ctl,readonly"'
Path(sys.argv[1]).write_text(src.replace(needle, needle + mount))
PY
bash "$work/native.sh" | tee "$work/native.log"
for marker in R27C_REAL_QEMU_TWO_ED25519_GUEST_RELEASES_AND_DETACH PROTECTED_CONTROLLER_CRASH_RECOVERY_QUARANTINE PROTECTED_STALE_INSTANCE_PRE_INPUT_DENIED PROTECTED_NATIVE_HID_DISPOSABLE_CLEANUP; do
  grep -Fxq "$marker=PASS" "$work/native.log"
done
python3 -B "$lab/native_smoke.py" "$work/native.log" "$page"
sha256sum -c "$work/files"
python3 -B - "$work" <<'PY'
from pathlib import Path
import subprocess
import sys
work = Path(sys.argv[1])
active = work / "install"
prior = {p: p.stat().st_ino for p in active.rglob("*")}
failed = subprocess.run([sys.executable, "-B", "lab/port-view/stage.py", "--stage",
                         str(work / "failed")], env={"PATH": str(work / "empty")},
                        capture_output=True, timeout=30)
if (not failed.returncode or b"FileNotFoundError" not in failed.stderr
        or b"'go'" not in failed.stderr or (work / "failed").exists()
        or prior != {p: p.stat().st_ino for p in active.rglob("*")}):
    raise SystemExit("failed-build rollback mismatch")
PY
sha256sum -c "$work/files"
"$PREVIEW_CLIENT" --help 2>&1 | grep -q -- '-view'
rm -- "$PREVIEW_CLIENT" "$page"
rmdir "$work/install/bin" "$work/install/share/port-view" "$work/install/share" "$work/install"
test -z "$(git status --porcelain --untracked-files=all)"
echo INSTALLED_NATIVE_ROLLBACK_REMOVE_PASS
