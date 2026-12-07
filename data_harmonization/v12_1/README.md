# Food policy data harmonisation — V12.1

Complete source-backed reconstruction of the October 2026 harmonised dataset: 240,985 observations, 28 studies and 56 variables. The original V12 is preserved. V12.1 corrects 42 Lemken survey gender values using the original survey and the authors' codebook. Every other field agrees with V12 after provenance-key alignment (numeric tolerance rtol=1e-10, atol=1e-9). Gravert's three rows per source row are distinguished by food category. This is a reconstruction of the harmonisation, not a reanalysis of every paper.

## Reproduce from original data

Obtain the original `food.zip` from the research team. Its SHA-256 is `8067992069fc97bec6c51163a1c13c279f8cb7448c0592adecae5bb803c9f73f`. The archive and merged data are not distributed here because redistribution rights have not been established. Put it in `archives/`. Python 3.13.5 and package versions in requirements.txt were tested.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python prepare_inputs.py --archives archives --output inputs --raw-only
python reproduce.py --root inputs/food --output output --convert
python export_workbook.py --csv output/food_standardized_numeric_v12_1.csv --xlsx output/food_master_dataset_v12_1_28studies.xlsx
```

`reproduce.py` requires exactly 28 study handlers, all expected per-study row counts, 240,985 rows and 56 fields, and unique provenance keys. For additional historical comparison, supply `--reference archives/food_standardized_numeric_v12_28studies.csv` to reproduce.py. It must show 27 matching studies and only the documented 42 gender differences in study 4. This reference is never used to generate output. To compare raw conversions against archival conversions, extract the three historical conversion archives separately, then supply `--archival-conversions` pointing to the directory containing `_converted_sav`, `_converted_xls`, `_converted_rds`. The workbook exporter independently reads the resulting OOXML and checks every cell against the regenerated CSV, including missingness.

## Evidence and limitations

- `original_pipeline.py` preserves the recovered October script; `rebuild_verified.py` and `remaining_handlers.py` contain the 28 reconstructed handlers. `reproduce.py` is the complete entry point.
- `conversion_validation.csv` documents independent decoding of 14 SAV files, 3 legacy XLS files (4 sheets) and 2 RDS files. Numeric/date fields matched. Some unused SAV free-text strings differ in the restricted independent decoder; these do not change the harmonised output. The readers are specific to the archived formats and not general replacement libraries.
- The raw Beyer RDS time object retains hours/minutes in attributes, but historical conversion flattened the numeric time to zero. The reconstruction deliberately preserves the historical blank treatment fields rather than changing inclusion or treatment rules. A separate scientific revision can use the recovered timestamps.
- Lemken organised survey and original questionnaire agree for all 125 respondents: 103 female, 21 male, 1 diverse. V12 recorded 94 female and 31 male. 42 codes differ; use original survey codes (1 female, 2 male, 3 diverse). V12 is retained unchanged.
- Country and sample decisions, source provenance, codebooks, and historical exclusions are documented in the CSV metadata. Roe remains excluded because row-level data was unavailable. Mixed units of observation require study-aware statistical analysis. Historical mapping choices are not independently endorsed by matching V12.
- All row-level data and original research archives are deliberately excluded from the public code package. Check original data-use permissions and attribution before redistribution.
