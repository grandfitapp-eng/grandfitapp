#!/usr/bin/env python3
"""Constrói o catálogo nutricional brasileiro completo do GrandFit:
1. Preserva os 106 alimentos TACO curados com medidas caseiras ricas.
2. Mescla todos os 597 alimentos oficiais da TACO 4ª Edição (NEPA/UNICAMP).
3. Coleta e valida rigorosamente produtos populares brasileiros (EAN 789/790) do Open Food Facts.

Uso: python3 scripts/build_br_catalog.py
"""
from __future__ import annotations

import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TACO_PATH = ROOT / "backend" / "data" / "taco_br.json"
OFF_PATH = ROOT / "backend" / "data" / "off_br_popular.json"
TACO_RAW_URL = "https://raw.githubusercontent.com/marcelosanto/tabela_taco/main/TACO.json"

UA = "GrandFit-CatalogBuilder/1.0 (+https://grandfit.app)"


def norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    clean = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", clean).strip()


def parse_num(val) -> float:
    if val is None or isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return max(0.0, float(val))
    s = str(val).strip().replace(",", ".")
    if not s or s.lower() in {"na", "tr", "*", "-", "null"}:
        return 0.0
    try:
        return max(0.0, float(s))
    except ValueError:
        return 0.0


def clean_taco_name(desc: str) -> str:
    # "Arroz, integral, cozido" -> "Arroz integral cozido"
    parts = [p.strip() for p in desc.split(",") if p.strip()]
    if not parts:
        return desc.strip()
    joined = " ".join(parts)
    return re.sub(r"\s+", " ", joined)[:160]


def infer_taco_servings(name: str, category: str) -> tuple[str, list[dict]]:
    low = norm(name)
    cat = norm(category)
    if any(w in cat for w in ("bebidas", "leite")) and not any(
        w in low for w in ("queijo", "iogurte", "manteiga", "requeijao", "creme", "po")
    ):
        return "ml", [
            {"label": "1 copo (200 ml)", "amount": 200, "is_default": True},
            {"label": "100 ml", "amount": 100, "is_default": False},
        ]
    if "oleo" in low or "azeite" in low or "manteiga" in low or "margarina" in low:
        return "g", [
            {"label": "1 colher de sopa (12 g)", "amount": 12, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    if "pao" in low or "bolo" in low or "queijo" in low:
        return "g", [
            {"label": "1 fatia / porção (40 g)", "amount": 40, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    if "frutas" in cat:
        return "g", [
            {"label": "1 unidade / porção (100 g)", "amount": 100, "is_default": True},
            {"label": "150 g", "amount": 150, "is_default": False},
        ]
    if "leguminosas" in cat and "cozid" in low:
        return "g", [
            {"label": "1 concha média (120 g)", "amount": 120, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    if "carnes" in cat or "pescados" in cat:
        return "g", [
            {"label": "1 filé / porção (120 g)", "amount": 120, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    if "ovos" in cat:
        return "g", [
            {"label": "1 unidade (50 g)", "amount": 50, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    if "biscoito" in low or "bolacha" in low or "chocolate" in low or "castanha" in low or "amendoim" in low:
        return "g", [
            {"label": "1 porção (30 g)", "amount": 30, "is_default": True},
            {"label": "100 g", "amount": 100, "is_default": False},
        ]
    return "g", [
        {"label": "100 g", "amount": 100, "is_default": True},
        {"label": "1 colher de sopa (25 g)", "amount": 25, "is_default": False},
    ]


def fetch_json(url: str, timeout: int = 18):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_taco_full() -> tuple[list[dict], set[str]]:
    existing = json.loads(TACO_PATH.read_text(encoding="utf-8"))
    # Keep ONLY original curated TACO entries (exclude any prior full-import runs if re-run)
    curated = [item for item in existing if not str(item.get("external_id", "")).startswith("TACO4-")]
    seen_names = {norm(item["name"]) for item in curated}
    seen_barcodes = {item["barcode"] for item in curated if item.get("barcode")}

    raw_taco = fetch_json(TACO_RAW_URL, timeout=20)
    added = 0
    for row in raw_taco:
        desc = str(row.get("description") or "").strip()
        if not desc:
            continue
        clean_name = clean_taco_name(desc)
        key = norm(clean_name)
        if not key or key in seen_names:
            continue

        kcal = round(parse_num(row.get("energy_kcal")), 2)
        prot = round(min(100.0, parse_num(row.get("protein_g"))), 2)
        carbs = round(min(100.0, parse_num(row.get("carbohydrate_g"))), 2)
        fat = round(min(100.0, parse_num(row.get("lipid_g"))), 2)
        fiber = round(min(100.0, parse_num(row.get("fiber_g"))), 2)
        sodium = round(min(40000.0, parse_num(row.get("sodium_mg"))), 2)

        if kcal <= 0.0 and prot == 0.0 and carbs == 0.0 and fat == 0.0:
            continue
        if kcal > 950.0:
            continue

        cat = str(row.get("category") or "TACO").strip()[:80]
        base_unit, servings = infer_taco_servings(clean_name, cat)
        taco_id = int(row.get("id") or added + 1)

        curated.append({
            "external_id": f"TACO4-{taco_id:04d}",
            "source": "taco",
            "name": clean_name,
            "brand": None,
            "barcode": None,
            "category": cat,
            "base_unit": base_unit,
            "kcal": kcal,
            "protein": prot,
            "carbs": carbs,
            "fat": fat,
            "fiber": fiber,
            "sodium": sodium,
            "popularity": 55,
            "servings": servings,
        })
        seen_names.add(key)
        added += 1

    print(f"TACO consolidado: {len(curated)} alimentos ({added} adicionados da TACO 4ª Edição).")
    return curated, seen_barcodes


def build_off_br(seen_barcodes: set[str]) -> list[dict]:
    items: list[dict] = []
    seen_ext: set[str] = set()

    # Fetch pages of popular Brazilian products sorted by scan count + targeted BR brands
    queries = [
        {"countries_tags_en": "brazil", "sort_by": "unique_scans_n", "page_size": 100, "page": p}
        for p in range(1, 9)
    ] + [
        {"countries_tags_en": "brazil", "brands_tags": brand, "sort_by": "unique_scans_n", "page_size": 40, "page": 1}
        for brand in [
            "nestle", "italac", "piracanjuba", "sadia", "perdigao", "yoki",
            "bauducco", "camil", "danone", "vigor", "tirolez", "wickbold",
            "pullman", "quaker", "growth-supplements", "integralmedica",
            "catupiry", "aurora", "seara", "toddy", "nescau", "guarana-antarctica",
        ]
    ]

    fields = "code,product_name,product_name_pt,brands,categories,serving_size,serving_quantity,nutriments,lang,unique_scans_n"

    for q in queries:
        params = dict(q)
        params["fields"] = fields
        url = "https://world.openfoodfacts.org/api/v2/search?" + urllib.parse.urlencode(params)
        data = None
        for attempt in range(3):
            try:
                data = fetch_json(url, timeout=18)
                break
            except Exception as exc:
                if attempt == 2:
                    print(f"  aviso OFF ({q}): {exc}")
                else:
                    time.sleep(1.0 * (attempt + 1))
        if not data:
            continue

        for prod in data.get("products") or []:
            code = re.sub(r"\D", "", str(prod.get("code") or ""))
            # Strictly Brazilian GS1 prefixes 789 / 790 (8..14 digits)
            if not (8 <= len(code) <= 14) or not (code.startswith("789") or code.startswith("790")):
                continue
            if code in seen_barcodes or code in seen_ext:
                continue

            name = str(prod.get("product_name_pt") or prod.get("product_name") or "").strip()
            name = re.sub(r"\s+", " ", name)
            if len(name) < 3 or len(name) > 150:
                continue

            nut = prod.get("nutriments") or {}
            kcal = parse_num(nut.get("energy-kcal_100g"))
            if kcal <= 0.0:
                kj = parse_num(nut.get("energy-kj_100g") or nut.get("energy_100g"))
                if kj > 0.0:
                    kcal = kj / 4.184
            prot = parse_num(nut.get("proteins_100g"))
            carbs = parse_num(nut.get("carbohydrates_100g"))
            fat = parse_num(nut.get("fat_100g"))
            fiber = parse_num(nut.get("fiber_100g"))
            sodium_g = parse_num(nut.get("sodium_100g"))
            if sodium_g == 0.0:
                salt_g = parse_num(nut.get("salt_100g"))
                sodium_g = salt_g * 0.4
            sodium_mg = sodium_g * 1000.0

            # Strict nutritional sanity guardrails (matching Postgres CHECK constraints)
            if kcal <= 0.0 or kcal > 940.0:
                continue
            if prot > 100.0 or carbs > 100.0 or fat > 100.0 or fiber > 100.0 or sodium_mg > 40000.0:
                continue
            if prot + carbs + fat > 108.0:
                continue
            macro_kcal = prot * 4.0 + carbs * 4.0 + fat * 9.0
            if macro_kcal > 10.0 and (kcal > macro_kcal * 1.9 + 80.0 or kcal < macro_kcal * 0.45 - 60.0):
                continue

            brand_raw = str(prod.get("brands") or "").split(",")[0].strip()
            brand = brand_raw[:95] if brand_raw else None
            cat_raw = str(prod.get("categories") or "Supermercado BR").split(",")[0].strip()
            category = (cat_raw[:75] or "Supermercado BR")

            serving_str = str(prod.get("serving_size") or "").strip()
            serving_qty = parse_num(prod.get("serving_quantity"))
            base_unit = "ml" if re.search(r"\bml\b", serving_str.lower()) else "g"

            servings = []
            if 5.0 <= serving_qty <= 1000.0:
                lbl = serving_str[:55] if serving_str else f"1 porção ({int(round(serving_qty))} {base_unit})"
                servings.append({"label": lbl, "amount": round(serving_qty, 1), "is_default": True})
                if abs(serving_qty - 100.0) > 1.0:
                    servings.append({"label": f"100 {base_unit}", "amount": 100, "is_default": False})
            else:
                servings.append({"label": f"100 {base_unit}", "amount": 100, "is_default": True})

            scans = int(parse_num(prod.get("unique_scans_n")))
            popularity = min(92, max(40, 42 + min(50, scans)))

            items.append({
                "external_id": f"OFF-BR-{code}",
                "source": "openfoodfacts",
                "name": name,
                "brand": brand,
                "barcode": code,
                "category": category,
                "base_unit": base_unit,
                "kcal": round(kcal, 2),
                "protein": round(prot, 2),
                "carbs": round(carbs, 2),
                "fat": round(fat, 2),
                "fiber": round(fiber, 2),
                "sodium": round(sodium_mg, 2),
                "popularity": popularity,
                "servings": servings,
            })
            seen_barcodes.add(code)
            seen_ext.add(code)

        time.sleep(0.25)

    items.sort(key=lambda x: (-x["popularity"], x["name"]))
    print(f"Open Food Facts BR validados (EAN 789/790): {len(items)} produtos.")
    return items


def main() -> int:
    taco_all, seen_barcodes = build_taco_full()
    off_items = build_off_br(seen_barcodes)

    TACO_PATH.write_text(json.dumps(taco_all, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OFF_PATH.write_text(json.dumps(off_items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"TOTAL NO CATÁLOGO BR: {len(taco_all) + len(off_items)} alimentos prontos!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
