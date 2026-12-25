#!/usr/bin/env python3
"""Importador opcional para planilhas CSV oficiais da TACO (NEPA/UNICAMP) ou TBCA.
Normaliza valores para o formato backend/data/taco_br.json com validação nutricional estrita.
Uso: python3 scripts/import-taco.py caminho/para/taco.csv backend/data/taco_extra.json
"""
import csv
import json
import sys
from pathlib import Path


def parse_num(raw: str) -> float:
    cleaned = (raw or "").strip().replace(",", ".")
    if not cleaned or cleaned.lower() in {"na", "tr", "*", "-"}:
        return 0.0
    try:
        val = float(cleaned)
        return max(0.0, val)
    except ValueError:
        return 0.0


def main() -> int:
    if len(sys.argv) < 3:
        print("Uso: python3 scripts/import-taco.py <input.csv> <output.json>")
        return 1
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    items = []
    with src.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=1):
            name = (row.get("name") or row.get("Descrição dos alimentos") or "").strip()
            if not name:
                continue
            kcal = parse_num(row.get("kcal") or row.get("Energia (kcal)") or "")
            if kcal > 950:
                continue
            items.append({
                "external_id": f"TACO-CSV-{idx:04d}",
                "source": "taco",
                "name": name[:160],
                "brand": None,
                "category": (row.get("category") or row.get("Categoria") or "TACO")[:80],
                "base_unit": "g",
                "kcal": round(kcal, 2),
                "protein": round(min(100.0, parse_num(row.get("protein") or row.get("Proteína (g)") or "")), 2),
                "carbs": round(min(100.0, parse_num(row.get("carbs") or row.get("Carboidrato (g)") or "")), 2),
                "fat": round(min(100.0, parse_num(row.get("fat") or row.get("Lipídeos (g)") or "")), 2),
                "fiber": round(min(100.0, parse_num(row.get("fiber") or row.get("Fibra Alimentar (g)") or "")), 2),
                "sodium": round(min(40000.0, parse_num(row.get("sodium") or row.get("Sódio (mg)") or "")), 2),
                "popularity": 50,
                "servings": [{"label": "100 g", "amount": 100, "is_default": True}],
            })
    dst.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exportados {len(items)} alimentos normalizados para {dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
