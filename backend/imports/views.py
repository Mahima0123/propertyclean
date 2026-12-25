import json
from django.utils import timezone
import csv

from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import (
    ImportBatch,
    ReviewItem,
    SourceRecord,
)
from .services import process_csv_upload
import logging

logger = logging.getLogger(__name__)

@csrf_exempt
@require_http_methods(["POST"])
def upload_csv(request):
    uploaded_file = request.FILES.get("file")

    if not uploaded_file:
        return JsonResponse(
            {"error": "Please upload a CSV file using the 'file' field."},
            status=400,
        )

    if not uploaded_file.name.lower().endswith(".csv"):
        return JsonResponse({"error": "Only CSV files are supported."}, status=400)

    if uploaded_file.size > 10 * 1024 * 1024:
        return JsonResponse({"error": "Maximum upload size is 10 MB."}, status=400)

    try:
        batch = process_csv_upload(uploaded_file)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        logger.exception("PROPERTYTRUST CSV IMPORT FAILED")
        return JsonResponse(
            {"error": "The import failed. Check backend logs for details."},
            status=500,
        )

    return JsonResponse({
        "message": "CSV imported successfully.",
        "batch_id": batch.id,
        "file_name": batch.file_name,
        "total_rows": batch.total_rows,
        "summary": batch.summary,
    }, status=201)


@require_http_methods(["GET"])
def batch_detail(request, batch_id):
    try:
        batch = ImportBatch.objects.get(pk=batch_id)
    except ImportBatch.DoesNotExist:
        return JsonResponse({"error": "Import batch not found."}, status=404)

    return JsonResponse({
        "id": batch.id,
        "file_name": batch.file_name,
        "status": batch.status,
        "total_rows": batch.total_rows,
        "summary": batch.summary,
        "created_at": batch.created_at.isoformat(),
    })


@require_http_methods(["GET"])
def review_queue(request):
    items = ReviewItem.objects.filter(
        status=ReviewItem.Status.PENDING
    ).select_related("source_record").order_by("created_at")

    results = []
    for item in items[:500]:
        record = item.source_record
        results.append({
            "id": item.id,
            "record_id": record.record_id,
            "issue_type": item.issue_type,
            "description": item.description,
            "raw_data": record.raw_data,
            "normalized_data": record.normalized_data,
        })

    return JsonResponse({"count": len(results), "results": results})

@csrf_exempt
@require_http_methods(["POST"])
def resolve_review_item(request, item_id):
    try:
        item = ReviewItem.objects.select_related(
            "source_record"
        ).get(pk=item_id)
    except ReviewItem.DoesNotExist:
        return JsonResponse({"error": "Review item not found."}, status=404)

    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    action = data.get("action")
    if action not in ("approve", "reject", "edit"):
        return JsonResponse(
            {"error": "Action must be approve, reject, or edit."},
            status=400,
        )

    if item.status != ReviewItem.Status.PENDING:
        return JsonResponse(
            {"error": "This review item has already been resolved."},
            status=409,
        )

    record = item.source_record

    if action == "edit":
        field_name = data.get("field")
        value = data.get("value")

        if not field_name or field_name not in record.normalized_data:
            return JsonResponse(
                {"error": "Provide a valid field and value."},
                status=400,
            )

        record.normalized_data[field_name] = value
        record.save(update_fields=["normalized_data"])

        item.field_name = field_name
        item.resolution = {"action": "edit", "field": field_name, "value": value}
        item.status = ReviewItem.Status.EDITED

    elif action == "approve":
        item.resolution = {"action": "approve"}
        item.status = ReviewItem.Status.APPROVED

    else:
        item.resolution = {"action": "reject"}
        item.status = ReviewItem.Status.REJECTED

    item.resolved_at = timezone.now()
    item.save()

    return JsonResponse({
        "message": "Review decision saved.",
        "review_item_id": item.id,
        "status": item.status,
        "resolution": item.resolution,
    })

@require_http_methods(["GET"])
def export_batch(request, batch_id):
    try:
        batch = ImportBatch.objects.get(pk=batch_id)
    except ImportBatch.DoesNotExist:
        return JsonResponse({"error": "Import batch not found."}, status=404)

    records = SourceRecord.objects.filter(batch=batch).order_by("id")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="propertytrust-batch-{batch_id}.csv"'
    )

    writer = csv.writer(response)

    standard_fields = [
        "record_id",
        "incoming_id",
        "source_name",
        "review_status",
        "issue_flags",
    ]

    data_fields = []
    for record in records:
        for field in record.normalized_data:
            if field not in data_fields and field not in standard_fields:
                data_fields.append(field)

    headers = standard_fields + data_fields
    writer.writerow(headers)

    for record in records:
        row = [
            record.record_id,
            record.incoming_id,
            record.source_name,
            record.status,
            json.dumps(record.issue_flags),
        ]

        row.extend(
            record.normalized_data.get(field, "")
            for field in data_fields
        )

        writer.writerow(row)

    return response