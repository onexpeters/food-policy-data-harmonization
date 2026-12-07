#!/usr/bin/env python3
"""
food_harmonization_pipeline.py

Reproducible pipeline for traversing heterogeneous food-choice study folders,
converting legacy formats, harmonising study-specific variables into a common
schema, validating the result, and exporting a merged dataset.

Design principles
-----------------
1. Harmonise concepts, not column names.
2. Do not infer mappings that are not supported by source files, codebooks,
   syntax/replication code, or the published paper.
3. Preserve provenance via study_code, source_file, source_sheet, source_row.
4. Keep structural missingness blank rather than fabricating values.
5. Keep treatment assignment, treatment-active status, and treatment detail
   as separate variables.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
LOGGER = logging.getLogger("food-harmonisation")

CANONICAL_COLUMNS = [
    "study_code", "country_code", "source_row", "unit_type_code",
    "treatment_detail_code", "study_phase_code", "record_id", "date_time",
    "meal_period_code", "intervention_active_code", "treatment_group_code",
    "food_choice_code", "food_choice_detail_code", "currency_code",
    "price_value", "location_code", "serving_station_code",
    "origin_country_code", "party_size", "hotel_days",
    "sustainable_food_attitude_mean", "communication_attention_mean",
    "gender_code", "age_years", "age_band_code", "purchase_quantity_count",
    "co2e_g", "menu_options_count", "sales_count", "income_code",
    "household_size", "diet_code", "satisfaction_code",
    "satisfaction_scale_max", "hunger_scale_max", "hunger_value",
    "portion_quantity_g", "food_choice_2_code", "race_code",
    "hispanic_code", "consumption_g", "total_meat_weight_g",
    "consumption_kcal", "education_code", "food_waste_g_per_person",
    "food_waste_total_g", "participant_count", "customer_type_code",
    "carbon_label_selected_code", "online_order_code",
    "carbon_intensity_gco2e_per_kg", "passenger_count",
    "customer_group_code", "takeaway_code", "source_file", "source_sheet",
]

FOOD_CHOICE_CODES = {
    1: "beef / ruminant / red meat",
    2: "pork",
    3: "poultry",
    4: "fish / seafood",
    5: "vegetarian / vegan / plant",
    6: "blended meat-plant",
    7: "meat unspecified",
    8: "other / unclear",
}

GENDER_CODES = {1: "female", 2: "male", 3: "nonbinary / other", 4: "prefer not to answer"}
UNIT_TYPE_CODES = {1: "choice / transaction", 2: "respondent record", 3: "aggregate site/day", 4: "other observation"}
COUNTRY_CODES = {
    56: "Belgium", 124: "Canada", 276: "Germany", 364: "Iran",
    380: "Italy", 392: "Japan", 528: "Netherlands", 620: "Portugal",
    724: "Spain", 752: "Sweden", 826: "United Kingdom", 840: "United States",
}


def clean_number(value):
    if value is None:
        return None
    if isinstance(value, str) and value.strip().lower() in {"", "na", "n/a", "nan", "none", "null"}:
        return None
    try:
        x = float(value)
        return int(x) if x.is_integer() else x
    except (TypeError, ValueError):
        return None


def numeric_string(value) -> str:
    x = clean_number(value)
    return "" if x is None else str(x)


def row_mean(values: Iterable, low: float, high: float) -> str:
    xs = []
    for value in values:
        x = clean_number(value)
        if x is not None and low <= float(x) <= high:
            xs.append(float(x))
    return "" if not xs else f"{sum(xs)/len(xs):.4f}"


def blank_record(columns: Optional[List[str]] = None) -> Dict[str, str]:
    return {c: "" for c in (columns or CANONICAL_COLUMNS)}


def sha256(path: Path, block_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b = f.read(block_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


@dataclass
class FileRecord:
    study: str
    relative_path: str
    suffix: str
    size_bytes: int
    sha256: str


def infer_study_name(root: Path, path: Path) -> str:
    rel = path.relative_to(root)
    return rel.parts[0] if rel.parts else path.stem


def discover_files(root: Path) -> pd.DataFrame:
    records = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part.startswith("_converted_") for part in rel.parts):
            continue
        records.append(FileRecord(
            infer_study_name(root, path), str(rel), path.suffix.lower(),
            path.stat().st_size, sha256(path)
        ))
    df = pd.DataFrame([r.__dict__ for r in records])
    return df.sort_values(["study", "relative_path"]).reset_index(drop=True) if not df.empty else df


def duplicate_report(inventory: pd.DataFrame) -> pd.DataFrame:
    if inventory.empty:
        return inventory.copy()
    counts = inventory.groupby("sha256")["sha256"].transform("size")
    return inventory[(inventory["sha256"] != "") & (counts > 1)].sort_values(["sha256", "relative_path"])


def convert_sav_tree(root: Path, output_root: Path) -> pd.DataFrame:
    import pyreadstat
    rows = []
    for sav_path in root.rglob("*.sav"):
        rel = sav_path.relative_to(root)
        out_dir = output_root / rel.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            df, meta = pyreadstat.read_sav(str(sav_path))
            csv_path = out_dir / f"{sav_path.stem}.csv"
            df.to_csv(csv_path, index=False)
            (out_dir / f"{sav_path.stem}_value_labels.json").write_text(
                json.dumps(meta.variable_value_labels, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
            (out_dir / f"{sav_path.stem}_column_labels.json").write_text(
                json.dumps(meta.column_names_to_labels, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
            rows.append({"source": str(rel), "status": "success", "rows": len(df), "columns": len(df.columns), "output_csv": str(csv_path.relative_to(output_root)), "error": ""})
        except Exception as exc:
            rows.append({"source": str(rel), "status": "failed", "rows": "", "columns": "", "output_csv": "", "error": str(exc)})
    return pd.DataFrame(rows)


def convert_xls_tree(root: Path, output_root: Path) -> pd.DataFrame:
    rows = []
    for xls_path in root.rglob("*.xls"):
        rel = xls_path.relative_to(root)
        out_dir = output_root / rel.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            sheets = pd.read_excel(xls_path, sheet_name=None, engine="xlrd")
            out_xlsx = out_dir / f"{xls_path.stem}.xlsx"
            with pd.ExcelWriter(out_xlsx, engine="openpyxl") as writer:
                for sheet_name, df in sheets.items():
                    df.to_excel(writer, sheet_name=str(sheet_name)[:31], index=False)
            for sheet_name, df in sheets.items():
                safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet_name))
                csv_path = out_dir / f"{xls_path.stem}__{safe}.csv"
                df.to_csv(csv_path, index=False)
                rows.append({"source": str(rel), "sheet": sheet_name, "status": "success", "rows": len(df), "columns": len(df.columns), "output_csv": str(csv_path.relative_to(output_root)), "error": ""})
        except Exception as exc:
            rows.append({"source": str(rel), "sheet": "", "status": "failed", "rows": "", "columns": "", "output_csv": "", "error": str(exc)})
    return pd.DataFrame(rows)


def convert_rds_tree(root: Path, output_root: Path) -> pd.DataFrame:
    import pyreadr
    rows = []
    for rds_path in root.rglob("*.rds"):
        rel = rds_path.relative_to(root)
        out_dir = output_root / rel.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            result = pyreadr.read_r(str(rds_path))
            if not result:
                rows.append({"source": str(rel), "object": "", "status": "no_tabular_object", "rows": "", "columns": "", "output_csv": "", "error": ""})
                continue
            for object_name, df in result.items():
                if not isinstance(df, pd.DataFrame):
                    continue
                object_name = object_name or "data"
                safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(object_name))
                csv_path = out_dir / f"{rds_path.stem}__{safe}.csv"
                df.to_csv(csv_path, index=False)
                rows.append({"source": str(rel), "object": object_name, "status": "success", "rows": len(df), "columns": len(df.columns), "output_csv": str(csv_path.relative_to(output_root)), "error": ""})
        except Exception as exc:
            rows.append({"source": str(rel), "object": "", "status": "failed", "rows": "", "columns": "", "output_csv": "", "error": str(exc)})
    return pd.DataFrame(rows)


Harmonizer = Callable[[Path, List[str]], pd.DataFrame]
HARMONIZERS: Dict[str, Harmonizer] = {}


def register_harmonizer(study_name: str):
    def decorator(fn: Harmonizer):
        HARMONIZERS[study_name] = fn
        return fn
    return decorator


def align_to_schema(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    out = df.copy()
    for c in columns:
        if c not in out.columns:
            out[c] = ""
    return out[columns]


@register_harmonizer("3_antonschmidt")
def harmonize_antonschmidt(study_dir: Path, columns: List[str]) -> pd.DataFrame:
    candidates = list(study_dir.rglob("*ex ante*ex post*.xlsx"))
    if not candidates:
        return pd.DataFrame(columns=columns)
    path = candidates[0]
    sheets = pd.read_excel(path, sheet_name=None)
    mappings = [("Ex ante", "1", "Q6", "Q5_Statement_"), ("Ex post", "2", "Q7", "Q6_Statement_")]
    origin_map = {2: "276", 3: "528", 5: "752", 6: "826", 7: "999"}
    output = []
    for sheet_name, phase, prefix, attitude_prefix in mappings:
        if sheet_name not in sheets:
            continue
        for idx, src in sheets[sheet_name].iterrows():
            r = blank_record(columns)
            gender_raw = clean_number(src.get(f"{prefix}_Item_3"))
            education_raw = clean_number(src.get(f"{prefix}_Item_7"))
            attitudes = [src.get(f"{attitude_prefix}{j}") for j in range(1, 21)]
            attention = ""
            if phase == "2":
                attention = row_mean([src.get(f"Q5_Instrument_{j}") for j in range(1, 4)], 1, 4)
            r.update({
                "study_code": "25", "country_code": "724", "source_row": str(idx + 2),
                "unit_type_code": "2", "treatment_detail_code": phase, "study_phase_code": phase,
                "record_id": numeric_string(src.get("Respondent No.")),
                "intervention_active_code": "0" if phase == "1" else "1",
                "treatment_group_code": "0" if phase == "1" else "1",
                "origin_country_code": origin_map.get(clean_number(src.get(f"{prefix}_Item_4")), ""),
                "party_size": numeric_string(src.get("Party_Size")),
                "hotel_days": numeric_string(src.get(f"{prefix}_Item_1")),
                "sustainable_food_attitude_mean": row_mean(attitudes, 1, 7),
                "communication_attention_mean": attention,
                "gender_code": {1: "2", 2: "1"}.get(gender_raw, ""),
                "age_years": numeric_string(src.get(f"{prefix}_Item_2")),
                "education_code": str(int(education_raw) - 1) if education_raw in {2, 3, 4, 5} else "",
                "source_file": str(path.relative_to(study_dir.parent)), "source_sheet": sheet_name,
            })
            output.append(r)
    return pd.DataFrame(output, columns=columns)


# Add further study-specific functions with @register_harmonizer("study_folder_name").
# This is intentionally explicit: each harmonization is a research decision,
# not a generic rename operation.


def read_base_master(path: Optional[Path], columns: List[str]) -> pd.DataFrame:
    if path is None:
        return pd.DataFrame(columns=columns)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return align_to_schema(df, columns)


def run_harmonizers(root: Path, columns: List[str]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    frames, audit = [], []
    for study_name, harmonizer in HARMONIZERS.items():
        study_dir = root / study_name
        if not study_dir.exists():
            audit.append({"study": study_name, "status": "not_found", "rows_added": 0, "note": ""})
            continue
        try:
            df = align_to_schema(harmonizer(study_dir, columns), columns)
            frames.append(df)
            audit.append({"study": study_name, "status": "success", "rows_added": len(df), "note": ""})
        except Exception as exc:
            LOGGER.exception("Failed harmonising %s", study_name)
            audit.append({"study": study_name, "status": "failed", "rows_added": 0, "note": str(exc)})
    merged = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=columns)
    return merged, pd.DataFrame(audit)


def validate_master(df: pd.DataFrame) -> pd.DataFrame:
    checks = []
    checks.append({"check": "row_count", "value": len(df), "status": "info"})
    checks.append({"check": "study_count", "value": df["study_code"].replace("", pd.NA).nunique(), "status": "info"})
    miss_study = int((df["study_code"].astype(str).str.strip() == "").sum())
    checks.append({"check": "rows_missing_study_code", "value": miss_study, "status": "pass" if miss_study == 0 else "warning"})
    miss_src = int((df["source_file"].astype(str).str.strip() == "").sum())
    checks.append({"check": "rows_missing_source_file", "value": miss_src, "status": "pass" if miss_src == 0 else "warning"})
    provenance = ["study_code", "source_file", "source_sheet", "source_row"]
    dup = int(df.duplicated(provenance, keep=False).sum())
    checks.append({"check": "duplicate_provenance_rows", "value": dup, "status": "pass" if dup == 0 else "review"})
    return pd.DataFrame(checks)


def feature_coverage(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    rows = []
    for col in df.columns:
        nonmissing = int(df[col].astype(str).str.strip().ne("").sum())
        rows.append({"feature": col, "non_missing_n": nonmissing, "coverage": nonmissing / n if n else 0})
    return pd.DataFrame(rows)


def export_excel(master, output_path, inventory, duplicates, harmonizer_audit, validation, coverage):
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        master.to_excel(writer, sheet_name="Data", index=False)
        pd.DataFrame({
            "item": ["observations", "studies", "variables", "method", "provenance"],
            "value": [len(master), master["study_code"].replace("", pd.NA).nunique(), len(master.columns),
                      "Concept-based harmonisation with study-specific mappings.",
                      "study_code + source_file + source_sheet + source_row"]
        }).to_excel(writer, sheet_name="README", index=False)
        coverage.to_excel(writer, sheet_name="Feature_Coverage", index=False)
        validation.to_excel(writer, sheet_name="Validation", index=False)
        harmonizer_audit.to_excel(writer, sheet_name="Harmonization_Audit", index=False)
        inventory.to_excel(writer, sheet_name="Source_Inventory", index=False)
        duplicates.to_excel(writer, sheet_name="Duplicate_Files", index=False)
        code_rows = []
        for code, meaning in FOOD_CHOICE_CODES.items(): code_rows.append(["food_choice_code", "ALL", code, meaning])
        for code, meaning in GENDER_CODES.items(): code_rows.append(["gender_code", "ALL", code, meaning])
        for code, meaning in UNIT_TYPE_CODES.items(): code_rows.append(["unit_type_code", "ALL", code, meaning])
        for code, meaning in COUNTRY_CODES.items(): code_rows.append(["country_code", "ALL", code, meaning])
        pd.DataFrame(code_rows, columns=["feature", "study", "code", "meaning"]).to_excel(writer, sheet_name="Code_Definitions", index=False)


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--base-master", type=Path, default=None)
    p.add_argument("--output-dir", type=Path, default=Path("./outputs"))
    p.add_argument("--convert-sav", action="store_true")
    p.add_argument("--convert-xls", action="store_true")
    p.add_argument("--convert-rds", action="store_true")
    p.add_argument("--skip-excel", action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    root = args.root.resolve()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    inventory = discover_files(root)
    inventory.to_csv(out / "source_inventory.csv", index=False)
    duplicates = duplicate_report(inventory)
    duplicates.to_csv(out / "duplicate_files.csv", index=False)

    if args.convert_sav:
        convert_sav_tree(root, out / "_converted_sav").to_csv(out / "sav_conversion_summary.csv", index=False)
    if args.convert_xls:
        convert_xls_tree(root, out / "_converted_xls").to_csv(out / "xls_conversion_summary.csv", index=False)
    if args.convert_rds:
        convert_rds_tree(root, out / "_converted_rds").to_csv(out / "rds_conversion_summary.csv", index=False)

    base = read_base_master(args.base_master, CANONICAL_COLUMNS)
    additions, audit = run_harmonizers(root, CANONICAL_COLUMNS)
    master = pd.concat([base, additions], ignore_index=True)
    master = align_to_schema(master, CANONICAL_COLUMNS)

    validation = validate_master(master)
    coverage = feature_coverage(master)

    master_csv = out / "food_master_harmonised.csv"
    master.to_csv(master_csv, index=False)
    audit.to_csv(out / "harmonization_audit.csv", index=False)
    validation.to_csv(out / "validation_report.csv", index=False)
    coverage.to_csv(out / "feature_coverage.csv", index=False)

    if not args.skip_excel:
        export_excel(master, out / "food_master_harmonised.xlsx", inventory, duplicates, audit, validation, coverage)

    LOGGER.info("Rows: %s", f"{len(master):,}")
    LOGGER.info("Studies: %s", master["study_code"].replace("", pd.NA).nunique())
    LOGGER.info("CSV: %s", master_csv)


if __name__ == "__main__":
    main()
