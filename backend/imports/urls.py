from django.urls import path

from .views import upload_csv, batch_detail, review_queue

urlpatterns = [
    path("upload/", upload_csv, name="upload-csv"),
    path("batches/<int:batch_id>/", batch_detail, name="batch-detail"),
    path("review/", review_queue, name="review-queue"),
]