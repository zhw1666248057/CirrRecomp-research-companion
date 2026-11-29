import csv
import tempfile
import unittest
from pathlib import Path
from evaluate_scores import CRITERIA, FINAL, FIELDS, KEYS, evaluate, load_csv, wilson


def rows():
    return {("SYN0001", g): {**{f: "Met" for f in CRITERIA}, FINAL: "Recompensated"} for g in ("VII", "VIII")}


class EvaluationTests(unittest.TestCase):
    def test_six_plus_final_distinguished(self):
        ref = rows()
        pred = rows()
        pred[("SYN0001", "VIII")][FINAL] = "Not recompensated"
        result = evaluate(ref, pred)["guidelines"]["VIII"]
        self.assertEqual(result["six_criterion_agreement"]["proportion"], 1)
        self.assertEqual(result["complete_agreement_six_plus_final"]["proportion"], 0)

    def test_missing_not_dropped_or_recoded_as_clinical_unknown(self):
        result = evaluate(rows(), {})["guidelines"]["VII"]
        self.assertEqual(result["missing_prediction_rows"], 1)
        self.assertEqual(result["complete_agreement_six_plus_final"]["n"], 1)
        self.assertEqual(result["final_confusion_reference_rows_prediction_columns"]["Recompensated"]["TECHNICAL_FAILURE"], 1)

    def test_genuine_unknown_matches(self):
        ref, pred = rows(), rows()
        for d in (ref, pred):
            d[("SYN0001", "VII")]["HE / treatment"] = "Insufficient information"
            d[("SYN0001", "VII")][FINAL] = "Insufficient information"
        self.assertEqual(evaluate(ref, pred)["guidelines"]["VII"]["complete_agreement_six_plus_final"]["matched"], 1)

    def test_invalid_subfield_does_not_invalidate_legitimate_final(self):
        pred = rows()
        pred[("SYN0001", "VII")]["Required duration"] = "12 months"
        r = evaluate(rows(), pred)["guidelines"]["VII"]
        self.assertEqual(r["rows_with_invalid_fields"], 1)
        self.assertEqual(r["field_agreement"][FINAL]["matched"], 1)
        self.assertEqual(r["complete_agreement_six_plus_final"]["matched"], 0)

    def test_unknown_prediction_key_rejected(self):
        pred = rows()
        pred[("SYN9999", "VII")] = pred[("SYN0001", "VII")]
        with self.assertRaises(ValueError):
            evaluate(rows(), pred)

    def test_technical_failure_with_stale_valid_labels_cannot_match(self):
        pred = rows()
        pred[("SYN0001", "VII")]["technical_failure"] = "true"
        r = evaluate(rows(), pred)["guidelines"]["VII"]
        self.assertEqual(r["explicit_technical_failure_rows"], 1)
        self.assertEqual(r["complete_agreement_six_plus_final"]["matched"], 0)
        self.assertEqual(r["field_agreement"][FINAL]["matched"], 0)
        self.assertEqual(r["final_confusion_reference_rows_prediction_columns"]["Recompensated"]["TECHNICAL_FAILURE"], 1)

    def test_invalid_technical_failure_flag_is_not_silently_ignored(self):
        pred = rows()
        pred[("SYN0001", "VII")]["technical_failure"] = "maybe"
        with self.assertRaises(ValueError):
            evaluate(rows(), pred)

    def test_false_failure_flag_preserves_valid_prediction(self):
        pred = rows()
        pred[("SYN0001", "VII")]["technical_failure"] = "false"
        self.assertEqual(evaluate(rows(), pred)["guidelines"]["VII"]["complete_agreement_six_plus_final"]["matched"], 1)

    def test_duplicate_csv_keys_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test.csv"
            with p.open("w", newline="", encoding="utf-8") as h:
                w = csv.writer(h)
                w.writerow(KEYS + FIELDS)
                row = ["SYN0001", "VII"] + ["Met"] * 6 + ["Recompensated"]
                w.writerow(row)
                w.writerow(row)
            with self.assertRaises(ValueError):
                load_csv(p)

    def test_wilson_boundaries(self):
        lo, hi = wilson(500, 500)
        self.assertGreater(lo, 0.99)
        self.assertAlmostEqual(hi, 1)
        self.assertAlmostEqual(wilson(0, 500)[0], 0)


if __name__ == "__main__":
    unittest.main()
