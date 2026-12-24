#!/usr/bin/env python3
"""tools/combine_release.py on dummy release folders (no build, no stock firmware)."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combine_release  # noqa: E402

SHA = "a" * 40
OTHER = "b" * 40


def bundle_json(version="0.4.0", sources=("0021-ext.s", "0026-remote-ui.s"), description="The Sidecar's mods."):
    """A made-up bundle .elemod (JSON, as the real one is): what combine_release reads of it."""
    return json.dumps({"id": "rytm-sidecar", "version": version, "description": description,
                       "build": {"sources": {s: "00" for s in sources}}, "sites": [{"addr": "0x40000500", "len": 6}]})


def make_folder(d, os_name, suffix, core, extra=None, toolchain=None, version="0.4.0", bundle=None, bundle_name=None):
    os.makedirs(d)
    files = {
        f"core-0.1{suffix}.elemod": f"core {os_name}",
        bundle_name or f"rytm-sidecar-{version}{suffix}.elemod": bundle or bundle_json(version),
        f"elekloader-{core}-core-ar2-src.tar.gz": f"core source {core}",
        "elekloader-247d316-src.tar.gz": "builder source",
        "LICENSE": "GPL",
        "NOTICE": "notice",
        "TOOLCHAIN.txt": toolchain or f"release {version} for OS {os_name}, built from sidecar-mods {SHA}\nas 2.47\n",
    }
    files.update(extra or {})
    for n, text in files.items():
        with open(os.path.join(d, n), "w") as fh:
            fh.write(text)
    write_sums(d)


def write_sums(d):
    names = sorted(n for n in os.listdir(d) if n != "SHA256SUMS")
    with open(os.path.join(d, "SHA256SUMS"), "w") as fh:
        for n in names:
            fh.write(f"{hashlib.sha256(open(os.path.join(d, n), 'rb').read()).hexdigest()}  {n}\n")


class Combine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = os.path.join(self.tmp.name, "0.4.0")
        self.b = os.path.join(self.tmp.name, "0.4.0-os1.74")
        self.out = os.path.join(self.tmp.name, "0.4.0-assets")
        self.expect = SHA

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self):
        return combine_release.main([self.a, self.b, self.out, "--os-b", "1.74", "--expect-commit", self.expect])

    def test_twelve_files(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assertEqual(self.run_it(), 0)
        names = sorted(os.listdir(self.out))
        self.assertEqual(names, sorted([
            "core-0.1.elemod", "rytm-sidecar-0.4.0.elemod", "core-0.1-os1.74.elemod", "rytm-sidecar-0.4.0-os1.74.elemod",
            "elekloader-8972d70-core-ar2-src.tar.gz", "elekloader-13fa795-core-ar2-src.tar.gz",
            "elekloader-247d316-src.tar.gz", "LICENSE", "NOTICE", "TOOLCHAIN.txt", "TOOLCHAIN-os1.74.txt",
            "SHA256SUMS"]))
        self.assertIn("for OS 1.73,", open(os.path.join(self.out, "TOOLCHAIN.txt")).read())
        self.assertIn("for OS 1.74,", open(os.path.join(self.out, "TOOLCHAIN-os1.74.txt")).read())
        # the combined SHA256SUMS lists exactly the other eleven files, with their hashes
        combine_release.read_folder(self.out)
        self.assertEqual(len(open(os.path.join(self.out, "SHA256SUMS")).read().splitlines()), 11)

    def test_four_part_version(self):
        # a fixes release between two others (0.5.1.1): the version names pass through as they are
        make_folder(self.a, "1.73", "", "8972d70", version="0.5.1.1")
        make_folder(self.b, "1.74", "-os1.74", "13fa795", version="0.5.1.1")
        self.assertEqual(self.run_it(), 0)
        names = os.listdir(self.out)
        self.assertIn("rytm-sidecar-0.5.1.1.elemod", names)
        self.assertIn("rytm-sidecar-0.5.1.1-os1.74.elemod", names)
        self.assertIn("release 0.5.1.1 for OS 1.74,", open(os.path.join(self.out, "TOOLCHAIN-os1.74.txt")).read())

    def assert_refused(self):
        self.assertEqual(self.run_it(), 1)
        self.assertFalse(os.path.exists(self.out))

    def test_dev_bundle_refused(self):
        # a bundle with 0031 in its build is never combined into a release
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795",
                    bundle=bundle_json(sources=("0021-ext.s", "0031-remote-keys.s")))
        self.assert_refused()

    def test_dev_bundle_description_refused(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795", bundle=bundle_json(description="0021-ext, 0031-remote-keys."))
        self.assert_refused()

    def test_rkdev_version_or_name_refused(self):
        make_folder(self.a, "1.73", "", "8972d70", bundle=bundle_json(version="0.4.0-rkdev"))
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assert_refused()
        self.tearDown(); self.setUp()
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795", bundle_name="rytm-sidecar-0.4.0-rkdev-os1.74.elemod")
        self.assert_refused()

    def test_bundle_not_json_refused(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795", bundle="not a bundle")
        self.assert_refused()

    def test_shared_file_differs(self):
        for shared in ("LICENSE", "NOTICE", "elekloader-247d316-src.tar.gz"):
            with self.subTest(shared):
                self.tearDown(); self.setUp()
                make_folder(self.a, "1.73", "", "8972d70")
                make_folder(self.b, "1.74", "-os1.74", "13fa795", extra={shared: "something else"})
                self.assert_refused()

    def test_shared_file_missing(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        os.remove(os.path.join(self.b, "NOTICE"))
        write_sums(self.b)
        self.assert_refused()

    def test_stale_sums(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        with open(os.path.join(self.b, "core-0.1-os1.74.elemod"), "w") as fh:
            fh.write("rebuilt")
        self.assert_refused()

    def test_syx_refused(self):
        make_folder(self.a, "1.73", "", "8972d70", extra={"Analog-Rytm_MKII_OS1.73_rel0-4-0.syx": "firmware"})
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assert_refused()

    def test_folders_swapped(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795")
        make_folder(self.b, "1.73", "", "8972d70")
        self.assert_refused()

    def test_uncommitted(self):
        make_folder(self.a, "1.73", "", "8972d70",
                    toolchain=f"release 0.4.0 for OS 1.73, built from sidecar-mods {SHA} (uncommitted changes)\n")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assert_refused()

    def test_out_not_empty(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        os.makedirs(self.out)
        open(os.path.join(self.out, "old"), "w").close()
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(os.listdir(self.out), ["old"])

    def test_different_commits(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795",
                    toolchain=f"release 0.4.0 for OS 1.74, built from sidecar-mods {OTHER}\n")
        self.assert_refused()

    def test_not_head(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.expect = OTHER
        self.assert_refused()

    def test_no_commit_named(self):
        make_folder(self.a, "1.73", "", "8972d70", toolchain="release 0.4.0 for OS 1.73, built from sidecar-mods abc\n")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assert_refused()

    def test_extra_file(self):
        make_folder(self.a, "1.73", "", "8972d70", extra={"stray.tar.gz": "x"})
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        self.assert_refused()

    def test_missing_file(self):
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "-os1.74", "13fa795")
        os.remove(os.path.join(self.b, "core-0.1-os1.74.elemod"))
        write_sums(self.b)
        self.assert_refused()

    def test_colliding_names(self):
        # same file names in both folders (no OS suffix): the combined set would be short of twelve
        make_folder(self.a, "1.73", "", "8972d70")
        make_folder(self.b, "1.74", "", "13fa795")
        self.assert_refused()


LOCK = {combine_release.LOCK: json.dumps({"device": "analog-rytm-mk2", "id": "0x00000001", "fields": []})}


class OneOS(unittest.TestCase):
    """A release that builds one OS (0.5.x: 1.74 only): the asset folder is that OS's folder, checked, with one
    SHA256SUMS and one TOOLCHAIN.txt."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = os.path.join(self.tmp.name, "0.5.2-os1.74")
        self.out = os.path.join(self.tmp.name, "0.5.2-assets")
        self.expect = SHA

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, os_a="1.74"):
        return combine_release.main([self.a, self.out, "--os-a", os_a, "--expect-commit", self.expect])

    def test_one_folder(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2", extra=LOCK)
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(sorted(os.listdir(self.out)), sorted([
            "core-0.1-os1.74.elemod", "rytm-sidecar-0.5.2-os1.74.elemod", "elekloader-13fa795-core-ar2-src.tar.gz",
            "elekloader-247d316-src.tar.gz", "LICENSE", "NOTICE", "TOOLCHAIN.txt", "SHA256SUMS",
            combine_release.LOCK]))
        self.assertIn("for OS 1.74,", open(os.path.join(self.out, "TOOLCHAIN.txt")).read())
        combine_release.read_folder(self.out)
        self.assertEqual(len(open(os.path.join(self.out, "SHA256SUMS")).read().splitlines()), 8)

    def test_a_set_without_the_storage_lockfile_is_refused(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2")
        self.assert_refused()

    def test_a_lockfile_that_is_no_lockfile_is_refused(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2", extra={combine_release.LOCK: "{}"})
        self.assert_refused()

    def assert_refused(self, os_a="1.74"):
        self.assertEqual(self.run_it(os_a), 1)
        self.assertFalse(os.path.exists(self.out))

    def test_wrong_os(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2", extra=LOCK)
        self.assert_refused("1.73")

    def test_uncommitted(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2",
                    toolchain=f"release 0.5.2 for OS 1.74, built from sidecar-mods {SHA} (uncommitted changes)\n",
                    extra=LOCK)
        self.assert_refused()

    def test_not_head(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2", extra=LOCK)
        self.expect = OTHER
        self.assert_refused()

    def test_syx_refused(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2",
                    extra={"Analog-Rytm_MKII_OS1.74_rel0-5-2.syx": "firmware", **LOCK})
        self.assert_refused()

    def test_out_not_empty(self):
        make_folder(self.a, "1.74", "-os1.74", "13fa795", version="0.5.2", extra=LOCK)
        os.makedirs(self.out)
        open(os.path.join(self.out, "old"), "w").close()
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(os.listdir(self.out), ["old"])


if __name__ == "__main__":
    unittest.main()
