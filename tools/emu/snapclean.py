"""Named-test runs delete their end snapshots unless a test failed.

A suite script run by hand (`tools/emu/rled_emu.py TAG stockupkeys`) leaves the snapshot of every run it made in
build/emu/TAG: 9 MB or more each, 1.2..1.7 GB for one tag's named tests, and nothing reads them again (a test that needs a
snapshot of its own run makes it itself). `import snapclean` at the top of a suite script does the cleaning:

  * it notes every file the process asks dtboot to `--save` (subprocess.Popen is watched for the option), so only this
    process's own end snapshots are touched: two runs of one tag at once never delete each other's, and the bases in the
    emulator's sections/ (which a script may make with `--save` too) lie outside the output directory and stay;
  * at exit it deletes those `*.snap` files under the output directory (RYTM_OUT_ROOT, else build/emu) when the run
    passed: exit code 0 and no line of its output a failing check ("FAIL", "FAILED");
  * a run that failed keeps everything, so the snapshots show what went wrong;
  * KEEP_SNAPS=1 keeps them too (suites.py --keep-snaps sets it); SNAPCLEAN_NOTE=1 prints a line about what it did (off by
    default: suites.py reads the last line of a log).

It only installs in a process started as a suite script (sys.argv[0] ends in _emu.py), never when a test tool imports one.
"""
import atexit
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAVED = set()                  # the paths this process had dtboot --save
STATE = {"installed": False, "rc": 0, "failed_line": False}


def out_root():
    return os.path.abspath(os.environ.get("RYTM_OUT_ROOT") or os.path.join(ROOT, "build", "emu"))


def note_save(args, cwd=None):
    """remember the file after a `--save` in a command line (a list of strings); a relative path is the child's, so it is
    resolved against the cwd the child was given (Popen's cwd=), else this process's"""
    if isinstance(args, (list, tuple)):
        for i, x in enumerate(args[:-1]):
            if x == "--save" and isinstance(args[i + 1], (str, os.PathLike)):
                SAVED.add(os.path.abspath(os.path.join(os.fspath(cwd or ""), os.fspath(args[i + 1]))))


class Tee:
    """sys.stdout that also notes a failing check's line (the suites print `FAIL: ...`, `FAILED: ...`, `3 FAIL: ...`)"""

    def __init__(self, out):
        self.out, self.buf = out, ""

    def write(self, s):
        self.buf += s
        *lines, self.buf = self.buf.split("\n")
        if any(failing(x) for x in lines):
            STATE["failed_line"] = True
        return self.out.write(s)

    def __getattr__(self, name):
        return getattr(self.out, name)


def failing(line):
    s = line.lstrip()
    return s.startswith(("FAIL", "FAILED")) or " FAIL: " in s[:20] or "FAILED:" in s[:30]


def failed():
    """did the run fail: a non-zero exit code, or a failing line in its output"""
    rest = getattr(sys.stdout, "buf", "")
    return STATE["rc"] != 0 or STATE["failed_line"] or failing(rest)


def clean():
    if os.environ.get("KEEP_SNAPS") == "1" or not SAVED:
        return
    root = out_root()
    mine = sorted(p for p in SAVED if p.endswith(".snap") and os.path.commonpath([p, root]) == root and os.path.isfile(p))
    if failed():
        if os.environ.get("SNAPCLEAN_NOTE"):
            print(f"snapclean: kept {len(mine)} end snapshots (the run failed)", file=sys.stderr)
        return
    size = 0
    for p in mine:
        size += os.path.getsize(p)
        os.remove(p)
    if os.environ.get("SNAPCLEAN_NOTE"):
        print(f"snapclean: deleted {len(mine)} end snapshots, {size / 1e6:.0f} MB", file=sys.stderr)


def install():
    """watch dtboot's --save, the exit code and the output; delete at exit (once)"""
    if STATE["installed"]:
        return
    STATE["installed"] = True
    popen_init = subprocess.Popen.__init__

    def init(self, args, *a, **k):
        note_save(args, k.get("cwd"))
        popen_init(self, args, *a, **k)
    subprocess.Popen.__init__ = init
    sys_exit = sys.exit

    def exit_(code=None):
        STATE["rc"] = 0 if code is None else code if isinstance(code, int) else 1
        sys_exit(code)
    sys.exit = exit_
    hook = sys.excepthook

    def excepthook(*a):
        STATE["rc"] = 1
        hook(*a)
    sys.excepthook = excepthook
    sys.stdout = Tee(sys.stdout)
    atexit.register(clean)


if os.path.basename(sys.argv[0]).endswith("_emu.py"):
    install()
