
import { Component, OnInit, NgZone } from '@angular/core';

interface ReviewItem {
  id: number;
  record_id: string;
  issue_type: string;
  description: string;
  raw_data: Record<string, any>;
  normalized_data: Record<string, any>;
}

interface ImportSummary {
  total_rows: number;
  problem_counts_before: Record<string, number>;
  problem_counts_after: Record<string, number>;
  duplicate_groups: number;
  auto_normalizations: string[];
}

@Component({
  selector: 'app-root',
  standalone: true,
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App implements OnInit {
  private readonly api = 'https://propertytrust-api.onrender.com/api';

  selectedFile: File | null = null;
  loading = false;
  exporting = false;
  error = '';
  success = '';

  batchId: number | null = null;
  summary: ImportSummary | null = null;

  reviews: ReviewItem[] = [];
  reviewCount = 0;

  constructor(private readonly zone: NgZone) {}

  ngOnInit(): void {
    void this.loadReviews();
  }

  get issueEntries(): [string, number][] {
    return Object.entries(
      this.summary?.problem_counts_after ?? {}
    ).sort((a, b) => b[1] - a[1]);
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    this.selectedFile = input.files?.[0] ?? null;
    this.error = '';
    this.success = '';
  }

  async uploadFile(): Promise<void> {
    if (!this.selectedFile) {
      this.error = 'Please select a CSV file first.';
      return;
    }

    this.loading = true;
    this.error = '';
    this.success = '';

    const formData = new FormData();
    formData.append('file', this.selectedFile);

    try {
      const response = await fetch(`${this.api}/imports/upload/`, {
        method: 'POST',
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Upload failed.');
      }

      this.zone.run(() => {
        this.batchId = data.batch_id;
        this.summary = data.summary;
        this.success = `Successfully imported ${data.total_rows} records.`;
        this.selectedFile = null;
      });

      await this.loadReviews();
    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Upload failed.';
      });
    } finally {
      this.zone.run(() => {
        this.loading = false;
      });
    }
  }

  async loadReviews(): Promise<void> {
    try {
      const response = await fetch(`${this.api}/imports/review/`);

      if (!response.ok) {
        throw new Error('Could not load review queue.');
      }

      const data = await response.json();

      this.zone.run(() => {
        this.reviews = data.results ?? [];
        this.reviewCount = data.count ?? 0;
      });

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error
          ? err.message
          : 'Could not load reviews.';
      });
    }
  }

  async resolveReview(
    item: ReviewItem,
    action: 'approve' | 'reject'
  ): Promise<void> {
    this.error = '';
    this.success = '';

    try {
      const response = await fetch(
        `${this.api}/imports/review/${item.id}/resolve/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Could not save decision.');
      }

      this.zone.run(() => {
        this.success = `Review ${item.record_id}: ${action} saved.`;
      });

      await this.loadReviews();

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Decision failed.';
      });
    }
  }

  async editReview(item: ReviewItem): Promise<void> {
    const field = window.prompt(
      'Which field would you like to edit?',
      'zip'
    );

    if (!field) return;

    if (!(field in item.normalized_data)) {
      this.error = 'That field does not exist in this record.';
      return;
    }

    const currentValue = item.normalized_data[field] ?? '';
    const value = window.prompt(
      `Enter the corrected value for ${field}:`,
      String(currentValue)
    );

    if (value === null) return;

    this.error = '';
    this.success = '';

    try {
      const response = await fetch(
        `${this.api}/imports/review/${item.id}/resolve/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            action: 'edit',
            field,
            value
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Could not save edit.');
      }

      this.zone.run(() => {
        this.success = `Updated ${field} for ${item.record_id}.`;
      });

      await this.loadReviews();

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Edit failed.';
      });
    }
  }

  async exportCsv(): Promise<void> {
    if (!this.batchId) return;

    this.exporting = true;
    this.error = '';

    try {
      const response = await fetch(
        `${this.api}/imports/batches/${this.batchId}/export/`
      );

      if (!response.ok) {
        throw new Error('CSV export failed.');
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');

      link.href = url;
      link.download = `propertytrust-batch-${this.batchId}.csv`;
      link.click();

      URL.revokeObjectURL(url);

      this.zone.run(() => {
        this.success = 'Your CSV export is ready.';
      });

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Export failed.';
      });
    } finally {
      this.zone.run(() => {
        this.exporting = false;
      });
    }
  }

  formatJson(value: unknown): string {
    return JSON.stringify(value, null, 2);
  }

  formatIssue(value: string): string {
    return value.replaceAll('_', ' ');
  }
}
