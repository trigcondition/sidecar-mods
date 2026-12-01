#!/usr/bin/env python3
"""tools/test_release_check.py: release_check's guard on test-only build params (no build needed).
    .venv/bin/python tools/test_release_check.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import release_check as R   # noqa: E402

ok = {"params": {"0014-hidden-machines": {"variants": 0, "test": 0}, "0021-ext": {"diag": 0, "slots": 1, "idleaudit": 0}}}
assert R.test_only_params(ok) == []
assert R.test_only_params({}) == [] and R.test_only_params({"params": {"0021-ext": {"slots": 1}}}) == []
audit = {"params": {"0021-ext": {"diag": 0, "slots": 1, "idleaudit": 1}}}
assert R.test_only_params(audit) == [("0021-ext", "idleaudit", 1)], R.test_only_params(audit)
both = {"params": {"0021-ext": {"diag": 1, "idleaudit": 0}, "0014-hidden-machines": {"test": 1}}}
assert R.test_only_params(both) == [("0021-ext", "diag", 1), ("0014-hidden-machines", "test", 1)]
print("release_check test-only params: ok")
