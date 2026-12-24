#!/usr/bin/env python3
"""tools/emu/obclient.py without the emulator: a fake dtboot that behaves as oblink.rs does (it listens, runs, and drops the
Rytm's MIDI until a client has said hello) shows the late-client race and what run() does about it.

    python3 tools/test_obclient.py
"""
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "emu"))
import obclient   # noqa: E402

SENT = 100   # bytes of USB MIDI the fake Rytm sends, from its first instruction on

FAKE = textwrap.dedent('''
    import socket, sys
    port, window = int(sys.argv[1]), float(sys.argv[2])
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(4)
    srv.settimeout(window)
    took = 0
    try:                                  # the Rytm's MIDI goes out now: a client with no hello by then misses it
        c, _ = srv.accept()
        c.settimeout(window)
        if c.recv(3) == b"H\\x01\\x01":
            took = SENT
        c.close()
    except OSError:
        pass
    print(f"overbridge link: host none, flags 0x1, frames short 0, midi to host {took} B, from host 0 B")
    print("usb midi out (SENT bytes): f0 7d 52 54")
''').replace("SENT", str(SENT))


def hello_client(port, attempt):
    """what the suites' clients do: connect, say HELLO_MIDI"""
    def go():
        s = obclient.connect("127.0.0.1", port, timeout=5, attempt=attempt)
        if s:
            s.sendall(b"H" + bytes([1, 1]))
            s.close()
    t = threading.Thread(target=go, daemon=True)
    t.start()
    return t


class LostTest(unittest.TestCase):
    def test_bytes_the_link_did_not_take(self):
        out = "overbridge link: host none, flags 0x1, midi to host 70 B, from host 0 B\nusb midi out (100 bytes): f0\n"
        self.assertEqual(obclient.lost(out), 30)

    def test_all_taken_or_no_link_or_no_midi(self):
        self.assertEqual(obclient.lost("midi to host 100 B\nusb midi out (100 bytes): f0\n"), 0)
        self.assertEqual(obclient.lost("usb midi out (100 bytes): f0\n"), 0)       # no link report
        self.assertEqual(obclient.lost("overbridge link: host none, midi to host 0 B\n"), 0)   # no MIDI out


class ShortTest(unittest.TestCase):
    def test_frames_the_host_did_not_answer_in_time(self):
        # the Rytm does not wait for the host: a host that answers late leaves its emulated clock behind the Rytm's
        # (the host's clock is the frames it was asked for), so a message it sends at a time lands later than that
        self.assertEqual(obclient.short("overbridge link: host connected, flags 0x7, frames short 480, usb OUT\n"), 480)
        self.assertEqual(obclient.short("overbridge link: host connected, flags 0x7, frames short 0, usb OUT\n"), 0)
        self.assertEqual(obclient.short("no link line\n"), 0)

    def test_the_usb_out_counter_is_not_the_hosts_lag(self):
        # a host that left on purpose (stop_at): dtboot's "usb OUT frames short" counts all frames played after it (tblbidle:
        # ~187000) while the host-input counter is 0: that is no late host
        out = "overbridge link: host none, flags 0x0, frames short 0, usb OUT frames short 186997, midi to host 252 B\n"
        self.assertEqual(obclient.short(out), 0)
        out = "overbridge link: host connected, flags 0x7, frames short 286, usb OUT frames short 5, midi to host 1 B\n"
        self.assertEqual(obclient.short(out), 286)

    def test_a_timed_run_goes_again_when_the_host_fell_behind(self):
        with tempfile.TemporaryDirectory() as d:
            mark = os.path.join(d, "mark")
            fake = os.path.join(d, "fake.py")
            Path(fake).write_text(textwrap.dedent(f'''
                import os
                first = not os.path.exists({mark!r})
                open({mark!r}, "w").close()
                print("overbridge link: host connected, flags 0x7, frames short", 300 if first else 0, ", midi to host 0 B")
            '''))
            cmd = [sys.executable, fake, "--ob-link", "127.0.0.1:1"]
            for timed, used in ((False, 1), (True, 2)):
                if os.path.exists(mark):
                    os.remove(mark)
                r, _, n, miss = obclient.run("t", cmd, d, dict(os.environ), lambda a: None, lambda h: None, timed=timed)
                self.assertEqual((n, miss), (used, 0), timed)


class HalfReadTest(unittest.TestCase):
    def test_a_half_written_last_line_is_left_out(self):
        # the old read, [json.loads(x) for x in open(log)], raised JSONDecodeError on it
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "h.jsonl")
            Path(f).write_text('{"ev": "a", "t": 1}\n{"ev": "b", "t"')
            with self.assertRaises(ValueError):
                import json
                [json.loads(x) for x in open(f)]
            self.assertEqual(obclient.read_events(f), [{"ev": "a", "t": 1}])
            Path(f).write_text('{"ev": "a"}\n{"ev": "b"}\n')
            self.assertEqual(len(obclient.read_events(f)), 2)

    def test_a_host_that_does_not_end_is_killed_and_said_so(self):
        hp = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.assertFalse(obclient.wait_host(hp, timeout=0.3))
        self.assertIsNotNone(hp.returncode)
        hp = subprocess.Popen([sys.executable, "-c", "pass"])
        self.assertTrue(obclient.wait_host(hp, timeout=20))
        self.assertTrue(obclient.wait_host(None))

    def test_a_host_that_crashed_did_not_end_by_itself(self):
        # "no link" / a traceback: exit code 1 within the time, the log cut at the crash
        hp = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit('no link')"], stderr=subprocess.DEVNULL)
        self.assertFalse(obclient.wait_host(hp, timeout=20))


class SuitesUseItTest(unittest.TestCase):
    """the suites that read the Rytm's MIDI through a host: none may drop wait_host's answer, none may keep its own
    connect (the late-client race) or its own un-rerun dtboot call. Read from the syntax tree, not the text: a name in a
    comment or a string does not count"""
    SUITES = ("sv_emu", "bk_emu", "lpg_emu", "fxin_emu")
    HOSTS = ("sv_emu", "bk_emu", "lpg_emu")   # the suites with a host process of their own: def host(...) in each

    @staticmethod
    def tree(n):
        import ast
        return ast.parse((ROOT / "tools" / "emu" / f"{n}.py").read_text())

    @staticmethod
    def calls(node, mod, attr):
        import ast
        return [c for c in ast.walk(node) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and
                c.func.attr == attr and isinstance(c.func.value, ast.Name) and c.func.value.id == mod]

    def test_wait_host_result_is_never_dropped(self):
        # every call is used: appended, assigned, returned or tested, never a bare expression or a discarded argument
        import ast
        for n in self.SUITES:
            tree = self.tree(n)
            parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
            for call in self.calls(tree, "obclient", "wait_host"):
                p = parents[call]
                used = isinstance(p, (ast.Assign, ast.Return, ast.If, ast.BoolOp, ast.UnaryOp)) or \
                    (isinstance(p, ast.Call) and isinstance(p.func, ast.Attribute) and p.func.attr == "append")
                self.assertTrue(used, f"{n}.py:{call.lineno}: obclient.wait_host(...) result dropped")

    def test_hosts_connect_through_obclient_and_runs_go_again_when_late(self):
        import ast
        for n in self.HOSTS:
            tree = self.tree(n)
            host = next((f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == "host"), None)
            self.assertIsNotNone(host, f"{n}: no host()")
            self.assertTrue(self.calls(host, "obclient", "connect"), f"{n}: host() does not connect through obclient")
            for c in ast.walk(tree):   # (no own connect, whatever the module is called)
                self.assertNotEqual(getattr(c, "attr", ""), "create_connection", f"{n}.py:{getattr(c, 'lineno', 0)}")
            self.assertTrue(self.calls(tree, "obclient", "run"), f"{n}: its dtboot run does not go through obclient.run")
            self.assertTrue(self.calls(tree, "obclient", "read_events"), f"{n}: reads its host's log with json.loads itself")
            self.assertTrue(self.calls(tree, "obclient", "host_check"), f"{n}: its host check is not obclient's")

    def test_fxin_link_connects_through_obclient_and_is_checked_to_have_ended(self):
        import ast
        tree = self.tree("fxin_emu")
        link = next(c for c in ast.walk(tree) if isinstance(c, ast.ClassDef) and c.name == "Link")
        self.assertTrue(self.calls(link, "obclient", "connect"))
        self.assertTrue(self.calls(tree, "obclient", "run"))
        self.assertIn("is_alive", ast.unparse(tree), "fxin: link.join(30)'s result is not looked at")


class HostCheckTest(unittest.TestCase):
    def test_a_host_that_stays_must_have_missed_nothing(self):
        what, ok, why = obclient.host_check(None, 0, [True])
        self.assertTrue(ok)
        self.assertIn("for all of the Rytm's MIDI", what)
        self.assertEqual(obclient.host_check(None, 7, [True])[1:], (False, "7 B lost before its hello"))
        self.assertFalse(obclient.host_check(None, 0, [False])[1])

    def test_the_last_attempt_judges_not_a_discarded_one(self):
        self.assertTrue(obclient.host_check(None, 0, [False, True])[1])
        self.assertFalse(obclient.host_check(None, 0, [True, False])[1])

    def test_a_host_that_stops_on_purpose_claims_nothing_about_the_rytms_midi(self):
        what, ok, _ = obclient.host_check(1.5, 0, [True])
        self.assertTrue(ok)
        self.assertNotIn("for all of the Rytm's MIDI", what)
        self.assertFalse(obclient.host_check(1.5, 0, [False])[1])   # (but it must have ended by itself)


class DoneFileTest(unittest.TestCase):
    def test_the_name_holds_the_suite_process_and_the_port(self):
        self.assertIn(os.environ["OBLINK_OWNER"], obclient.done_path(1234))
        self.assertIn("1234", obclient.done_path(1234))
        with mock.patch.dict(os.environ, {"OBLINK_OWNER": "999"}):   # (another suite process on the same port)
            self.assertNotEqual(obclient.done_path(1234), obclient.done_path(1234).replace("999", "1"))
            self.assertIn("-999-", obclient.done_path(1234))

    def test_an_exception_leaves_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            cmd = [sys.executable, "-c", "pass", "--ob-link", "127.0.0.1:4321"]
            path = obclient.done_path(4321)

            def boom(h):
                raise RuntimeError("finish")
            with self.assertRaises(RuntimeError):
                obclient.run("t", cmd, d, dict(os.environ), lambda a: None, boom)
            self.assertFalse(os.path.exists(path))


class RunTest(unittest.TestCase):
    def go(self, delay, attempts=None, stays=True, window=2.0):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        with tempfile.TemporaryDirectory() as d:
            fake = os.path.join(d, "fake.py")
            Path(fake).write_text(FAKE)
            cmd = [sys.executable, fake, str(port), str(window), "--ob-link", f"127.0.0.1:{port}"]
            with mock.patch.dict(os.environ, {"OBLINK_CLIENT_DELAY": str(delay)}):
                r, _, used, miss = obclient.run("t", cmd, d, dict(os.environ), lambda a: hello_client(port, a),
                                                lambda t: t.join(10), stays=stays, attempts=attempts)
        return used, miss

    def test_a_client_in_time_loses_nothing(self):
        self.assertEqual(self.go(0), (1, 0))

    def test_a_late_client_loses_the_first_messages_in_the_old_harness(self):
        # one attempt (OBLINK_ATTEMPTS=1) is what the suites did: the late client's run stands, SENT bytes short
        self.assertEqual(self.go(3.0, attempts=1), (1, SENT))

    def test_a_late_client_is_run_again_and_loses_nothing(self):
        self.assertEqual(self.go(3.0), (2, 0))

    def test_a_client_that_leaves_on_purpose_is_never_rerun(self):
        self.assertEqual(self.go(3.0, stays=False), (1, 0))

    def test_no_listener_gives_up_after_the_timeout(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        self.assertIsNone(obclient.connect("127.0.0.1", port, timeout=0.2, attempt=1))

    def test_connect_polls_fast(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        srv = socket.socket()
        threading.Timer(0.1, lambda: (srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1),
                                      srv.bind(("127.0.0.1", port)), srv.listen(1))).start()
        c = obclient.connect("127.0.0.1", port, timeout=5, attempt=1)
        self.assertIsNotNone(c)
        c.close()
        srv.close()


if __name__ == "__main__":
    unittest.main()
