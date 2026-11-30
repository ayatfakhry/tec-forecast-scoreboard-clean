"""Verdicts for the hypotheses of PROTOCOL_v2.md from a results file.

Usage: python src/v2.py results/test2026_v2.json
"""
import json
import sys


def verdict(ci):
    lo, hi = ci
    return "confirmed" if lo > 0 else "reversed" if hi < 0 else "not confirmed"


def hypotheses(r):
    m = r["models"]
    pair = r["pairwise_skill"]["mean3 vs blend"]
    return {
        "H1 mean3 beats persistence": {"skill": m["mean3"]["skill_vs_persistence"], "skill_ci95": m["mean3"]["skill_ci95"],
                                       "verdict": verdict(m["mean3"]["skill_ci95"])},
        "H2 blend beats persistence": {"skill": m["blend"]["skill_vs_persistence"], "skill_ci95": m["blend"]["skill_ci95"],
                                       "verdict": verdict(m["blend"]["skill_ci95"])},
        "H3 mean3 beats the blend": {"skill": pair["skill"], "skill_ci95": pair["skill_ci95"], "verdict": verdict(pair["skill_ci95"])},
    }


if __name__ == "__main__":
    for k, v in hypotheses(json.load(open(sys.argv[1]))).items():
        print(f"{k:28s} {v['verdict']:14s} skill {v['skill']:+.3f} (95% {v['skill_ci95'][0]:+.3f} to {v['skill_ci95'][1]:+.3f})")
