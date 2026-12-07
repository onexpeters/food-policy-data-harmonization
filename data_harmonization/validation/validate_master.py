"""Check workbook/CSV schema, counts and provenance; not a raw-source reproduction test."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from food_harmonization_pipeline import CANONICAL_COLUMNS


def normalized(value):
    return '' if value is None else str(value).strip()


def inspect_rows(rows):
    it = iter(rows)
    header = [normalized(x) for x in next(it, ())]
    if header != CANONICAL_COLUMNS:
        raise ValueError('Column names/order differ from the recovered canonical schema')
    indices = [header.index(x) for x in ('study_code', 'source_file', 'source_sheet', 'source_row')]
    counts, keys, missing = Counter(), set(), Counter()
    n = duplicates = 0
    for row in it:
        if len(row) != len(header):
            raise ValueError(f'Unexpected row width at data row {n+1}')
        key = tuple(normalized(row[i]) for i in indices)
        n += 1
        counts[key[0]] += 1
        for name, val in zip(('study_code', 'source_file', 'source_sheet', 'source_row'), key):
            if not val:
                missing[name] += 1
        if key in keys:
            duplicates += 1
        keys.add(key)
    return dict(rows=n, studies=len([x for x in counts if x]), columns=len(header),
                study_counts=dict(sorted(counts.items())), missing_provenance=dict(missing),
                duplicate_provenance_after_first=duplicates)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--manifest', type=Path, default=Path(__file__).with_name('reference_manifest.json'))
    a = p.parse_args()
    expected = json.loads(a.manifest.read_text())
    if a.input.suffix.lower() == '.xlsx':
        from openpyxl import load_workbook
        wb = load_workbook(a.input, read_only=True, data_only=True)
        try:
            result = inspect_rows(wb['Data'].iter_rows(values_only=True))
        finally:
            wb.close()
    else:
        with a.input.open(newline='', encoding='utf-8-sig') as f:
            result = inspect_rows(csv.reader(f))
    result['count_match'] = all(result[k] == expected['expected_'+k] for k in ('rows','studies','columns'))
    print(json.dumps(result, indent=2))
    return 0 if result['count_match'] and not any(result['missing_provenance'].get(k, 0) for k in ('study_code','source_file','source_row')) else 1


if __name__ == '__main__':
    raise SystemExit(main())
