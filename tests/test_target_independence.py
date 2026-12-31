"""Automated regression test (phase 4, Task 1.2): perturbing a target station's hidden water-level history must not
change its regional prediction, its calibration priors, its c0 prior or its final calibrated prediction in the
target-independent engine. The legacy (phase-3) engine is expected to fail this for reference-member targets.

Run:  .venv/Scripts/python.exe -m pytest tests/test_target_independence.py -q      (about 3-6 min, EDEN only)
Full matrix (EDEN + CRMS, all schemes): phase4/experiments/p4_target_independence.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "phase4" / "experiments"))
import pytest
import p4_target_independence as T

TOL = 1e-9


def _changed(rows):
    return max(max(r["max_abs_dD"], r["max_abs_dprior"], r["abs_dc0"], r["max_abs_dpred"]) for r in rows)


@pytest.mark.parametrize("scheme", ["spatial", "cmpA"])
def test_target_independent_member(scheme):
    cf = T.configs("EDEN"); mem = sorted(cf[3]["refs"])[0]
    assert _changed(T.compare("EDEN", True, scheme, 3, mem, True)) <= TOL


def test_target_independent_nonmember():
    import phase3_engine as E
    cf = T.configs("EDEN"); refs = set(cf[3]["refs"]); t = [s for s in E.SITES if s not in refs][0]
    assert _changed(T.compare("EDEN", True, "spatial", 3, t, False)) <= TOL


def test_legacy_engine_leaks_for_reference_members():
    cf = T.configs("EDEN"); mem = sorted(cf[3]["refs"])[0]
    assert _changed(T.compare("EDEN", False, "spatial", 3, mem, True)) > 1.0
