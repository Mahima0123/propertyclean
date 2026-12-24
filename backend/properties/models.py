import uuid

from django.db import models


class Property(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=2, blank=True)
    zip_code = models.CharField(max_length=10, blank=True)

    property_type = models.CharField(max_length=100, blank=True)
    beds = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    baths = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    sqft = models.PositiveIntegerField(null=True, blank=True)
    year_built = models.PositiveIntegerField(null=True, blank=True)
    lot_sqft = models.PositiveIntegerField(null=True, blank=True)

    list_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    arv_estimate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    repair_estimate = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    rent_estimate_monthly = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    days_listed = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=50, blank=True)

    normalized_address = models.CharField(max_length=255, blank=True, db_index=True)
    normalized_city = models.CharField(max_length=100, blank=True, db_index=True)

    quality_score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.address}, {self.city}, {self.state}"