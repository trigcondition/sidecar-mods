"""The suites' USB host is a Sidecar (0.5.3, mods/0026-remote-ui/design.md "0.5.3 quiet"): a Sidecar answers the Rytm's
hellos, and a Rytm whose link has heard no host message 10 s after its port came up sends nothing. A harness that stands in
for the Sidecar without answering adds args(): a keepalive (3C 1) every AT M instructions (8 s) on a grid of the clock, so
every link (a warm run's port-up, a cold boot's, one that came up in the run a snapshot continues) hears it before its quiet. The tests of the quiet itself
pass host=False.
"""
KEEPALIVE = bytes.fromhex("f07d52543c01f7")
AT = 1600


def args(start, length, anchor=None):
    """dtboot arguments for a run of `length` M instructions from clock `start` (M): a keepalive at every anchor + k * AT
    inside the run. anchor: the clock the grid counts from (us_emu: the base's, so the runs one snapshot continues
    from another keep one 8 s grid: a link that came up in an earlier run hears one within 8 s); default start."""
    a = start if anchor is None else anchor
    k = int((start - a) // AT) + 1   # (negative before the anchor: a cold boot)
    out = []
    while a + k * AT < start + length:
        if a + k * AT > start:
            out += ["--usb-midi", f"{KEEPALIVE.hex()}@{a + k * AT:g}M"]
        k += 1
    return out
