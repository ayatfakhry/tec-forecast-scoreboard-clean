import os

import pytest
from conftest import ROOT

import v2


def test_verdicts():
    assert v2.verdict([0.01, 0.2]) == "confirmed"
    assert v2.verdict([-0.01, 0.2]) == "not confirmed"
    assert v2.verdict([-0.3, -0.01]) == "reversed"


def test_hypotheses_from_a_results_file():
    r = {"models": {"mean3": {"skill_vs_persistence": 0.09, "skill_ci95": [0.06, 0.11]},
                    "blend": {"skill_vs_persistence": 0.07, "skill_ci95": [0.03, 0.10]}},
         "pairwise_skill": {"mean3 vs blend": {"skill": 0.02, "skill_ci95": [-0.01, 0.05]}}}
    h = v2.hypotheses(r)
    assert [v["verdict"] for v in h.values()] == ["confirmed", "confirmed", "not confirmed"]


def test_run_script_guards_the_preregistration():
    s = open(os.path.join(ROOT, "scripts", "run_v2.sh")).read()
    for guard in ("git ls-files --error-unmatch PROTOCOL_v2.md", "git diff --quiet HEAD -- PROTOCOL_v2.md src/",
                  "results/test2026_v2.json exists"):
        assert guard in s
    proto = open(os.path.join(ROOT, "PROTOCOL_v2.md")).read()
    assert "2025-11-01 to 2026-10-31" in proto and "--pair mean3:blend" in s


@pytest.mark.skipif(not os.path.exists(os.path.join(ROOT, "results", "test2026_v2.json")), reason="v2 not run yet")
def test_v2_results_have_all_hypotheses():
    import json
    h = v2.hypotheses(json.load(open(os.path.join(ROOT, "results", "test2026_v2.json"))))
    assert len(h) == 3
