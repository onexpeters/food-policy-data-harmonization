# Food policy data harmonisation

Recovered research artifacts from October 2026. The V12 reference workbook documents 240,985 observations across 28 studies and 56 variables. This is a partial reproducibility package: the recovered source implements generic inventory, conversion, schema alignment, validation and export, but only one registered study-specific harmoniser (3_antonschmidt). It does not independently regenerate V12 from raw data.

## Usage

```sh
cd data_harmonization
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python food_harmonization_pipeline.py --root /path/to/study_folders --output-dir outputs
python validation/validate_master.py /path/to/food_master_dataset_v12_28studies_complete.xlsx
```

Optional conversion flags: --convert-sav, --convert-xls, --convert-rds. The conversions are separate exports, not automatic mappings. The optional --base-master argument expects a pre-harmonised CSV; do not include the same study twice. Dependencies are unpinned because the original execution environment has not been recovered.

## Known limitations

- Beyer: 29,478 main-dish records, but converted transaction times were flattened; treatment fields are blank. The paper's narrower 22,713-record sample is not replicated.
- Stillman and Lane: country assignment unresolved.
- Roe: no row-level raw observations available.
- Remaining study transformations and source versions must be recovered and validated.
- The units of analysis differ; rows are not interchangeable independent participants.

The reference manifest records the expected structural counts and reference workbook hash. Structural checks are not proof of raw-to-master reproducibility. Raw and merged datasets are excluded pending review of source licences, privacy obligations and redistribution rights.

Related research: https://github.com/ynot-institute-queens-cam/predictive-insights-food-policy
