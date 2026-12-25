import re
from collections import Counter, defaultdict
from datetime import datetime

import pandas as pd
from django.db import transaction
from django.utils import timezone

from .models import ImportBatch, SourceRecord, ReviewItem


REQUIRED_COLUMNS = {
    "address", "city", "state", "source", "list_price"
}

NUMERIC_COLUMNS = {
    "beds", "baths", "sqft", "year_built", "lot_sqft",
    "list_price", "arv_estimate", "repair_estimate",
    "rent_estimate_monthly", "days_listed",
}


def clean_text(value):
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def normalize_location(value):
    value = clean_text(value).lower()
    value = re.sub(r"[^a-z0-9 ]", "", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_number(value):
    value = clean_text(value)
    if not value:
        return None

    value = value.replace("$", "").replace(",", "")
    try:
        number = float(value)
        if number.is_integer():
            return int(number)
        return number
    except ValueError:
        return None


def parse_date(value):
    value = clean_text(value)
    if not value:
        return None

    parsed = pd.to_datetime(value, format="mixed", errors="coerce")
    if pd.isna(parsed):
        return None

    return parsed.strftime("%Y-%m-%d")


def json_safe(value):
    if value is None or pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def analyze_row(raw):
    normalized = {
        key: clean_text(value)
        for key, value in raw.items()
    }

    # Standardize safe text formatting.
    normalized["address"] = clean_text(raw.get("address"))
    normalized["city"] = clean_text(raw.get("city")).title()
    normalized["state"] = clean_text(raw.get("state")).upper()
    
    zip_raw = clean_text(raw.get("zip"))
    zip_digits = re.sub(r"\D", "", zip_raw)

    if len(zip_digits) == 5:
        normalized["zip"] = zip_digits
    elif len(zip_digits) == 9:
        normalized["zip"] = f"{zip_digits[:5]}-{zip_digits[5:]}"
    else:
        normalized["zip"] = zip_raw

    # Parse numeric fields without inventing missing values.
    for column in NUMERIC_COLUMNS:
        if column in raw:
            normalized[column] = parse_number(raw[column])

    # Standardize recognizable dates.
    if "listed_date" in raw:
        normalized["listed_date"] = parse_date(raw["listed_date"])

    flags = []

    if not normalized.get("zip"):
        flags.append("missing_zip")
    elif not re.fullmatch(r"\d{5}(-\d{4})?", normalized["zip"]):
        flags.append("invalid_zip")

    for column in ("beds", "baths", "sqft"):
        if normalized.get(column) is None:
            flags.append(f"missing_{column}")

    price = normalized.get("list_price")
    if price is not None and (price < 10000 or price > 5000000):
        flags.append("suspicious_price")

    sqft = normalized.get("sqft")
    if sqft is not None and (sqft < 200 or sqft > 20000):
        flags.append("suspicious_sqft")

    if not normalized.get("address"):
        flags.append("missing_address")

    if not normalized.get("city") or not normalized.get("state"):
        flags.append("missing_location")

    # Keep the source identifier separate from our own database ID.
    record_id = clean_text(raw.get("record_id"))
    incoming_id = clean_text(raw.get("id"))
    source_name = clean_text(raw.get("source"))

    return normalized, flags, record_id, incoming_id, source_name


def process_csv_upload(uploaded_file):
    try:
        frame = pd.read_csv(uploaded_file, dtype=str).fillna("")
    except Exception as exc:
        raise ValueError(f"Could not read CSV: {exc}") from exc

    if frame.empty:
        raise ValueError("The uploaded CSV contains no data rows.")

    missing_columns = REQUIRED_COLUMNS - set(frame.columns)
    if missing_columns:
        raise ValueError(
            "Missing required columns: " + ", ".join(sorted(missing_columns))
        )

    if len(frame) > 10000:
        raise ValueError("The maximum supported upload is 10,000 rows.")

    analyzed_rows = []
    duplicate_groups = defaultdict(list)

    for raw in frame.to_dict(orient="records"):
        normalized, flags, record_id, incoming_id, source_name = analyze_row(raw)
        # Final ZIP normalization before persistence.
        zip_raw = clean_text(raw.get("zip"))
        zip_digits = re.sub(r"\D", "", zip_raw)

        if len(zip_digits) == 9:
            normalized["zip"] = f"{zip_digits[:5]}-{zip_digits[5:]}"
        elif len(zip_digits) == 5:
            normalized["zip"] = zip_digits

        if normalized.get("zip") and re.fullmatch(r"\d{5}(-\d{4})?", normalized["zip"]):
            flags = [f for f in flags if f != "invalid_zip"]

        # Address + city + state is a candidate matching key.
        # Incoming IDs are not trusted as unique property identifiers.
        location_key = (
            normalize_location(normalized.get("address")),
            normalize_location(normalized.get("city")),
            normalize_location(normalized.get("state")),
        )

        if all(location_key):
            duplicate_groups[location_key].append(len(analyzed_rows))

        analyzed_rows.append({
            "raw": {key: clean_text(value) for key, value in raw.items()},
            "normalized": normalized,
            "flags": flags,
            "record_id": record_id,
            "incoming_id": incoming_id,
            "source_name": source_name,
        })

    # Flag every row in a repeated normalized-location group.
    for indexes in duplicate_groups.values():
        if len(indexes) > 1:
            for index in indexes:
                analyzed_rows[index]["flags"].append("possible_duplicate")

    before_counts = Counter()
    after_counts = Counter()

    for row in analyzed_rows:
        for flag in row["flags"]:
            before_counts[flag] += 1
            after_counts[flag] += 1

    # Formatting issues are corrected in normalized_data; original values
    # remain untouched in raw_data. Other issues stay visible for review.
    summary = {
        "total_rows": len(analyzed_rows),
        "problem_counts_before": dict(before_counts),
        "problem_counts_after": dict(after_counts),
        "duplicate_groups": sum(
            1 for indexes in duplicate_groups.values() if len(indexes) > 1
        ),
        "auto_normalizations": [
            "trimmed whitespace",
            "standardized city and state casing",
            "standardized numeric and currency formatting",
            "parsed recognizable dates",
        ],
    }

    with transaction.atomic():
        batch = ImportBatch.objects.create(
            file_name=uploaded_file.name,
            status=ImportBatch.Status.PROCESSING,
            total_rows=len(analyzed_rows),
        )

        source_records = [
            SourceRecord(
                batch=batch,
                record_id=row["record_id"],
                incoming_id=row["incoming_id"],
                source_name=row["source_name"],
                raw_data=row["raw"],
                normalized_data=row["normalized"],
                issue_flags=row["flags"],
                status=(
                    SourceRecord.Status.NEEDS_REVIEW
                    if row["flags"]
                    else SourceRecord.Status.NEW
                ),
            )
            for row in analyzed_rows
        ]

        SourceRecord.objects.bulk_create(source_records)

        review_items = []
        for record in SourceRecord.objects.filter(batch=batch):
            for flag in record.issue_flags:
                review_items.append(
                    ReviewItem(
                        source_record=record,
                        issue_type=flag,
                        description=flag.replace("_", " ").capitalize(),
                    )
                )

        ReviewItem.objects.bulk_create(review_items)

        batch.summary = summary
        batch.status = ImportBatch.Status.COMPLETED
        batch.completed_at = timezone.now()
        batch.save(update_fields=["summary", "status", "completed_at"])

    return batch