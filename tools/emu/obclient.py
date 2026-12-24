"""tools/emu/obclient.py - the Overbridge link's client side of a run, shared by the suites that read the Rytm's MIDI
from `dtboot --ob-link`.

The emulator does not wait for the link's client: it listens, runs, and drops every USB MIDI message of the Rytm until
a client has connected and said HELLO_MIDI (oblink.rs, `send_midi`). A Python client that starts late (a loaded
machine: the load average was 17..27 when it showed) misses the run's first messages: fxin gainstale's port-up `27 00`,
sv leave's `29 0 0` after the press at 300 ms. The test then fails on a build that is fine, at one base and not at the
next, whatever the image (an older build too).

What this module does about it:
  connect()   polls every 5 ms (the suites polled every 50 / 200 ms), so the client is as early as it can be.
  lost()      the Rytm's USB MIDI bytes the link never took: dtboot prints "usb midi out (N bytes)" (all of the Rytm's
              output, deterministic) and "midi to host M B" (what the link queued for a client that had said hello).
              With a client that stays to the end of the run, N - M is what the client missed before its hello.
  read_events()  a host's jsonl log as events: the complete lines only. A host that is killed (or still writing) leaves a
              half line, and json.loads on it raised JSONDecodeError in the middle of a test.
  wait_host() waits for a host process to end by itself (it ends at dtboot's EOF; 120 s, not 30: a loaded machine took
              longer than 30 s to get it to exit) and says whether it did, with exit code 0 (a killed host, or one that
              crashed: "no link", a traceback, left a cut log); only then the log is whole.
  run()       runs dtboot with a client; a run that lost MIDI is run again (the Rytm's own output is deterministic up to
              the host's first message, so the second run is the same run with a client that was there in time; what the host
              answers enters at times that follow the wall clock, so it is not bit-identical), up to ATTEMPTS runs; the loss that is left is
              printed as "HARNESS: ob-link client late ..." and returned, for the suite to fail on in its own words.
OBLINK_ATTEMPTS=1 turns the rerun off (the old harness). Test hook: OBLINK_CLIENT_DELAY=SECONDS delays the first
attempt's client (connect()), the late client made deterministic; tools/test_obclient.py and the suites' regression runs
use it. OBLINK_ATTEMPT (set by run() for a client in another process) is the attempt's number; OBLINK_OWNER (set at import,
inherited by a client process) is the suite process's pid, part of the done-file's name.
"""
import os
import re
import subprocess
import tempfile
import time

ATTEMPTS = int(os.environ.get("OBLINK_ATTEMPTS", "3"))
POLL = 0.005


# The process that runs the suite: the done-file's name holds it (a client in a child process inherits it), so another
# suite process that draws the same ephemeral port never sees or removes this one's file.
OWNER = os.environ.setdefault("OBLINK_OWNER", str(os.getpid()))


def done_path(port):
    """The file run() leaves when dtboot has ended: a client that has not connected by then never will (it must not
    connect to the next attempt's emulator, on the same port, as a second host)."""
    return os.path.join(tempfile.gettempdir(), f"oblink-{os.environ.get('OBLINK_OWNER', OWNER)}-{port}.done")


def attempt_no(attempt=None):
    return int(os.environ.get("OBLINK_ATTEMPT", "0")) if attempt is None else attempt


def connect(host, port, timeout=60, attempt=None, create=None):
    """A connected socket to dtboot's listener (it is listening before its first instruction), polling every 5 ms.
    None after `timeout` s, or when run() says dtboot has ended. The first attempt waits OBLINK_CLIENT_DELAY s first (the test hook)."""
    import socket
    create = create or socket.create_connection
    t0 = time.time()
    if attempt_no(attempt) == 0:
        time.sleep(float(os.environ.get("OBLINK_CLIENT_DELAY", "0")))
    while True:
        if os.path.exists(done_path(port)):
            return None
        try:
            return create((host, int(port)))
        except OSError:
            if time.time() - t0 > timeout:
                return None
            time.sleep(POLL)


def lost(out):
    """The USB MIDI bytes of the Rytm that the link did not take, from dtboot's output: 'usb midi out (N bytes)'
    minus 'midi to host M B'. 0 without either line (no MIDI at all, or no link)."""
    n = re.findall(r"^usb midi out \((\d+) bytes\)", out, re.M)
    m = re.findall(r"midi to host (\d+) B", out)
    if not n or not m:
        return 0
    return max(0, int(n[-1]) - int(m[-1]))


def short(out):
    """The frames the link's host did not answer in time ('frames short N' in dtboot's link report; the last one). The Rytm
    does not wait for its host: it plays zeros for them and goes on, and the host's emulated clock (the frames it was
    asked for) stays behind the Rytm's by that much, so a host message sent 'at t' lands later than t. 0 without a report.
    Only the host-input counter ("flags 0x7, frames short N"), not "usb OUT frames short N": that one counts every frame
    the Rytm played after the host had left (a stop_at run: ~187000 for a 4.5 s run) and says nothing about a late host."""
    m = re.findall(r"flags 0x[0-9a-f]+, frames short (\d+)", out)
    return int(m[-1]) if m else 0


def read_events(path):
    """The events of a host's jsonl log (json.loads per line): the complete lines only; a last line without its newline
    (a host killed mid-write, or still writing) is left out."""
    import json
    with open(path) as f:
        text = f.read()
    return [json.loads(x) for x in text.split("\n")[:-1] if x.strip()]


def wait_host(hp, timeout=120):
    """Wait for the host process to exit by itself; after `timeout` s kill it. True: it ended by itself and clean (exit
    code 0); False: it was killed, or it crashed (its log is cut at the crash)."""
    if hp is None:
        return True
    try:
        hp.wait(timeout=timeout)
        return hp.returncode == 0
    except subprocess.TimeoutExpired:
        hp.kill()
        hp.wait()
        return False


def run(name, cmd, cwd, env, start, finish, stays=True, attempts=None, timed=False):
    """dtboot CMD with a link client. start(attempt) starts the client (before dtboot: it polls until the port is
    listening) and returns a handle; finish(handle) waits for it. Returns (completed process, handle, attempts used,
    MIDI bytes the client missed). A run that missed MIDI is run again, up to `attempts` runs (ATTEMPTS). stays=False:
    the client leaves before the end on purpose (what it misses then is no late start): never rerun. timed=True: the
    client sends at emulated times that matter (a message the Rytm must have taken before a later key or knob), so a run
    whose host fell behind (short() > 0) is run again too; the caller checks short() of what is left."""
    attempts = attempts or ATTEMPTS
    port = cmd[cmd.index("--ob-link") + 1].rsplit(":", 1)[1]
    for a in range(attempts):
        env = dict(env, OBLINK_ATTEMPT=str(a))
        if os.path.exists(done_path(port)):
            os.remove(done_path(port))
        h = start(a)
        try:
            r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
            open(done_path(port), "w").close()
            finish(h)
        finally:   # (an exception in dtboot's run or the finish leaves no file behind)
            if os.path.exists(done_path(port)):
                os.remove(done_path(port))
        miss = lost(r.stdout + r.stderr) if stays else 0
        behind = short(r.stdout + r.stderr) if timed else 0
        if not miss and not behind:
            return r, h, a + 1, 0
        why = f"the link took {miss} B less than the Rytm sent" if miss else f"the host was {behind} frames behind the Rytm"
        print(f"HARNESS: ob-link client late: {name}: {why} (attempt "
              f"{a + 1} of {attempts})" + ("; run again" if a + 1 < attempts else ": the run stands"), flush=True)
    return r, h, attempts, miss


def host_check(stop_at, miss, ended):
    """(check name suffix, ok, detail) of a suite's "the host was there" check, shared by the suites with their own host
    process. A host that leaves on purpose (stop_at) claims nothing about the Rytm's MIDI after it: only that it ended
    by itself. ended: wait_host's answers of the run's attempts (the run that stands is the last)."""
    last = ended[-1] if ended else True
    if stop_at is not None:
        return "the host stopped where the test said and ended by itself", last, \
            "" if last else "the host crashed or was killed: its log may be cut"
    return "the host was there for all of the Rytm's MIDI and ended by itself", not miss and last, \
        f"{miss} B lost before its hello" if miss else "" if last else "the host crashed or was killed: its log may be cut"
