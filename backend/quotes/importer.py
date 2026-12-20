"""
CSV import of past quotations. One row per BOQ line; rows are grouped by `reference`.

Required columns: reference, project_name, building_type, location, area_sqm, floors,
                  quality_tier, quote_year, category, amount
Optional columns: client, notes, total_cost, item, description, unit, quantity, rate

If a reference already exists it is updated (its BOQ lines are replaced).
A quotation with any bad row is skipped as a whole and reported in `problems`.
"""
import csv
import io
from decimal import Decimal, InvalidOperation

from django.db import transaction

from .models import BuildingType, Category, PastQuotation, QuotationItem

REQUIRED = ["reference", "project_name", "building_type", "location", "area_sqm",
            "floors", "quality_tier", "quote_year", "category", "amount"]


class CSVFormatError(ValueError):
    """The file as a whole is wrong (for example, missing columns)."""


def _text(row, key):
    return (row.get(key) or "").strip()


def _number(row, key, row_no, required=False):
    raw = _text(row, key).replace(",", "")
    if not raw:
        if required:
            raise ValueError(f"'{key}' is empty")
        return None
    try:
        return Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"'{key}' value '{raw}' is not a number")


def import_quotations_csv(file_obj):
    raw = file_obj.read()
    text = raw.decode("utf-8-sig") if isinstance(raw, bytes) else raw
    reader = csv.DictReader(io.StringIO(text))
    headers = [(h or "").strip().lower() for h in (reader.fieldnames or [])]
    missing = [c for c in REQUIRED if c not in headers]
    if missing:
        raise CSVFormatError("Missing column(s): " + ", ".join(missing))
    reader.fieldnames = headers

    quotes = {}     # reference -> {"header": {...}, "items": [...], "total": Decimal|None}
    problems = []   # messages about skipped rows / quotations
    bad_refs = set()

    for row_no, row in enumerate(reader, start=2):
        row = {k: v for k, v in row.items() if k}
        if not any(_text(row, k) for k in headers):
            continue  # blank line
        ref = _text(row, "reference")
        try:
            if not ref:
                raise ValueError("reference is empty")
            building_type = _text(row, "building_type").lower()
            if building_type not in BuildingType.values:
                raise ValueError(f"building_type '{building_type}' is not one of: "
                                 + ", ".join(BuildingType.values))
            category = _text(row, "category").lower()
            if category not in Category.values:
                raise ValueError(f"category '{category}' is not one of: "
                                 + ", ".join(Category.values))
            quality = int(_text(row, "quality_tier") or 0)
            if quality not in (1, 2, 3, 4):
                raise ValueError("quality_tier must be 1, 2, 3 or 4")
            floors = int(_text(row, "floors") or 1)
            quote_year = int(_text(row, "quote_year"))
            area = _number(row, "area_sqm", row_no, required=True)
            amount = _number(row, "amount", row_no, required=True)
            total = _number(row, "total_cost", row_no)
            quantity = _number(row, "quantity", row_no)
            rate = _number(row, "rate", row_no)
        except ValueError as exc:
            problems.append(f"{ref or 'no reference'} (row {row_no}): {exc}")
            if ref:
                bad_refs.add(ref)
            continue

        q = quotes.setdefault(ref, {"header": None, "items": [], "total": None})
        if q["header"] is None:  # the first row of a quotation holds its header details
            q["header"] = {
                "project_name": _text(row, "project_name"),
                "client": _text(row, "client"),
                "building_type": building_type,
                "location": _text(row, "location"),
                "area_sqm": area,
                "floors": floors,
                "quality_tier": quality,
                "quote_year": quote_year,
                "notes": _text(row, "notes"),
            }
        if q["total"] is None:
            q["total"] = total
        q["items"].append({
            "category": category,
            "item": _text(row, "item"),
            "description": _text(row, "description"),
            "unit": _text(row, "unit"),
            "quantity": quantity,
            "rate": rate,
            "amount": amount,
            "sort_order": len(q["items"]),
        })

    created = updated = 0
    with transaction.atomic():
        for ref, q in quotes.items():
            if ref in bad_refs:
                problems.append(f"{ref}: skipped because of the errors above")
                continue
            total = q["total"] if q["total"] is not None else sum(i["amount"] for i in q["items"])
            obj, is_new = PastQuotation.objects.update_or_create(
                reference=ref, defaults={**q["header"], "total_cost": total})
            obj.items.all().delete()
            QuotationItem.objects.bulk_create([QuotationItem(quotation=obj, **i) for i in q["items"]])
            if is_new:
                created += 1
            else:
                updated += 1

    return {"created": created, "updated": updated, "problems": problems}
