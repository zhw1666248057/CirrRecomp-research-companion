# CirrRecomp-Agent — research companion

**Hosted demonstration:** [cirrrecomp.com](https://cirrrecomp.com/)

CirrRecomp-Agent supports structured assessment of cirrhosis recompensation under Baveno VII and VIII. This repository is a **limited research companion**, containing an assessment output specification, a high-level tool catalogue, and utilities for comparing already completed assessments.

**The clinical inference engine is not distributed here.** This repository does not contain clinical extraction prompts, retrieval implementations, clinical or temporal decision tools, orchestration logic, knowledge resources, case libraries, model weights, or deployment code. It cannot run the complete Agent or reproduce its clinical inference independently.

## Try the hosted demonstration

Visit [https://cirrrecomp.com/](https://cirrrecomp.com/) to try the example cases or enter a self-authored fictional case. No access code is required. Do not enter real patient records or identifiers. The hosted service is a research demonstration; this companion release is not a clinical validation claim or a substitute for professional judgment.

## Repository structure

```text
.
├── README.md
├── CITATION.cff
├── CHANGELOG.md
├── RIGHTS.md
├── VERSION
├── evaluate_scores.py            # comparison of supplied categorical outputs
├── docs/
│   ├── TOOL_CATALOG.md           # names and purposes; no implementations
│   ├── OUTPUT_FORMAT.md          # six criteria and final label
│   ├── RELEASE_SCOPE.md          # included and restricted components
│   └── CODE_AVAILABILITY.md      # exact availability statement
├── schemas/
│   └── assessment.schema.json
├── examples/                    # invented interface fixtures only
│   ├── README.md
│   ├── reference.csv
│   └── prediction.csv
└── tests/
    └── test_metrics.py
```

## Run the comparison example

Python 3.11 or newer; no external packages or model credentials are needed. Run from the repository root:

```sh
python -m unittest discover -s tests -v
python evaluate_scores.py --reference examples/reference.csv --prediction examples/prediction.csv --out example_metrics.json
```

The CSV fixtures contain two invented case identifiers and deliberately chosen label combinations. They demonstrate file handling and metric calculation; they are not patient cases, model predictions, expert judgments, or evidence of diagnostic performance.

## Metrics

- **Complete agreement:** all six criteria **and** the final classification match the supplied reference.
- **Six-criterion agreement:** all six criteria match, regardless of the final classification.
- **Field-level agreement:** each individual field matches the supplied reference.

The evaluator reports separate VII and VIII results, with all reference cases retained in each denominator. Missing predictions and invalid labels do not count as agreement. An explicit technical failure never becomes a clinical `Insufficient information` label. Wilson 95% confidence intervals are provided separately for each guideline; the script does not pool VII and VIII observations as independent patients. It compares labels without deciding whether a reference judgment is clinically correct.

## Scope, versions, and rights

This companion has its own version (`0.1.0`), separate from the private Agent and any study-specific model configuration. It is not the original frozen study inference environment. No original study data or study reference labels are included.

See [release scope](docs/RELEASE_SCOPE.md), [code availability](docs/CODE_AVAILABILITY.md), and [rights notice](RIGHTS.md). This is a limited code disclosure, **not a release of the complete Agent under an open-source license**. Research methods and access restrictions must be described accurately in any associated manuscript.
