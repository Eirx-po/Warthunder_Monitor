"""
War Thunder HUD - dependency bootstrap (runs BEFORE any PyQt5 import).

Why this exists
---------------
The managed python's site-packages is wiped periodically, which removes
PyQt5.  Every GUI component imports PyQt5 at module import time, and they
all run under pythonw (no console), so a missing PyQt5 looks like
"double-click did nothing" -- the traceback is swallowed.

This module uses ONLY the standard library and never imports PyQt5 itself,
so it can run even when PyQt5 is completely gone.  It ensures:

  1. the persistent workspace venv (.venv_wt) exists;
  2. that venv can import PyQt5;
  3. if not, installs it with ``pip install PyQt5 --no-cache-dir``.

All output goes to wt_deps.log (gitignored via *.log).  No console window,
no popup on the success path -- it must not disturb the game.

Usage
-----
    python wt_deps.py              # ensure venv + PyQt5, exit 0 on success
    python wt_deps.py --check      # same (explicit alias for launchers)
    python wt_deps.py --dry-run    # report status only, never install

Exit codes: 0 = dependencies ready, 1 = failed (see wt_deps.log).
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(HERE, ".venv_wt")
LOG_PATH = os.path.join(HERE, "wt_deps.log")
REQUIREMENT = "PyQt5"

CREATE_NO_WINDOW = 0x08000000


# ------------------------------------------------------------ logging
def log(message, log_path=None):
    """Append one line to the bootstrap log. Never raises."""
    path = log_path or LOG_PATH
    try:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(path, "a", encoding="utf-8", errors="replace") as fh:
            fh.write("%s %s\n" % (stamp, message))
    except Exception:
        pass


# ------------------------------------------------------------ process runner
def default_runner(argv, timeout=300):
    """Run a subprocess with no console window; return CompletedProcess-like.

    stdout and stderr are merged into ``.stdout`` so failures can be logged
    in one place.  Kept as a plain function so tests can inject a stub.
    """
    kwargs = dict(
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        errors="replace",
        timeout=timeout,
    )
    if os.name == "nt":
        kwargs["creationflags"] = CREATE_NO_WINDOW
    return subprocess.run(argv, **kwargs)


def _base_python():
    """Pick the interpreter used to CREATE the venv.

    pythonw.exe can run this stdlib-only script, but venv creation is more
    reliable with the matching python.exe, so prefer it when present.
    """
    exe = sys.executable or ""
    if exe.lower().endswith("pythonw.exe"):
        sibling = os.path.join(os.path.dirname(exe), "python.exe")
        if os.path.isfile(sibling):
            return sibling
    return exe


def venv_python(venv_dir=None):
    """Path to the venv's python.exe (the one pip/HUD detection uses)."""
    venv = venv_dir or VENV_DIR
    if os.name == "nt":
        return os.path.join(venv, "Scripts", "python.exe")
    return os.path.join(venv, "bin", "python")


# ------------------------------------------------------------ checks
def has_pyqt5(python_exe, runner=None):
    """True when *python_exe* can import PyQt5.QtCore."""
    runner = runner or default_runner
    try:
        result = runner([python_exe, "-c", "import PyQt5.QtCore"], timeout=30)
        return getattr(result, "returncode", 1) == 0
    except Exception:
        return False


def _tail(output, limit=800):
    text = (output or "").strip()
    return text[-limit:] if len(text) > limit else text


def ensure_venv(base_python, venv_dir=None, runner=None, log_path=None):
    """Create .venv_wt if missing. Returns (ok, python_exe)."""
    runner = runner or default_runner
    venv = venv_dir or VENV_DIR
    target = venv_python(venv)
    if os.path.isfile(target):
        log("venv already present: %s" % target, log_path)
        return True, target
    if not base_python or not os.path.isfile(base_python):
        log("cannot create venv: base python not found (%r)" % base_python,
            log_path)
        return False, target
    log("creating venv %s using %s" % (venv, base_python), log_path)
    try:
        result = runner([base_python, "-m", "venv", venv], timeout=300)
    except Exception as exc:
        log("venv creation raised: %r" % exc, log_path)
        return False, target
    if getattr(result, "returncode", 1) != 0:
        log("venv creation failed (rc=%s): %s"
            % (getattr(result, "returncode", "?"),
               _tail(getattr(result, "stdout", ""))), log_path)
        return False, target
    if not os.path.isfile(target):
        log("venv created but python.exe missing: %s" % target, log_path)
        return False, target
    log("venv created OK: %s" % target, log_path)
    return True, target


def install_pyqt5(python_exe, runner=None, log_path=None):
    """pip install PyQt5 into the venv. Returns True on success."""
    runner = runner or default_runner
    log("installing %s into %s" % (REQUIREMENT, python_exe), log_path)
    try:
        result = runner([python_exe, "-m", "pip", "install", REQUIREMENT,
                         "--no-cache-dir"], timeout=600)
    except Exception as exc:
        log("pip install raised: %r" % exc, log_path)
        return False
    if getattr(result, "returncode", 1) != 0:
        log("pip install failed (rc=%s): %s"
            % (getattr(result, "returncode", "?"),
               _tail(getattr(result, "stdout", ""))), log_path)
        return False
    log("pip install command OK", log_path)
    return True


def ensure_deps(base_python=None, venv_dir=None, log_path=None, runner=None):
    """Ensure venv + PyQt5 are usable.

    Every argument is injectable so offline tests can use a temp venv dir
    and a stub runner without touching the real .venv_wt.

    Returns a dict: ok / python / actions / error.
    """
    base_python = base_python if base_python is not None else _base_python()
    venv = venv_dir or VENV_DIR
    target = venv_python(venv)
    actions = []

    log("--- dependency check start (base=%s, venv=%s)" % (base_python, venv),
        log_path)

    ok, target = ensure_venv(base_python, venv, runner, log_path)
    if not ok:
        return {"ok": False, "python": target, "actions": actions,
                "error": "venv unavailable"}
    actions.append("venv")

    if has_pyqt5(target, runner):
        log("%s already importable in %s" % (REQUIREMENT, target), log_path)
        actions.append("pyqt5-present")
        return {"ok": True, "python": target, "actions": actions,
                "error": ""}

    log("%s not importable in %s" % (REQUIREMENT, target), log_path)
    if not install_pyqt5(target, runner, log_path):
        return {"ok": False, "python": target, "actions": actions,
                "error": "pip install failed"}
    actions.append("pyqt5-installed")

    # Verify the install actually took effect, don't trust pip's exit code.
    if not has_pyqt5(target, runner):
        log("%s still not importable after install" % REQUIREMENT, log_path)
        return {"ok": False, "python": target, "actions": actions,
                "error": "import check failed after install"}

    log("%s verified OK" % REQUIREMENT, log_path)
    return {"ok": True, "python": target, "actions": actions, "error": ""}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    log("launcher: pid=%s argv=%s" % (os.getpid(), argv))

    if dry_run:
        target = venv_python()
        present = os.path.isfile(target) and has_pyqt5(target)
        log("dry-run: venv=%s, PyQt5=%s" % (target, present))
        return 0 if present else 1

    result = ensure_deps()
    if result["ok"]:
        log("dependencies ready: %s (actions=%s)"
            % (result["python"], ",".join(result["actions"])))
        return 0
    log("DEPENDENCY CHECK FAILED: %s -- see %s" % (result["error"], LOG_PATH))
    return 1


if __name__ == "__main__":
    sys.exit(main())
