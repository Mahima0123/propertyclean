from django.urls import path

from .views import (
    upload_csv,
    batch_detail,
    review_queue,
    resolve_review_item,
    export_batch,
)

urlpatterns = [
    path("upload/", upload_csv, name="upload-csv"),
    path("batches/<int:batch_id>/", batch_detail, name="batch-detail"),
    path("review/", review_queue, name="review-queue"),
    path("review/<int:item_id>/resolve/", resolve_review_item, name="resolve-review-item"),
    path("batches/<int:batch_id>/export/", export_batch, name="export-batch"),
]