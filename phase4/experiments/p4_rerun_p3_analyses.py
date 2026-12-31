"""Task 1.3: rerun the unchanged phase-3 analysis code on the target-independent (TI) reruns.
The phase-3 results stay untouched in phase3/results/.
New outputs go to phase4/results/ti_rerun_eden/ and phase4/results/ti_rerun_crms/, with the same file names as phase 3.

usage: python p4_rerun_p3_analyses.py eden|crms
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "phase3" / "experiments")); sys.path.insert(0, str(ROOT / "src"))
import p3_common as C


def run_eden():
    out = ROOT / "phase4" / "results" / "ti_rerun_eden"; out.mkdir(parents=True, exist_ok=True)
    C.RUNS = ROOT / "data" / "processed" / "p4_runs_ti"; C.RES = out
    import p3_analyze_reliability as R, p3_analyze_effort_design as ED
    R.RES = out; ED.RES = out
    R.main(); ED.main()


def run_crms():
    out = ROOT / "phase4" / "results" / "ti_rerun_crms"; out.mkdir(parents=True, exist_ok=True)
    import p3_analyze_crms as K          # sets C.RUNS / C.P / C.SITES for CRMS at import
    import p3_analyze_reliability as R, p3_analyze_effort_design as ED
    C.RUNS = ROOT / "data" / "processed" / "p4_runs_crms_ti"; C.RES = out
    K.RES = out; R.RES = out; ED.RES = out
    K.main()


if __name__ == "__main__":
    {"eden": run_eden, "crms": run_crms}[sys.argv[1]]()
