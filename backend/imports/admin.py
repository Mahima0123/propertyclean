from django.contrib import admin
from .models import (
    ImportBatch,
    SourceRecord,
    ReviewItem
)

# Register your models here.
admin.site.register(ImportBatch)
admin.site.register(SourceRecord)
admin.site.register(ReviewItem)