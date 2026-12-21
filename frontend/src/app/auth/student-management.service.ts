import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { AuthUser, UserRole } from './auth.types';
import { StudentProfileRead, StudentProfileCreate, StudentProfileUpdate } from './auth.types';
import { Observable, of } from 'rxjs';
import { map, catchError } from 'rxjs/operators';

const apiBase = '/api/v1/management';

@Injectable({ providedIn: 'root' })
export class StudentService {
  private readonly http = inject(HttpClient);

  getStudents(): Observable<any[]> {
    return this.http.get<any[]>(`${apiBase}/students`).pipe(
      map((students) => students || []),
      catchError(() => of([]))
    );
  }

  getStudentById(id: string): Observable<StudentProfileRead> {
    return this.http.get<StudentProfileRead>(`${apiBase}/students/${id}`).pipe(
      map((student) => student || {} as StudentProfileRead),
      catchError(() => of({} as StudentProfileRead))
    );
  }

  createStudent(student: StudentProfileCreate): Observable<StudentProfileRead> {
    return this.http.post<StudentProfileRead>(`${apiBase}/students`, student).pipe(
      catchError(() => of({} as StudentProfileRead))
    );
  }

  updateStudent(id: string, student: StudentProfileUpdate): Observable<StudentProfileRead> {
    return this.http.patch<StudentProfileRead>(`${apiBase}/students/${id}`, student).pipe(
      catchError(() => of({} as StudentProfileRead))
    );
  }

  deleteStudent(id: string): Observable<boolean> {
    return this.http.delete<boolean>(`${apiBase}/students/${id}`).pipe(
      map((result) => result || true),
      catchError(() => of(false))
    );
  }
}
