import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './auth/auth.guards';
import { AppShellComponent } from './auth/app-shell.component';
import { DashboardComponent } from './auth/dashboard.component';
import { ForbiddenComponent } from './auth/forbidden.component';
import { LoginComponent } from './auth/login.component';
import { UserManagementComponent } from './auth/user-management.component';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'app' },
  { path: 'login', component: LoginComponent },
  { path: 'forbidden', component: ForbiddenComponent },
  {
    path: 'app',
    component: AppShellComponent,
    canActivate: [authGuard],
    children: [
      { path: '', component: DashboardComponent },
      {
        path: 'users',
        component: UserManagementComponent,
        canActivate: [roleGuard],
        data: { roles: ['super_admin'] },
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
