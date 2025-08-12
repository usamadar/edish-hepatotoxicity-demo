# Safety Analyst — Hepatotoxicity (with HTML UI)

A minimal FastAPI app that implements a rules-first hepatotoxicity detector (Hy's Law and R-ratio) and serves a tiny HTML UI with an eDISH plot and a Hy's Law badge.

## Quickstart
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload
```
Open http://127.0.0.1:8000/ and upload the example CSVs from `examples/` to test.

## CSV schemas

### Labs (`examples/sample_labs.csv`)
Minimal columns:
- `subject_id` (or SDTM `USUBJID`)
- `datetime` ISO8601 (or SDTM `LBDTC`)
- `test_code` in {ALT, AST, ALP, TBIL} (or SDTM `LBTESTCD`)
- `value` numeric (or SDTM `LBSTRESN` or `LBORRES` if convertible)
- `unit` text (or SDTM `LBSTRESU` / `LBORRESU`) — enzymes in U/L, bilirubin in mg/dL (µmol/L will be converted)
- `uln` numeric ULN for that record (or SDTM `LBSTNRHI`)

### Exposure (`examples/sample_exposure.csv`)
- `subject_id` (or `USUBJID`)
- `dose_start` ISO8601 (or `EXSTDTC`)
- `dose_end` ISO8601 or empty for ongoing (or `EXENDTC`)
- optional: `treatment`

## What it does
- Computes multiples of ULN for ALT/AST/ALP/TBIL
- Detects Hy's Law candidates (ALT/AST ≥3×ULN AND TBIL >2×ULN with ALP <2×ULN) allowing TBIL to rise within 0–28 days after ALT/AST peak
- Classifies pattern via R-ratio (hepatocellular/cholestatic/mixed)
- Builds an eDISH scatter (ALT×ULN vs TBIL×ULN) and a Hy's Law badge

This is a PoC; extend as needed (episodes, confounder scanning, SDTM XPT ingest, etc.).
