# Assessment output format

The CSV comparison utility expects one row for each case and guideline. The reference file must include one `VII` and one `VIII` row for each case. Case identifiers are opaque strings; the examples use invented identifiers.

| Column | Content |
|---|---|
| Case ID | Case identifier |
| Guideline | `VII` or `VIII` |
| Etiological control | Criterion result |
| Ascites / diuretics | Criterion result |
| HE / treatment | Criterion result |
| Variceal bleeding | Criterion result |
| Required duration | Criterion result |
| Liver function | Criterion result |
| Final assessment | Final category |

Criterion values are `Met`, `Not met`, or `Insufficient information`. The etiological-control field additionally allows `Not applicable (etiology)`. Final categories are `Recompensated`, `Not recompensated`, `Insufficient information`, and `Not applicable (etiology)`.

These labels specify an exchange format, not the clinical rules that produce a label. No thresholds, retrieval procedures, aggregation logic, or clinical recommendations are implemented by the comparison utility.

The JSON row schema additionally supports a reason for non-applicability and optional evidence/checklist entries. It is a companion output format, not a specification of the hosted service's network API. The CSV evaluator does not validate optional evidence objects or determine clinical applicability.

An optional CSV `technical_failure` field accepts blank/`false`/`0` or `true`/`1`. A flagged failure is excluded from matching but remains in the reference denominator. Duplicate case-guideline keys and prediction keys absent from the reference are rejected. Extra descriptive CSV columns are ignored by the metric calculation.
