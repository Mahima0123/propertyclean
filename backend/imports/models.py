from django.db import models
from properties.models import Property


class ImportBatch(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    file_name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED,
    )
    total_rows = models.PositiveIntegerField(default=0)
    summary = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.file_name} ({self.status})"


class SourceRecord(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        MATCHED = "matched", "Matched"
        NEEDS_REVIEW = "needs_review", "Needs Review"
        REJECTED = "rejected", "Rejected"

    batch = models.ForeignKey(
        ImportBatch,
        on_delete=models.CASCADE,
        related_name="source_records",
    )
    property = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_records",
    )

    record_id = models.CharField(max_length=100, blank=True)
    incoming_id = models.CharField(max_length=100, blank=True)
    source_name = models.CharField(max_length=100, blank=True)

    raw_data = models.JSONField(default=dict)
    normalized_data = models.JSONField(default=dict)
    issue_flags = models.JSONField(default=list, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.record_id or f"Source record {self.pk}"


class ReviewItem(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        EDITED = "edited", "Edited"

    source_record = models.ForeignKey(
        SourceRecord,
        on_delete=models.CASCADE,
        related_name="review_items",
    )
    issue_type = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    proposed_value = models.JSONField(null=True, blank=True)
    resolution = models.JSONField(null=True, blank=True)

    field_name = models.CharField(max_length=100, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.issue_type} - {self.status}"