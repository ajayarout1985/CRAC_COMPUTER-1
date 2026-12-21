import { Component, inject, OnInit } from '@angular/core';
import { AuthService } from '../auth/auth.service';
import { AuthUser, UserRole } from '../auth/auth.types';
import { StudentProfileRead, StudentProfileCreate, StudentProfileUpdate } from '../auth/auth.types';
import { Observable, of } from 'rxjs';
import { map, catchError } from 'rxjs/operators';
import { StudentService } from './student-management.service';

@Component({
  selector: 'cr-student-management',
  template: `
    <section>
      <p class="eyebrow">STUDENT MANAGEMENT</p>
      <h1>Student Accounts</h1>
      <p>Manage student profiles and enrolments.</p>

      @if (loading) {
        <p role="status">Loading students…</p>
      } @else if (errorMessage) {
        <p role="alert" class="error">{{ errorMessage }}</p>
      } @else {
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Admission #</th><th>Name</th><th>Phone</th><th>Status</th><th>Actions</th></tr>
            </thead>
            <tbody>
              @for (student of students; track student.id) {
                <tr>
                  <td>{{ student.admission_number }}</td>
                  <td>{{ student.full_name }}</td>
                  <td>{{ student.phone }}</td>
                  <td>{{ student.status }}</td>
                  <td>
                    <button class="action-btn" (click)="viewStudent(student.id)">View</button>
                    @if (canManageUsers(user.role)) {
                      <button class="action-btn" (click)="editStudent(student.id)">Edit</button>
                    }
                  </td>
                </tr>
              }
              @empty {
                <tr><td colspan="5" class="empty-state">No students found.</td></tr>
              }
            </tbody>
          </table>
        </div>

        <!-- Student form modal -->
        @if (showForm) {
          <div class="form-modal">
            <h2>{{ isEditing ? 'Edit Student' : 'Add Student' }}</h2>
            <form (ngSubmit)="onSubmit()" #studentForm="ngForm">
              @if (errorMessage) {
                <p role="alert" class="error">{{ errorMessage }}</p>
              }
              <div class="form-group">
                <label>Admission Number</label>
                <input type="text" name="admission_number" [(ngModel)]="newStudent.admission_number" required />
              </div>
              <div class="form-group">
                <label>Full Name</label>
                <input type="text" name="full_name" [(ngModel)]="newStudent.full_name" required />
              </div>
              <div class="form-group">
                <label>Guardian Name</label>
                <input type="text" name="guardian_name" [(ngModel)]="newStudent.guardian_name" />
              </div>
              <div class="form-group">
                <label>Date of Birth</label>
                <input type="date" name="date_of_birth" [(ngModel)]="newStudent.date_of_birth" />
              </div>
              <div class="form-group">
                <label>Phone</label>
                <input type="text" name="phone" [(ngModel)]="newStudent.phone" required />
              </div>
              <div class="form-group">
                <label>Alternate Phone</label>
                <input type="text" name="alternate_phone" [(ngModel)]="newStudent.alternate_phone" />
              </div>
              <div class="form-group">
                <label>Email</label>
                <input type="email" name="email" [(ngModel)]="newStudent.email" />
              </div>
              <div class="form-group">
                <label>Address</label>
                <textarea name="address" [(ngModel)]="newStudent.address"></textarea>
              </div>
              <div class="form-group">
                <label>Joining Date</label>
                <input type="date" name="joining_date" [(ngModel)]="newStudent.joining_date" required />
              </div>
              <div class="form-group">
                <label>Status</label>
                <select name="status" [(ngModel)]="newStudent.status">
                  <option value="active">Active</option>
                  <option value="completed">Completed</option>
                  <option value="discontinued">Discontinued</option>
                  <option value="suspended">Suspended</option>
                </select>
              </div>
              <div class="form-actions">
                <button type="submit" class="btn-primary">{{ isEditing ? 'Update' : 'Create' }}</button>
                <button type="button" class="btn-secondary" (click)="cancelForm()">Cancel</button>
              </div>
            </form>
          </div>
        }
      </section>
  `,
  styles: [
    `
      h1 { margin: 0.4rem 0; color: #142d4e; }
      .eyebrow { color: #1d5b9e; font-size: 0.8rem; font-weight: 700; letter-spacing: 0.1em; }
      .error { color: #a32626; }
      .table-wrap { overflow-x: auto; margin-top: 1.5rem; }
      table { width: 100%; border-collapse: collapse; background: #fff; }
      th, td { padding: 0.8rem; border-bottom: 1px solid #dce4ef; text-align: left; }
      th { color: #33435b; background: #eef3f8; }
      .empty-state { padding: 2rem; color: #64748b; text-align: center; }
      .form-modal { margin-top: 2rem; background: #fff; padding: 2rem; border-radius: 4px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
      .form-group { margin-bottom: 1rem; }
      .form-group label { display: block; margin-bottom: 0.4rem; font-weight: 600; color: #33435b; }
      .form-group input, .form-group textarea, .form-group select { width: 100%; padding: 0.6rem; border: 1px solid #dce4ef; border-radius: 3px; }
      .form-actions { margin-top: 1rem; display: flex; gap: 0.8rem; }
      .btn-primary { background: #1d5b9e; color: #fff; border: none; padding: 0.6rem 1.2rem; border-radius: 3px; cursor: pointer; }
      .btn-secondary { background: none; color: #64748b; border: 1px solid #dce4ef; padding: 0.6rem 1.2rem; border-radius: 3px; cursor: pointer; }
      .action-btn { margin-right: 0.4rem; padding: 0.4rem 0.8rem; background: #e2e8f0; border: none; border-radius: 3px; cursor: pointer; font-size: 0.8rem; }
    `,
  ],
})
export class StudentManagementComponent implements OnInit {
  private readonly auth = inject(AuthService);
  private studentService = inject(StudentService);

  students: any[] = [];
  loading = true;
  errorMessage = '';
  showForm = false;
  isEditing = false;
  newStudent: any = {};
  selectedStudentId: string | null = null;

  ngOnInit(): void {
    this.loadStudents();
  }

  loadStudents(): void {
    this.loading = true;
    this.studentService.getStudents().subscribe({
      next: (students) => {
        this.students = students;
        this.loading = false;
      },
      error: () => {
        this.errorMessage = 'Unable to load student accounts.';
        this.loading = false;
      },
    });
  }

  createStudent(): void {
    this.isEditing = false;
    this.newStudent = {};
    this.showForm = true;
  }

  editStudent(id: string): void {
    this.isEditing = true;
    this.selectedStudentId = id;
    this.studentService.getStudentById(id).subscribe({
      next: (student) => {
        this.newStudent = { ...student };
        this.showForm = true;
      },
      error: () => {
        this.errorMessage = 'Unable to load student details.';
      },
    });
  }

  cancelForm(): void {
    this.showForm = false;
    this.newStudent = {};
    this.selectedStudentId = null;
  }

  onSubmit(): void {
    if (this.isEditing && this.selectedStudentId) {
      this.studentService.updateStudent(this.selectedStudentId, this.newStudent).subscribe({
        next: () => {
          this.loadStudents();
          this.cancelForm();
        },
        error: () => {
          this.errorMessage = 'Unable to update student profile.';
        },
      });
    } else {
      this.studentService.createStudent(this.newStudent).subscribe({
        next: () => {
          this.loadStudents();
          this.cancelForm();
        },
        error: () => {
          this.errorMessage = 'Unable to create student profile.';
        },
      });
    }
  }

  deleteStudent(id: string): void {
    if (confirm('Are you sure you want to delete this student?')) {
      this.studentService.deleteStudent(id).subscribe({
        next: () => this.loadStudents(),
        error: () => (this.errorMessage = 'Unable to delete student profile.'),
      });
    }
  }

  canManageUsers(role: UserRole): boolean {
    return role === 'super_admin';
  }
}
