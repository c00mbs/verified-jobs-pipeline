"""Measure anomaly-detection precision/recall/F1 on the labeled fictional
eval set. Run from repo root: python3 eval/evaluate.py

The detector is unsupervised and its thresholds (src/anomaly.py defaults)
were fixed before this set was generated; nothing here fits parameters.
Metrics describe performance on synthetic data with known-by-construction
labels only — see RESULTS.md for method and limits.
"""
import json
import os
import sys
from collections import Counter
import random
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from anomaly import detect, DEFAULT_CONFIG

TODAY = date(2026, 12, 20)  # reference date the eval set was built against


def evaluate(rows, today=TODAY, config=None):
    results = detect(rows, today, config)
    tp = fp = fn = tn = 0
    per_family = {}
    for row, res in zip(rows, results):
        pred, gold = res["flagged"], bool(row["label"])
        tp += pred and gold
        fp += pred and not gold
        fn += not pred and gold
        tn += not pred and not gold
        fam = per_family.setdefault(row["family"], Counter())
        fam["n"] += 1
        fam["flagged"] += pred
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)
          if precision + recall else 0.0)
    return {"n": len(rows), "positives": tp + fn, "tp": tp, "fp": fp,
            "fn": fn, "tn": tn, "precision": precision, "recall": recall,
            "f1": f1, "per_family": {k: dict(v) for k, v in
                                      sorted(per_family.items())}}


def bootstrap_ci(rows, today=TODAY, config=None, reps=2000, seed=20261222):
    """Seeded bootstrap 95% CIs for precision/recall/F1.

    Resamples (predicted, gold) pairs with replacement. This measures
    sampling uncertainty of the metrics on this synthetic set only; it
    does not re-run the corpus-relative detector on resampled corpora
    and says nothing about real listings.
    """
    results = detect(rows, today, config)
    pairs = [(bool(r["flagged"]), bool(row["label"]))
             for row, r in zip(rows, results)]
    rng = random.Random(seed)
    stats = {"precision": [], "recall": [], "f1": []}
    for _ in range(reps):
        sample = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        tp = sum(p and g for p, g in sample)
        fp = sum(p and not g for p, g in sample)
        fn = sum(not p and g for p, g in sample)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        stats["precision"].append(prec)
        stats["recall"].append(rec)
        stats["f1"].append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    out = {}
    for key, vals in stats.items():
        vals.sort()
        out[key] = (vals[int(0.025 * reps)], vals[min(reps - 1, int(0.975 * reps))])
    return out


if __name__ == "__main__":
    path = os.path.join(os.path.dirname(__file__), "..",
                        "data", "eval_listings.json")
    with open(path) as fh:
        rows = json.load(fh)
    m = evaluate(rows)
    print(f"config: {DEFAULT_CONFIG}")
    print(f"n={m['n']}  anomalous={m['positives']}  "
          f"TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']}")
    print(f"precision={m['precision']:.3f}  recall={m['recall']:.3f}  "
          f"F1={m['f1']:.3f}")
    ci = bootstrap_ci(rows)
    for key in ("precision", "recall", "f1"):
        lo, hi = ci[key]
        print(f"bootstrap 95% CI {key}: [{lo:.3f}, {hi:.3f}] "
              f"(2000 seeded resamples of prediction/label pairs)")
    print("flagged by family:")
    for family, c in m["per_family"].items():
        print(f"  {family:24s} {c['flagged']}/{c['n']}")
    print("threshold sensitivity (same set, config varied):")
    for z in (2.0, 2.5, 3.0, 3.5):
        for k in (1.0, 1.5, 2.0):
            s = evaluate(rows, config={"z_threshold": z, "iqr_k": k})
            print(f"  z>={z}  iqr_k={k}: precision={s['precision']:.3f} "
                  f"recall={s['recall']:.3f} F1={s['f1']:.3f} "
                  f"(FP={s['fp']} FN={s['fn']})")
