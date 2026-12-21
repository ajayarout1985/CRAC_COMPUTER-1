import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './auth/auth.guards';
import { AppShellComponent } from './auth/app-shell.component';
import { AuditLogComponent } from './auth/audit-log.component';
import { DashboardComponent } from './auth/dashboard.component';
import { ForbiddenComponent } from './auth/forbidden.component';
import { InstituteSettingsComponent } from './auth/institute-settings.component';
import { LoginComponent } from './auth/login.component';
import { UserManagementComponent } from './auth/user-management.component';
import { AboutComponent } from './public-site/about.component';
import { AdmissionsComponent } from './public-site/admissions.component';
import { CertificateVerificationComponent } from './public-site/certificate-verification.component';
import { ContactComponent } from './public-site/contact.component';
import { CourseDetailComponent } from './public-site/course-detail.component';
import { CoursesComponent } from './public-site/courses.component';
import { HomeComponent } from './public-site/home.component';
import { InternshipsComponent } from './public-site/internships.component';
import { PrivacyComponent } from './public-site/privacy.component';
import { PublicShellComponent } from './public-site/public-shell.component';
import { StudentManagementComponent } from './auth/student-management.component';
import { TermsComponent } from './public-site/terms.component';

export const routes: Routes = [
  {
    path: '',
    component: PublicShellComponent,
    children: [
      { path: '', pathMatch: 'full', component: HomeComponent },
      { path: 'about', component: AboutComponent },
      { path: 'courses/:slug', component: CourseDetailComponent },
      { path: 'courses', component: CoursesComponent },
      { path: 'internships', component: InternshipsComponent },
      { path: 'admissions', component: AdmissionsComponent },
      { path: 'contact', component: ContactComponent },
      { path: 'login', component: LoginComponent },
      { path: 'verify-certificate', component: CertificateVerificationComponent },
      { path: 'privacy', component: PrivacyComponent },
      { path: 'terms', component: TermsComponent },
    ],
  },
  { path: 'forbidden', component: ForbiddenComponent },
  {
    path: 'app',
    component: AppShellComponent,
    canActivate: [authGuard],
    children: [
      { path: '', component: DashboardComponent },
      {
        path: 'settings',
        component: InstituteSettingsComponent,
        canActivate: [roleGuard],
        data: { roles: ['super_admin', 'admin'] },
      },
      {
        path: 'audit',
        component: AuditLogComponent,
        canActivate: [roleGuard],
        data: { roles: ['super_admin', 'admin'] },
      },
      {
        path: 'users',
        component: UserManagementComponent,
        canActivate: [roleGuard],
        data: { roles: ['super_admin'] },
      },
      {
        path: 'students',
        component: StudentManagementComponent,
        canActivate: [roleGuard],
        data: { roles: ['super_admin', 'admin'] },
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
