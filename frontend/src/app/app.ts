import {
  Component,
  OnInit,
  NgZone,
  ChangeDetectorRef,
  Inject,
  PLATFORM_ID
} from '@angular/core';
import { isPlatformBrowser } from '@angular/common';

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
  private readonly isBrowser: boolean;

  selectedFile: File | null = null;
  loading = false;
  exporting = false;
  error = '';
  success = '';

  batchId: number | null = null;
  summary: ImportSummary | null = null;

  reviews: ReviewItem[] = [];
  reviewCount = 0;

  constructor(
    private readonly zone: NgZone,
    private readonly cdr: ChangeDetectorRef,
    @Inject(PLATFORM_ID) platformId: Object
  ) {
    this.isBrowser = isPlatformBrowser(platformId);
  }

  ngOnInit(): void {
    if (!this.isBrowser) return;

    const savedBatchId = localStorage.getItem('propertytrust_batch_id');

    if (savedBatchId) {
      const parsedId = Number(savedBatchId);

      if (Number.isFinite(parsedId) && parsedId > 0) {
        this.batchId = parsedId;
      }
    }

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

      if (!data.batch_id) {
        throw new Error('Upload succeeded but no batch ID was returned.');
      }

      this.zone.run(() => {
        this.batchId = Number(data.batch_id);
        this.summary = data.summary;
        this.success = `Successfully imported ${data.total_rows} records.`;
        this.selectedFile = null;

        if (this.isBrowser) {
          localStorage.setItem(
            'propertytrust_batch_id',
            String(this.batchId)
          );
        }

        this.cdr.detectChanges();
      });

      await this.loadReviews();

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Upload failed.';
        this.cdr.detectChanges();
      });
    } finally {
      this.zone.run(() => {
        this.loading = false;
        this.cdr.detectChanges();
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
        this.reviewCount = data.count ?? this.reviews.length;
        this.cdr.detectChanges();
      });

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error
          ? err.message
          : 'Could not load reviews.';
        this.cdr.detectChanges();
      });
    }
  }

  async resolveReview(
    item: ReviewItem,
    action: 'approve' | 'reject'
  ): Promise<void> {
    this.error = '';
    this.success = '';
    this.cdr.detectChanges();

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

      // Remove the resolved item immediately after the server confirms it.
      this.zone.run(() => {
        this.reviews = this.reviews.filter(
          review => review.id !== item.id
        );

        this.reviewCount = Math.max(0, this.reviewCount - 1);
        this.success = `Review ${item.record_id}: ${action} saved.`;

        this.cdr.detectChanges();
      });

      // Synchronize the queue with the latest server data.
      await this.loadReviews();

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error
          ? err.message
          : 'Decision failed.';
        this.cdr.detectChanges();
      });
    }
  }

  async editReview(item: ReviewItem): Promise<void> {
    if (!this.isBrowser) return;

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
        this.cdr.detectChanges();
      });

      await this.loadReviews();

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Edit failed.';
        this.cdr.detectChanges();
      });
    }
  }

  async exportCsv(): Promise<void> {
    if (!this.batchId) {
      this.error = 'Please upload a CSV before exporting.';
      return;
    }

    if (!this.isBrowser) return;

    this.exporting = true;
    this.error = '';
    this.success = '';

    try {
      const response = await fetch(
        `${this.api}/imports/batches/${this.batchId}/export/`
      );

      if (!response.ok) {
        throw new Error('CSV export failed. Please try uploading the file again.');
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');

      link.href = url;
      link.download = `propertytrust-batch-${this.batchId}.csv`;

      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      URL.revokeObjectURL(url);

      this.zone.run(() => {
        this.success = 'Your CSV export is ready.';
        this.cdr.detectChanges();
      });

    } catch (err) {
      this.zone.run(() => {
        this.error = err instanceof Error ? err.message : 'Export failed.';
        this.cdr.detectChanges();
      });
    } finally {
      this.zone.run(() => {
        this.exporting = false;
        this.cdr.detectChanges();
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