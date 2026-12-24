import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import ImportBatch, ReviewItem
from .services import process_csv_upload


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
        return JsonResponse(
            {"error": "The import failed. No partial import was saved."},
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