"""Public, dependency-free evaluation utilities; NOT the private clinical engine.

Input: UTF-8 CSV, one row per (Case ID, Guideline). Missing model rows and
invalid model labels are technical failures, never clinical information gaps.
Run: python evaluate_scores.py --reference reference.csv --prediction model.csv --out metrics.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

KEYS = ("Case ID", "Guideline")
CRITERIA = (
    "Etiological control", "Ascites / diuretics", "HE / treatment",
    "Variceal bleeding", "Required duration", "Liver function",
)
FINAL = "Final assessment"
FIELDS = CRITERIA + (FINAL,)
STATUSES = {"Met", "Not met", "Insufficient information"}
FINAL_STATUSES = (
    "Recompensated", "Not recompensated", "Insufficient information",
    "Not applicable (etiology)",
)


def allowed(field):
    if field == FINAL:
        return set(FINAL_STATUSES)
    return STATUSES | ({"Not applicable (etiology)"} if field == CRITERIA[0] else set())


def technical_failure(row):
    value = str(row.get("technical_failure", "")).strip().lower()
    if value in ("", "false", "0"):
        return False
    if value in ("true", "1"):
        return True
    raise ValueError("technical_failure must be blank, false/0, or true/1")


def load_csv(path, reference=False):
    rows = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Missing or duplicated column names")
        missing = set(KEYS + FIELDS) - set(reader.fieldnames)
        if missing:
            raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
        for number, original in enumerate(reader, 2):
            if None in original:
                raise ValueError(f"CSV row {number}: too many columns")
            row = {k: (v or "").strip() for k, v in original.items()}
            if not any(row.values()):
                continue
            key = (row[KEYS[0]], row[KEYS[1]])
            if not key[0] or key[1] not in ("VII", "VIII"):
                raise ValueError(f"CSV row {number}: invalid case key/guideline")
            if key in rows:
                raise ValueError(f"Duplicate case-guideline key: {key}")
            failed = technical_failure(row)
            if reference and failed:
                raise ValueError(f"Reference cannot be a technical failure: {key}")
            if reference and any(row[f] not in allowed(f) for f in FIELDS):
                raise ValueError(f"Invalid or incomplete reference: {key}")
            rows[key] = row
    if reference:
        ids7 = {k[0] for k in rows if k[1] == "VII"}
        ids8 = {k[0] for k in rows if k[1] == "VIII"}
        if not ids7 or ids7 != ids8:
            raise ValueError("Reference must contain exactly one VII and one VIII row per case")
    return rows


def wilson(successes, n):
    if not n:
        return None
    z = 1.959963984540054
    p = successes / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    width = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return [max(0.0, center - width), min(1.0, center + width)]


def rate(successes, n):
    return {"matched": successes, "n": n, "proportion": successes / n, "wilson_95ci": wilson(successes, n)}


def evaluate(reference, prediction):
    extra = set(prediction) - set(reference)
    if extra:
        raise ValueError(f"Prediction contains {len(extra)} keys absent from reference")
    result = {}
    details = []
    for guideline in ("VII", "VIII"):
        keys = sorted(k for k in reference if k[1] == guideline)
        n = len(keys)
        if n == 0:
            raise ValueError("Empty reference guideline")
        counts = {f: 0 for f in FIELDS}
        missing_rows = invalid_rows = flagged_failures = six = complete = 0
        confusion = {g: {p: 0 for p in FINAL_STATUSES + ("TECHNICAL_FAILURE",)} for g in FINAL_STATUSES}
        for key in keys:
            g = reference[key]
            p = prediction.get(key, {})
            missing = key not in prediction
            failed = technical_failure(p)
            invalid = [f for f in FIELDS if p.get(f) not in allowed(f)]
            missing_rows += int(missing)
            invalid_rows += int(bool(invalid) and not missing)
            flagged_failures += int(failed)
            match = {f: not failed and p.get(f) in allowed(f) and p.get(f) == g[f] for f in FIELDS}
            for f in FIELDS:
                counts[f] += int(match[f])
            six += int(all(match[f] for f in CRITERIA))
            complete += int(all(match.values()))
            final_prediction = p.get(FINAL) if not failed and p.get(FINAL) in FINAL_STATUSES else "TECHNICAL_FAILURE"
            confusion[g[FINAL]][final_prediction] += 1
            details.append({"case_id": key[0], "guideline": guideline,
                            "missing_prediction": missing, "technical_failure_flag": failed, "invalid_fields": invalid,
                            "mismatched_fields": [f for f in FIELDS if not match[f]]})
        result[guideline] = {
            "complete_agreement_six_plus_final": rate(complete, n),
            "six_criterion_agreement": rate(six, n),
            "field_agreement": {f: rate(counts[f], n) for f in FIELDS},
            "missing_prediction_rows": missing_rows,
            "rows_with_invalid_fields": invalid_rows,
            "explicit_technical_failure_rows": flagged_failures,
            "final_confusion_reference_rows_prediction_columns": confusion,
        }
    return {"guidelines": result, "row_audit": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--prediction", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve() in {args.reference.resolve(), args.prediction.resolve()}:
        parser.error("Output must not overwrite an input")
    metrics = evaluate(load_csv(args.reference, True), load_csv(args.prediction))
    metrics["provenance"] = {
        "reference_sha256": hashlib.sha256(args.reference.read_bytes()).hexdigest(),
        "prediction_sha256": hashlib.sha256(args.prediction.read_bytes()).hexdigest(),
        "unit": "case within guideline; VII and VIII are not independent patients",
        "denominator": "all reference cases; no case is dropped for a failed prediction",
        "confidence_interval": "Wilson binomial 95%; separate for each guideline",
    }
    args.out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved evaluation:", args.out)


if __name__ == "__main__":
    main()
