import { ChangeDetectorRef, Component, inject, OnInit } from '@angular/core';
import { AuthService } from './auth.service';
import { AuthUser } from './auth.types';

@Component({
  selector: 'cr-user-management',
  template: `
    <section>
      <p class="eyebrow">ACCESS CONTROL</p>
      <h1>User accounts</h1>
      <p>Account list available to super administrators.</p>

      @if (loading) {
        <p role="status">Loading accounts…</p>
      } @else if (errorMessage) {
        <p role="alert" class="error">{{ errorMessage }}</p>
      } @else if (users.length === 0) {
        <p><strong>No data found.</strong> No accounts found.</p>
      } @else {
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Email</th><th>Role</th><th>Status</th></tr>
            </thead>
            <tbody>
              @for (user of users; track user.id) {
                <tr>
                  <td>{{ user.email }}</td>
                  <td>{{ user.role }}</td>
                  <td>{{ user.is_active ? 'Active' : 'Inactive' }}</td>
                </tr>
              }
            </tbody>
          </table>
        </div>
      }
    </section>
  `,
  styles: `
    h1 { margin: 0.4rem 0; color: #142d4e; }
    .eyebrow { color: #1d5b9e; font-size: 0.8rem; font-weight: 700; letter-spacing: 0.1em; }
    .error { color: #a32626; }
    .table-wrap { overflow-x: auto; margin-top: 1.5rem; }
    table { width: 100%; border-collapse: collapse; background: #fff; }
    th, td { padding: 0.8rem; border-bottom: 1px solid #dce4ef; text-align: left; }
    th { color: #33435b; background: #eef3f8; }
  `,
})
export class UserManagementComponent implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly cdr = inject(ChangeDetectorRef);

  users: AuthUser[] = [];
  loading = true;
  errorMessage = '';

  ngOnInit(): void {
    this.auth.listUsers().subscribe({
      next: (users) => {
        this.users = users;
        this.loading = false;
        this.cdr.markForCheck();
      },
      error: () => {
        this.errorMessage = 'Unable to load user accounts.';
        this.loading = false;
        this.cdr.markForCheck();
      },
    });
  }
}
