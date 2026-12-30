"""From repo root: python3 -B lab/port-view/qualify.py (Linux, Go 1.23+).

Exercise the documented two-file client stage, never a service installation.
Only test-created directories are removed.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

LAB = Path("lab/port-view").resolve()
CLI = "bin/r26ctl"
PAGE = "share/port-view/index.html"
FILES = {CLI: 0o755, PAGE: 0o644}
DIRS = ("share/port-view", "share", "bin")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(root):
    require(stat.S_ISDIR(root.lstat().st_mode), "stage root changed type")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*")}
    require(actual == set(DIRS) | set(FILES), "unexpected stage inventory")
    for name in DIRS:
        require(stat.S_ISDIR((root / name).lstat().st_mode), name)
    for name, mode in FILES.items():
        meta = (root / name).lstat()
        require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1
                and stat.S_IMODE(meta.st_mode) == mode, name)
    hashes = {name: digest(root / name) for name in FILES}
    require(hashes[PAGE] == digest(LAB / "index.html"), "viewer differs from source")
    return hashes


def invoke(dest, *, missing_go=False):
    env = os.environ.copy()
    if missing_go:
        # Force failure after stage.py creates its new root and directories.
        env["PATH"] = str(dest.parent / "empty-path")
    return subprocess.run([sys.executable, "-B", str(LAB / "stage.py"), "--stage", str(dest)],
                          text=True, capture_output=True, timeout=180, env=env)


def cycle():
    with tempfile.TemporaryDirectory(prefix="usb stage ") as tmp:
        parent = Path(tmp)
        stage, candidate = parent / "installed", parent / "candidate"
        result = invoke(stage)
        require(result.returncode == 0, result.stderr)
        hashes = inspect(stage)
        require(ast.literal_eval(result.stdout) == hashes, "receipt differs from installed bytes")
        original = {p: p.lstat().st_ino for p in [stage, *stage.rglob("*")]}
        refused = invoke(stage)
        require(refused.returncode != 0 and "FileExistsError" in refused.stderr,
                "existing destination was not explicitly refused")
        failed = invoke(candidate, missing_go=True)
        require(failed.returncode != 0 and "FileNotFoundError" in failed.stderr
                and "'go'" in failed.stderr, "failed-build control missed its target")
        require(set(parent.iterdir()) == {stage}, "partial candidate survived rollback")
        require(inspect(stage) == hashes and all(p.lstat().st_ino == ino
                for p, ino in original.items()), "installed stage changed")
        help_text = subprocess.check_output([stage / CLI, "--help"], stderr=subprocess.STDOUT,
                                            timeout=10)
        require(b"-view" in help_text, "installed client unusable after rollback")
        for name in FILES:
            (stage / name).unlink()
        for name in DIRS:
            (stage / name).rmdir()
        stage.rmdir()
        require(not any(parent.iterdir()), "uninstall left files")
    require(not parent.exists(), "temporary root survived cleanup")
    return hashes


if __name__ == "__main__":
    first, second = cycle(), cycle()
    require(first == second, "independent installations differ")
    print("STAGE_INSTALL_ROLLBACK_REMOVE_PASS", json.dumps(first, sort_keys=True))
