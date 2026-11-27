"""The suites' USB host is a Sidecar (0.5.3, mods/0026-remote-ui/design.md "0.5.3 quiet"): a Sidecar answers the Rytm's
hellos, and a Rytm whose link has heard no host message 10 s after its port came up sends nothing. A harness that stands in
for the Sidecar without answering adds args(): one keepalive (3C 1) AT M instructions (8 s) after the run's start, after a
warm run's hellos and a cold boot's first UI tick, before the quiet. The tests of the quiet itself pass host=False."""
KEEPALIVE = bytes.fromhex("f07d52543c01f7")
AT = 1600


def args(start, length):
    """dtboot arguments for a run of `length` M instructions from clock `start` (M); none for a shorter run."""
    return ["--usb-midi", f"{KEEPALIVE.hex()}@{start + AT:g}M"] if length > AT else []
