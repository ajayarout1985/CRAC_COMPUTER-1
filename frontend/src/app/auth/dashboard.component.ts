import { AsyncPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AuthService } from './auth.service';

@Component({
  selector: 'cr-dashboard',
  imports: [AsyncPipe],
  template: `
    @if (auth.user$ | async; as user) {
      <section>
        <p class="eyebrow">MANAGEMENT PORTAL</p>
        <h1>Welcome</h1>
        <p>Signed in as {{ user.email }} with the {{ user.role }} role.</p>
        <p class="note">Institute activity and records will appear here as modules are added.</p>
      </section>
    }
  `,
  styles: `
    :host { display: block; }
    h1 { margin: 0.4rem 0; color: #142d4e; }
    p { line-height: 1.5; }
    .eyebrow { color: #1d5b9e; font-size: 0.8rem; font-weight: 700; letter-spacing: 0.1em; }
    .note { margin-top: 1.5rem; color: #526179; }
  `,
})
export class DashboardComponent {
  protected readonly auth = inject(AuthService);
}
