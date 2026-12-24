"""The external SSD for test output and archived builds, used only while its volume is mounted.

Its folder comes from the environment variable SIDECAR_SSD, else from the first line of the local file
~/.config/sidecar/ssd (outside every repo). No tracked file names it. The folder must lie on a volume under /Volumes:
the volume root (/Volumes/NAME) has to be a mount point of its own (not the home volume's device), and the folder has
to exist on it. A missing volume leaves a plain /Volumes/NAME path or nothing at all: either way the SSD is "not
mounted", and the caller writes to the internal disk instead. Nothing here creates a directory, but the writers'
reservations folder inside a mounted SSD folder.

    ssd_dir(env)  -> (folder, "mounted") or (None, why)
    show(path, ssd)  -> the path with the folder written as $SIDECAR_SSD (for output and logs)
    tree_label(root)  -> the name of a mods tree for $SIDECAR_SSD/out/<tree>/<tag>/
    room(ssd, size)  -> None when SIZE more bytes leave FLOOR free on the SSD's volume, else why not
    lock(ssd, wait)  -> the SSD's write lock (an open file: close it to let go), or None when another writer kept it
    reserve(ssd, size) / release(ssd)  -> a long writer's bytes still to come, counted by every other writer's room()

The volume holds other data too: every write to the SSD (diskclean's archive, suite output, make_job's packs) first
checks that it leaves FLOOR free on the volume, and goes to the internal disk instead when it would not. So that two
writers never pass the floor together, each takes the write lock ($SIDECAR_SSD/.write.lock, flock; make_job.sh takes it
with lockf(1)) for its check and its write. A writer that writes for hours (a suite run) holds it only for the check and
leaves a reservation ($SIDECAR_SSD/.write.reserve/<pid>) until it exits; room() takes the reservations of other
running processes off the free space (a stopped writer's file no longer counts). The file's lines: the estimate in bytes;
the writer's start time (ps lstart: a pid a later process was given is not the writer, so a killed writer's file does not
count against whoever got its pid); the output folder and its size when reserved (optional: what the folder has grown by
since is already in the free space, so the reservation shrinks by it).
"""
import fcntl
import os
import re
import subprocess
import time

VOLUMES = "/Volumes"
CONFIG = (".config", "sidecar", "ssd")
FLOOR = 20 * 10**9          # bytes kept free on the SSD's volume
LOCK = ".write.lock"        # the writers' lock in the SSD folder
RESERVE = ".write.reserve"  # the running writers' reservations in the SSD folder


def volume_mounted(root, home):
    """is ROOT a mount point of a device other than HOME's?"""
    try:
        return os.path.ismount(root) and os.stat(root).st_dev != os.stat(home).st_dev
    except OSError:
        return False


def configured(env=None, home=None):
    """the folder the configuration names ('' when none): SIDECAR_SSD, else the local config file"""
    env = os.environ if env is None else env
    p = (env.get("SIDECAR_SSD") or "").strip()
    if p:
        return p
    home = home or env.get("HOME") or ""
    if not home:
        return ""
    try:
        with open(os.path.join(home, *CONFIG)) as f:
            return f.readline().strip()
    except OSError:
        return ""


def ssd_dir(env=None, home=None, mounted=None, volumes=VOLUMES):
    """(the SSD folder, 'mounted') when it can be used now, else (None, the reason). MOUNTED(volume_root) overrides the
    mount check (tests); VOLUMES the folder volumes are mounted under"""
    env = os.environ if env is None else env
    home = home or env.get("HOME") or os.path.expanduser("~")
    p = configured(env, home)
    if not p:
        return None, "no SSD configured (SIDECAR_SSD)"
    if not os.path.isabs(p):
        return None, "SIDECAR_SSD is not an absolute path"
    p = os.path.normpath(p)
    vols = os.path.normpath(volumes)
    if not p.startswith(vols + os.sep):
        return None, f"SIDECAR_SSD is not on a volume under {volumes}"
    root = os.path.join(vols, p[len(vols) + 1:].split(os.sep)[0])
    if not (mounted(root) if mounted else volume_mounted(root, home)):
        return None, "the SSD volume is not mounted"
    if os.path.islink(p) or not os.path.isdir(p):
        return None, "the SSD folder is missing on the mounted volume"
    r = os.path.realpath(p)
    if not (r + os.sep).startswith(os.path.realpath(root) + os.sep):
        return None, "the SSD folder resolves off its volume"
    return p, "mounted"


def show(path, ssd):
    """PATH with the SSD folder written as $SIDECAR_SSD (the real folder name stays out of output and logs)"""
    if ssd and (path == ssd or path.startswith(ssd + os.sep)):
        return "$SIDECAR_SSD" + path[len(ssd):]
    return path


def tree_label(root):
    """a mods tree's name for the SSD output: NAME, or NAME-osOS for the port tree NAME/build/os/OS"""
    m = re.search(r"([^/]+)/build/os/([^/]+)/?$", root)
    return f"{m.group(1)}-os{m.group(2)}" if m else os.path.basename(os.path.normpath(root))


def free_bytes(path):
    """the free space of the volume PATH is on (statvfs: what an unprivileged writer may use)"""
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True             # (another user's process)
    return True


def start_id(pid):
    """when process PID started, as ps prints it ('' when it cannot be read): a pid given again to another process has
    another one"""
    try:
        return subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def dir_bytes(d):
    """bytes on disk under D; 0 when missing"""
    t = 0
    for p, _, files in os.walk(d):
        for n in files:
            try:
                t += os.lstat(os.path.join(p, n)).st_blocks * 512
            except OSError:
                pass
    return t


def reserved(ssd):
    """bytes the other running writers have still to write to the SSD: each one's estimate less what its output folder
    has grown by since it reserved (a file of a process that is gone, or of a pid now another process's, does not
    count)"""
    d = os.path.join(ssd, RESERVE)
    total = 0
    try:
        names = os.listdir(d)
    except OSError:
        return 0
    for n in names:
        if not n.isdigit() or int(n) == os.getpid() or not alive(int(n)):
            continue
        try:
            with open(os.path.join(d, n)) as f:
                lines = f.read().split("\n")
            size = int(lines[0].split()[0])
            if len(lines) > 1 and lines[1] and lines[1] != start_id(int(n)):
                continue            # (the pid is another process's now: the writer was killed)
            if len(lines) > 3 and lines[2] and lines[3].isdigit():
                size = max(0, size - max(0, dir_bytes(lines[2]) - int(lines[3])))
            total += size
        except (OSError, ValueError, IndexError):
            pass
    return total


def reserve(ssd, size, pid=None, out=None):
    """note that process PID (default: this one) will write up to SIZE more bytes to the SSD while it runs, into the
    folder OUT if it says (the reservation then shrinks by what OUT grows by)"""
    d = os.path.join(ssd, RESERVE)
    os.makedirs(d, exist_ok=True)
    pid = pid or os.getpid()
    with open(os.path.join(d, str(pid)), "w") as f:
        f.write(f"{int(size)}\n{start_id(pid)}\n" + (f"{out}\n{dir_bytes(out)}\n" if out else ""))


def release(ssd, pid=None):
    try:
        os.unlink(os.path.join(ssd, RESERVE, str(pid or os.getpid())))
    except OSError:
        pass


def lock(ssd, wait):
    """the SSD's write lock: an open file holding it (closing it lets go), or None when another writer kept it WAIT
    seconds"""
    f = open(os.path.join(ssd, LOCK), "a")
    end = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            if time.monotonic() >= end:
                f.close()
                return None
            time.sleep(min(1.0, max(0.0, end - time.monotonic())))


def room(ssd, size, floor=None):
    """None when writing SIZE more bytes to the SSD leaves FLOOR free on its volume (the other running writers'
    reservations taken off), else why not"""
    floor = FLOOR if floor is None else floor
    free = free_bytes(ssd)
    held = reserved(ssd)
    if free - held - size < floor:
        return (f"the SSD volume has {free / 1e9:.1f} GB free" + (f" ({held / 1e9:.1f} GB of it reserved by running "
                f"writers)" if held else "") + f"; {size / 1e9:.2f} GB more would leave less than {floor / 1e9:.0f} GB")
    return None
