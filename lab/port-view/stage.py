"""Linux developer staging. Run without arguments for disposable qualification."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MODULE = HERE.parents[1] / "experiments/usb-fabric-r26/integrated"
CLI = "bin/r26ctl"
HTML = "share/port-view/index.html"
FILES = {CLI: 0o755, HTML: 0o644}
DIRS = {"bin", "share", "share/port-view"}


def inventory(root):
    entries = {p.relative_to(root).as_posix(): p for p in root.rglob("*")}
    if set(entries) != DIRS | FILES.keys():
        raise ValueError("unexpected inventory")
    for name, path in entries.items():
        meta = path.lstat()
        if name in DIRS:
            if not stat.S_ISDIR(meta.st_mode):
                raise ValueError("invalid directory")
        elif (not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1
              or stat.S_IMODE(meta.st_mode) != FILES[name]):
            raise ValueError("invalid file or mode")
    return {name: hashlib.sha256(entries[name].read_bytes()).hexdigest() for name in FILES}


def stage(root):
    root.mkdir(mode=0o700)  # Reject existing destinations, including symlinks.
    try:
        for name in FILES:
            (root / name).parent.mkdir(parents=True)
        subprocess.run(["go", "build", "-trimpath", "-buildvcs=false", "-o",
                        str(root / CLI), "./cmd/controlcli"], cwd=MODULE, check=True,
                       env=dict(os.environ, CGO_ENABLED="0", GOTOOLCHAIN="local",
                                GOPROXY="off", GOWORK="off", GOFLAGS=""))
        shutil.copyfile(HERE / "index.html", root / HTML)
        for name, mode in FILES.items():
            (root / name).chmod(mode)
        result = inventory(root)
        help_text = subprocess.check_output([root / CLI, "--help"], stderr=subprocess.STDOUT)
        if b"-view" not in help_text:
            raise ValueError("missing view flag")
        return result
    except BaseException:
        shutil.rmtree(root)
        raise


def qualify():
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "one", Path(tmp) / "two"
        first, second = stage(a), stage(b)
        if first != second:
            raise RuntimeError("rebuild mismatch")
        try:
            stage(a)
        except FileExistsError:
            if inventory(a) != first:
                raise RuntimeError("existing stage changed")
        else:
            raise RuntimeError("stage overwrite")
        for case in ("extra", "mode", "link", "missing"):
            with tempfile.TemporaryDirectory(dir=tmp) as clone:
                root = Path(clone) / "copy"
                shutil.copytree(a, root)
                page = root / HTML
                if case == "extra":
                    (root / "unexpected").touch()
                elif case == "mode":
                    page.chmod(0o755)
                else:
                    page.unlink()
                    if case == "link":
                        page.symlink_to(a / HTML)
                try:
                    inventory(root)
                except ValueError:
                    continue
                raise RuntimeError("accepted " + case)
        print("TWO_BUILDS_MATCH", first)
    if Path(tmp).exists():
        raise RuntimeError("cleanup failed")
    print("NEGATIVES_AND_CLEANUP_PASS")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        qualify()
    elif len(sys.argv) == 3 and sys.argv[1] == "--stage":
        print(stage(Path(sys.argv[2]).absolute()))
    else:
        sys.exit("usage: python3 stage.py [--stage NEW_DIRECTORY]")
