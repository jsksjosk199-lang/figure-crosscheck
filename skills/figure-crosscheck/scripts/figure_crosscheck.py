#!/usr/bin/env python3
"""Cross-check marked Markdown figures against named rows in local CSVs."""

import argparse
import csv
import json
import re
import sys
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path

IDENTIFIER = r"[a-z][a-z0-9_-]{0,63}"
NUMBER = r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
MARKER = re.compile(rf"<!--\s*figure:({IDENTIFIER})\s*-->")
DISPLAY = re.compile(rf"(?:^|[^\w.,+\-])({NUMBER})(%)?\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
REQUIRED = {"id", "csv", "key_column", "key", "value_column"}
OPTIONAL = {"display", "tolerance"}


def decimal(value):
    if not isinstance(value, str) or len(value) > 60 or not re.fullmatch(NUMBER, value):
        raise ValueError(f"expected an ordinary decimal, got {value!r}")
    return Decimal(value.replace(",", ""))


def safe_csv(root, name):
    if not isinstance(name, str) or not name or any(part in {"", ".", ".."} for part in name.split("/")):
        raise ValueError(f"invalid relative CSV path {name!r}")
    if "\\" in name or ":" in name:
        raise ValueError(f"invalid relative CSV path {name!r}")
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"CSV path must refer to a file within the root: {name!r}")
    return path


def load_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        fields = next(reader, [])
        if not fields or not all(fields) or len(fields) != len(set(fields)):
            raise ValueError(f"{path.name}: expected unique nonempty CSV headers")
        rows = []
        while True:
            line = reader.line_num + 1
            row = next(reader, None)
            if row is None:
                break
            if not row:
                continue
            if len(row) != len(fields):
                raise ValueError(f"{path.name}:{line} has {len(row)} fields, expected {len(fields)}")
            rows.append((line, dict(zip(fields, row))))
        return set(fields), rows


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def load_map(path):
    payload = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(payload, dict) or set(payload) != {"figures"}:
        raise ValueError("map needs one 'figures' field")
    rows = payload["figures"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("figures must be a nonempty array")
    mapping = {}
    for row in rows:
        if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | OPTIONAL:
            raise ValueError(f"invalid figure entry: {row!r}")
        if any(not isinstance(row[key], str) or not row[key] for key in REQUIRED):
            raise ValueError(f"nonempty string fields required for entry: {row!r}")
        figure_id = row["id"]
        if not re.fullmatch(IDENTIFIER, figure_id) or figure_id in mapping:
            raise ValueError(f"invalid or duplicate figure ID {figure_id!r}")
        if row.get("display", "decimal") not in ("decimal", "percent"):
            raise ValueError(f"{figure_id}: display must be decimal or percent")
        if decimal(row.get("tolerance", "0")) < 0:
            raise ValueError(f"{figure_id}: tolerance must be nonnegative")
        mapping[figure_id] = row
    return mapping


def locations(path):
    fence = None
    for line, text in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        token = FENCE.match(text)
        if fence:
            if token and token[1][0] == fence[0] and len(token[1]) >= len(fence) and not token[2].strip():
                fence = None
            continue
        if token:
            if token[1][0] != "`" or "`" not in token[2]:
                fence = token[1]
            continue
        for marker in MARKER.finditer(text):
            shown = DISPLAY.search(text[:marker.start()])
            yield line, marker[1], shown


def resolve_source(root, row, tables):
    path = safe_csv(root, row["csv"])
    if path not in tables:
        tables[path] = load_rows(path)
    fields, records = tables[path]
    key_column = row["key_column"]
    value_column = row["value_column"]
    if not {key_column, value_column} <= fields:
        raise ValueError(f"{row['csv']}: key or value column is absent")
    matches = [(line, record[value_column]) for line, record in records if record[key_column] == row["key"]]
    if len(matches) != 1:
        raise ValueError(f"{row['csv']}: key {row['key']!r} matched {len(matches)} rows")
    line, value = matches[0]
    location = f"{row['csv']}:{line} ({value_column})"
    try:
        return location, decimal(value)
    except ValueError as exc:
        raise ValueError(f"{location}: {exc}") from exc


def compare(root, article, config):
    mapping = load_map(config)
    reports = []
    seen = set()
    tables = {}
    for line, figure_id, shown in locations(article):
        seen.add(figure_id)
        result = {"id": figure_id, "line": line, "status": "failed"}
        reports.append(result)
        row = mapping.get(figure_id)
        if row is None:
            result["detail"] = "figure ID is missing from the map"
            continue
        if shown is None:
            result["detail"] = "place a plain numeric literal immediately before the marker"
            continue
        result["shown"] = shown[1] + (shown[2] or "")
        percent = row.get("display", "decimal") == "percent"
        if percent != bool(shown[2]):
            result["detail"] = "display unit is inconsistent with the map"
            continue
        try:
            location, value = resolve_source(root, row, tables)
            with localcontext() as context:
                context.prec = 128
                expected = value * 100 if percent else value
                delta = decimal(shown[1]) - expected
            tolerance = decimal(row.get("tolerance", "0"))
        except (OSError, ValueError, csv.Error, DecimalException) as exc:
            result["detail"] = str(exc)
            continue
        result.update(source=location, expected=str(expected) + ("%" if percent else ""), delta=str(delta))
        if delta.copy_abs() <= tolerance:
            result["status"] = "passed"
        else:
            result["detail"] = f"absolute difference exceeds {tolerance}"
    for figure_id in mapping.keys() - seen:
        reports.append({"id": figure_id, "line": None, "status": "failed", "detail": "figure has no marker"})
    reports.sort(key=lambda item: (item["line"] is None, item["line"] or 0, item["id"]))
    return reports


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("article", type=Path)
    parser.add_argument("figure_map", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="root for CSV paths")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("CSV root must be a directory")
        reports = compare(root, args.article, args.figure_map)
    except (ValueError, OSError) as exc:
        print(f"figure-crosscheck: {exc}", file=sys.stderr)
        return 2
    passed = all(item["status"] == "passed" for item in reports)
    if args.format == "json":
        print(json.dumps({"passed": passed, "figures": reports}, ensure_ascii=False, indent=2))
    else:
        for item in reports:
            line = item["line"] or "-"
            detail = item.get("detail", f"matches {item.get('expected')}")
            witness = f" [{item['source']}]" if "source" in item else ""
            shown = f" {item['shown']}" if "shown" in item else ""
            print(f"{line}: {item['status']} {item['id']}{shown} | {detail}{witness}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
