import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface DashboardMetric {
  key: string;
  label: string;
  value: number;
}

export interface DashboardActivity {
  id: string;
  kind: string;
  summary: string;
  occurred_at: string;
}

export interface DashboardSummary {
  date_from: string;
  date_to: string;
  metrics: DashboardMetric[];
  activity: DashboardActivity[];
}

export interface InstituteSettings {
  name: string;
  address: string;
  phone: string | null;
  email: string | null;
  website: string | null;
  updated_at: string | null;
}

export interface AuditLogEntry {
  id: string;
  actor_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  summary: string;
  occurred_at: string;
}

@Injectable({ providedIn: 'root' })
export class ManagementService {
  private readonly http = inject(HttpClient);
  private readonly api = '/api/v1';

  getDashboard(dateFrom: string, dateTo: string): Observable<DashboardSummary> {
    const params = new HttpParams()
      .set('date_from', dateFrom)
      .set('date_to', dateTo);
    return this.http.get<DashboardSummary>(`${this.api}/dashboard/summary`, { params });
  }

  getInstituteSettings(): Observable<InstituteSettings> {
    return this.http.get<InstituteSettings>(`${this.api}/settings/institute`);
  }

  updateInstituteSettings(
    payload: Omit<InstituteSettings, 'updated_at'>,
  ): Observable<InstituteSettings> {
    return this.http.put<InstituteSettings>(
      `${this.api}/settings/institute`,
      payload,
    );
  }

  getAuditLog(): Observable<AuditLogEntry[]> {
    return this.http.get<AuditLogEntry[]>(`${this.api}/audit`, {
      params: new HttpParams().set('limit', 50),
    });
  }
}
