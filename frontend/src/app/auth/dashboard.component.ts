import { DatePipe } from '@angular/common';
import { ChangeDetectorRef, Component, inject, OnInit } from '@angular/core';
import { AuthService } from './auth.service';
import { DashboardSummary, ManagementService } from './management.service';

@Component({
  selector: 'cr-dashboard',
  imports: [DatePipe],
  template: `
    <section class="dashboard">
      <header class="page-heading">
        <div>
          <p class="eyebrow">MANAGEMENT PORTAL</p>
          <h1>Overview</h1>
          <p class="welcome">Welcome, {{ userEmail }}.</p>
        </div>
        <form class="date-filter" (submit)="reload($event)">
          <label>
            From
            <input type="date" [value]="dateFrom" (change)="setDate('from', $event)" />
          </label>
          <label>
            To
            <input type="date" [value]="dateTo" (change)="setDate('to', $event)" />
          </label>
          <button type="submit" [disabled]="loading">Apply</button>
        </form>
      </header>

      @if (dateError) {
        <p class="message error" role="alert">{{ dateError }}</p>
      }
      @if (loading) {
        <p class="message" role="status">Loading dashboard data…</p>
      } @else if (errorMessage) {
        <div class="state error-state" role="alert">
          <strong>Dashboard data is unavailable.</strong>
          <p>{{ errorMessage }}</p>
          <button type="button" (click)="load()">Try again</button>
        </div>
      } @else if (summary; as data) {
        <section class="metric-grid" aria-label="Dashboard metrics">
          @for (metric of data.metrics; track metric.key) {
            <article class="metric-card">
              <span>{{ metric.label }}</span>
              <strong>{{ metric.value }}</strong>
              <small>For available institute records</small>
            </article>
          } @empty {
            <div class="state">
              <strong>No dashboard metrics are available for this role yet.</strong>
              <p>Only data you are permitted to view will appear here.</p>
            </div>
          }
        </section>

        <section class="activity-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">INSTITUTE UPDATES</p>
              <h2>Recent activity</h2>
            </div>
            <span>{{ data.date_from }} – {{ data.date_to }}</span>
          </div>
          @if (data.activity.length === 0) {
            <p class="empty-state">No activity was recorded for this date range.</p>
          } @else {
            <ol class="activity-list">
              @for (entry of data.activity; track entry.id) {
                <li>
                  <span class="activity-mark" aria-hidden="true"></span>
                  <div>
                    <strong>{{ entry.summary }}</strong>
                    <small>{{ entry.kind === 'audit' ? 'Management activity' : 'Enquiry' }}</small>
                  </div>
                  <time [attr.datetime]="entry.occurred_at">
                    {{ entry.occurred_at | date: 'medium' }}
                  </time>
                </li>
              }
            </ol>
          }
        </section>
      }
    </section>
  `,
  styles: `
    :host { display: block; }
    .dashboard { max-width: 76rem; margin: 0 auto; }
    .page-heading, .panel-heading { display: flex; align-items: flex-end; justify-content: space-between; gap: 1.5rem; }
    h1 { margin: .25rem 0; color: #142d4e; font-size: clamp(1.8rem, 3vw, 2.4rem); }
    h2 { margin: .3rem 0 0; color: #142d4e; font-size: 1.25rem; }
    p { line-height: 1.5; }
    .welcome { margin: .4rem 0 0; color: #526179; }
    .eyebrow { margin: 0; color: #1d5b9e; font-size: .75rem; font-weight: 750; letter-spacing: .12em; }
    .date-filter { display: flex; align-items: flex-end; gap: .6rem; }
    label { display: grid; gap: .3rem; color: #526179; font-size: .8rem; font-weight: 650; }
    input { min-height: 2.6rem; padding: .4rem .55rem; border: 1px solid #cbd6e3; border-radius: .45rem; color: #263b56; background: #fff; }
    button { min-height: 2.6rem; padding: .5rem .9rem; border: 0; border-radius: .45rem; color: #fff; background: #174f87; font-weight: 700; cursor: pointer; }
    button:disabled { opacity: .6; cursor: wait; }
    .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 1rem; margin-top: 2rem; }
    .metric-card, .state, .activity-panel { border: 1px solid #dfe7f0; border-radius: .75rem; background: #fff; box-shadow: 0 4px 16px #17314b0a; }
    .metric-card { display: grid; gap: .7rem; min-height: 8.6rem; padding: 1.15rem; }
    .metric-card span { color: #526179; font-size: .9rem; font-weight: 650; }
    .metric-card strong { color: #142d4e; font-size: 2rem; }
    .metric-card small, .activity-list small { color: #68778c; }
    .state { grid-column: 1 / -1; padding: 1.25rem; color: #34445c; }
    .activity-panel { margin-top: 1.3rem; padding: 1.35rem; }
    .panel-heading { align-items: center; padding-bottom: 1rem; border-bottom: 1px solid #edf1f5; }
    .panel-heading > span { color: #68778c; font-size: .85rem; }
    .activity-list { display: grid; gap: 0; margin: 0; padding: 0; list-style: none; }
    .activity-list li { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: .8rem; padding: 1rem 0; border-bottom: 1px solid #edf1f5; }
    .activity-list li:last-child { border-bottom: 0; }
    .activity-list li div { display: grid; gap: .3rem; }
    .activity-list strong { color: #263b56; font-size: .92rem; }
    .activity-list time { color: #68778c; font-size: .8rem; }
    .activity-mark { width: .55rem; height: .55rem; border-radius: 50%; background: #e8a43a; }
    .empty-state, .message { color: #526179; }
    .error, .error-state { color: #a32626; }
    .error-state button { margin-top: .3rem; background: #a32626; }
    @media (max-width: 720px) {
      .page-heading { align-items: stretch; flex-direction: column; }
      .date-filter { flex-wrap: wrap; }
      .date-filter label { flex: 1 1 8rem; }
      .activity-list li { grid-template-columns: auto 1fr; }
      .activity-list time { grid-column: 2; }
      .panel-heading { align-items: flex-start; flex-direction: column; }
    }
  `,
})
export class DashboardComponent implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly management = inject(ManagementService);
  private readonly cdr = inject(ChangeDetectorRef);

  summary: DashboardSummary | null = null;
  loading = true;
  errorMessage = '';
  dateError = '';
  dateFrom = this.monthStart();
  dateTo = this.today();

  get userEmail(): string {
    return this.auth.currentUser?.email ?? 'there';
  }

  ngOnInit(): void {
    this.load();
  }

  setDate(field: 'from' | 'to', event: Event): void {
    const value = (event.currentTarget as HTMLInputElement).value;
    if (field === 'from') {
      this.dateFrom = value;
    } else {
      this.dateTo = value;
    }
  }

  reload(event: Event): void {
    event.preventDefault();
    if (!this.dateFrom || !this.dateTo || this.dateFrom > this.dateTo) {
      this.dateError = 'Choose a valid date range.';
      return;
    }
    this.dateError = '';
    this.load();
  }

  load(): void {
    this.loading = true;
    this.errorMessage = '';
    this.management.getDashboard(this.dateFrom, this.dateTo).subscribe({
      next: (summary) => {
        this.summary = summary;
        this.loading = false;
        this.cdr.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Check your connection and try again.';
        this.loading = false;
        this.cdr.markForCheck();
      },
    });
  }

  private today(): string {
    return new Date().toISOString().slice(0, 10);
  }

  private monthStart(): string {
    const today = new Date();
    const month = String(today.getMonth() + 1).padStart(2, '0');
    return `${today.getFullYear()}-${month}-01`;
  }
}
