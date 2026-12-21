import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { AuthService } from './auth.service';
import { DashboardComponent } from './dashboard.component';
import { DashboardSummary, ManagementService } from './management.service';

describe('DashboardComponent', () => {
  let summaryResponse: DashboardSummary;

  beforeEach(() => {
    summaryResponse = {
      date_from: '2026-12-01',
      date_to: '2026-12-21',
      metrics: [],
      activity: [],
    };
    TestBed.configureTestingModule({
      imports: [DashboardComponent],
      providers: [
        {
          provide: AuthService,
          useValue: { currentUser: { email: 'admin@example.org', role: 'admin' } },
        },
        {
          provide: ManagementService,
          useValue: {
            getDashboard: () => of(summaryResponse),
          },
        },
      ],
    });
  });

  it('renders metrics and activity returned by the dashboard API', () => {
    summaryResponse = {
      ...summaryResponse,
      metrics: [{ key: 'active_courses', label: 'Active courses', value: 3 }],
      activity: [
        {
          id: 'event-1',
          kind: 'enquiry',
          summary: 'New enquiry received',
          occurred_at: '2026-12-21T12:00:00Z',
        },
      ],
    };
    const fixture = TestBed.createComponent(DashboardComponent);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('Active courses');
    expect(content).toContain('3');
    expect(content).toContain('New enquiry received');
  });

  it('shows an explicit empty state rather than invented metrics', () => {
    const fixture = TestBed.createComponent(DashboardComponent);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelectorAll('.metric-card')).toHaveLength(0);
    expect(element.textContent).toContain('No dashboard metrics are available');
    expect(element.textContent).toContain('No activity was recorded');
  });
});
