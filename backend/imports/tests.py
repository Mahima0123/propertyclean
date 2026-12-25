
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from .models import ImportBatch, SourceRecord, ReviewItem
from .services import (
    analyze_row,
    clean_text,
    normalize_location,
    parse_number,
    parse_date,
    process_csv_upload,
)


class NormalizationTests(TestCase):
    def test_clean_text_trims_whitespace(self):
        self.assertEqual(clean_text("  Main Street  "), "Main Street")

    def test_normalize_location_ignores_case_and_punctuation(self):
        self.assertEqual(
            normalize_location("  123 Main St., "),
            "123 main st",
        )

    def test_parse_number_handles_currency(self):
        self.assertEqual(parse_number("$147,000"), 147000)

    def test_parse_number_returns_none_for_invalid_value(self):
        self.assertIsNone(parse_number("not a number"))

    def test_parse_date_normalizes_recognizable_date(self):
        self.assertEqual(parse_date("2024-01-15"), "2024-01-15")

    def test_analyze_row_flags_missing_fields(self):
        raw = {
            "address": "123 Main St",
            "city": "Fort Worth",
            "state": "TX",
            "source": "Test Source",
            "list_price": "150000",
            "zip": "",
            "beds": "",
            "baths": "",
            "sqft": "",
        }

        normalized, flags, record_id, incoming_id, source_name = analyze_row(raw)

        self.assertIn("missing_zip", flags)
        self.assertIn("missing_beds", flags)
        self.assertIn("missing_baths", flags)
        self.assertIn("missing_sqft", flags)
        self.assertEqual(source_name, "Test Source")


class CsvImportTests(TestCase):
    def make_csv(self, rows):
        header = (
            "address,city,state,source,list_price,zip,"
            "beds,baths,sqft,id,record_id\n"
        )
        content = header + rows

        return SimpleUploadedFile(
            "test-properties.csv",
            content.encode("utf-8"),
            content_type="text/csv",
        )

    def test_import_creates_batch_and_source_record(self):
        uploaded_file = self.make_csv(
            "123 Main St,Fort Worth,TX,Partner Feed,250000,"
            "76102,3,2,1500,P001,R001\n"
        )

        batch = process_csv_upload(uploaded_file)

        self.assertEqual(batch.status, ImportBatch.Status.COMPLETED)
        self.assertEqual(batch.total_rows, 1)
        self.assertEqual(batch.source_records.count(), 1)

        record = batch.source_records.first()
        self.assertEqual(record.record_id, "R001")
        self.assertEqual(record.incoming_id, "P001")
        self.assertEqual(record.source_name, "Partner Feed")
        self.assertEqual(record.normalized_data["list_price"], 250000)
        self.assertEqual(record.status, SourceRecord.Status.NEW)

    def test_import_preserves_raw_data(self):
        uploaded_file = self.make_csv(
            "123 Main St,Fort Worth,TX,Partner Feed,"
            "250000,76102,3,2,1500,P001,R001\n"
        )

        batch = process_csv_upload(uploaded_file)
        record = batch.source_records.first()

        self.assertEqual(record.raw_data["address"], "123 Main St")
        self.assertEqual(record.raw_data["list_price"], "250000")
        self.assertEqual(record.normalized_data["list_price"], 250000)
        
    def test_duplicate_matching_uses_address_city_and_state(self):
        uploaded_file = self.make_csv(
            "123 Main St,Fort Worth,TX,Source A,250000,"
            "76102,3,2,1500,P001,R001\n"
            "123 MAIN ST,Fort Worth,TX,Source B,255000,"
            "76103,3,2,1500,P002,R002\n"
            "456 Oak Ave,Fort Worth,TX,Source C,300000,"
            "76102,4,2,1800,P001,R003\n"
        )

        batch = process_csv_upload(uploaded_file)
        records = list(batch.source_records.order_by("id"))

        self.assertEqual(len(records), 3)

        self.assertIn("possible_duplicate", records[0].issue_flags)
        self.assertIn("possible_duplicate", records[1].issue_flags)
        self.assertNotIn("possible_duplicate", records[2].issue_flags)

        self.assertEqual(batch.summary["duplicate_groups"], 1)

    def test_incoming_ids_do_not_determine_duplicate_matching(self):
        uploaded_file = self.make_csv(
            "123 Main St,Fort Worth,TX,Source A,250000,"
            "76102,3,2,1500,SAME-ID,R001\n"
            "456 Oak Ave,Fort Worth,TX,Source B,300000,"
            "76102,4,2,1800,SAME-ID,R002\n"
        )

        batch = process_csv_upload(uploaded_file)

        records = list(batch.source_records.order_by("id"))

        self.assertNotIn("possible_duplicate", records[0].issue_flags)
        self.assertNotIn("possible_duplicate", records[1].issue_flags)
        self.assertEqual(batch.summary["duplicate_groups"], 0)

    def test_flagged_records_create_pending_review_items(self):
        uploaded_file = self.make_csv(
            "123 Main St,Fort Worth,TX,Partner Feed,1200,"
            "76102,3,2,1500,P001,R001\n"
        )

        batch = process_csv_upload(uploaded_file)
        record = batch.source_records.first()

        self.assertEqual(record.status, SourceRecord.Status.NEEDS_REVIEW)
        self.assertTrue(record.issue_flags)

        review_items = ReviewItem.objects.filter(source_record=record)

        self.assertGreater(review_items.count(), 0)
        self.assertTrue(
            all(
                item.status == ReviewItem.Status.PENDING
                for item in review_items
            )
        )

    def test_import_rejects_missing_required_columns(self):
        uploaded_file = SimpleUploadedFile(
            "invalid.csv",
            b"address,city,state\n123 Main St,Fort Worth,TX\n",
            content_type="text/csv",
        )

        with self.assertRaisesMessage(ValueError, "Missing required columns"):
            process_csv_upload(uploaded_file)

    def test_import_rejects_empty_csv(self):
        uploaded_file = SimpleUploadedFile(
            "empty.csv",
            b"",
            content_type="text/csv",
        )

        with self.assertRaises(ValueError):
            process_csv_upload(uploaded_file)
