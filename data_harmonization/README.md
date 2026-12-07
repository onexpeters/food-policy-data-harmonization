# Food policy data harmonisation

Recovered October 2026 Python pipeline for heterogeneous food-choice study files. It provides source inventory and SHA-256 duplicate checks, legacy file conversion, a 56-column canonical schema, study-specific mappings, provenance and validation reports, and CSV/Excel export.

## Reproducibility status

The historical V12 master workbook records 240,985 observations across 28 studies and 56 variables. This recovered script contains only the `3_antonschmidt` study-specific harmoniser; the other transformations are not yet recovered. It is not a complete reproduction of V12. A supplied base CSV is appended to new records rather than automatically deduplicated; do not supply a base already containing the same study records. Validation reports are advisory, not proof of equivalence to V12.

## Usage

```bash
python -m pip install -r requirements.txt
python food_harmonization_pipeline.py --root /path/to/studies --output-dir /path/to/outputs
```

The optional `--convert-sav`, `--convert-xls` and `--convert-rds` switches export converted files for inspection; study-specific harmonisers must explicitly handle their inputs. `--base-master` accepts an existing CSV, and `--skip-excel` disables Excel output. Use a separate output directory outside the source tree.

## Data availability

The historical workbook and underlying row-level data are not included. Verify source licences, attribution and redistribution permissions before publication. The repository's software licence does not automatically apply to third-party data. The historical V12 workbook documents missing treatment assignment for Beyer due to lost transaction-time precision, uncertain country codes for Stillman and Lane, and missing row-level data for Roe. These limitations should be resolved or retained explicitly in future releases.
