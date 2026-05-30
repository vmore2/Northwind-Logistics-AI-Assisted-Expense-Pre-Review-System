// Backend API client

import type { Employee, Submission, PolicyAnswer, LineItem } from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const error = await res.text();
    throw new Error(`API error ${res.status}: ${error}`);
  }
  return res.json();
}

// ── Employees ────────────────────────────────────────────────────────────

export async function getEmployees(): Promise<Employee[]> {
  return apiFetch<Employee[]>('/api/employees/');
}

export async function createEmployee(data: {
  employee_id: string;
  name: string;
  grade: number;
  title: string;
  department: string;
  manager_id?: string;
  home_base?: string;
}): Promise<Employee> {
  return apiFetch<Employee>('/api/employees/', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

// ── Submissions ──────────────────────────────────────────────────────────

export async function getSubmissions(params?: {
  employee_id?: number;
  status?: string;
}): Promise<Submission[]> {
  const query = new URLSearchParams();
  if (params?.employee_id) query.set('employee_id', String(params.employee_id));
  if (params?.status) query.set('status', params.status);
  const qs = query.toString();
  return apiFetch<Submission[]>(`/api/submissions/${qs ? `?${qs}` : ''}`);
}

export async function getSubmission(id: number): Promise<Submission> {
  return apiFetch<Submission>(`/api/submissions/${id}`);
}

export async function createSubmission(data: {
  employee_id: number;
  trip_purpose: string;
  trip_dates: string;
}): Promise<{ id: number }> {
  const query = new URLSearchParams({
    employee_id: String(data.employee_id),
    trip_purpose: data.trip_purpose,
    trip_dates: data.trip_dates,
  });
  return apiFetch<{ id: number }>(`/api/submissions/?${query}`, {
    method: 'POST',
  });
}

export async function updateSubmissionStatus(id: number, status: string): Promise<void> {
  await apiFetch(`/api/submissions/${id}/status?status=${status}`, {
    method: 'PATCH',
  });
}

// ── Receipts ─────────────────────────────────────────────────────────────

export async function uploadReceipts(
  submissionId: number,
  files: File[],
  onProgress?: (processed: number, total: number) => void
): Promise<{
  submission_id: number;
  processed: number;
  results: Array<{
    id?: number;
    receipt_filename: string;
    status: string;
    vendor?: string;
    amount?: number;
    category?: string;
    verdict?: string;
    confidence?: string;
    error?: string;
  }>;
}> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });

  const res = await fetch(`${API_BASE}/api/receipts/upload/${submissionId}`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(`Upload error ${res.status}: ${error}`);
  }

  return res.json();
}

// ── Review ───────────────────────────────────────────────────────────────

export async function overrideVerdict(
  lineItemId: number,
  data: { verdict: string; comment: string; reviewer_name?: string }
): Promise<void> {
  await apiFetch(`/api/review/override/${lineItemId}`, {
    method: 'POST',
    body: JSON.stringify({
      verdict: data.verdict,
      comment: data.comment,
      reviewer_name: data.reviewer_name || 'Finance Reviewer',
    }),
  });
}

export async function getAuditLog(lineItemId: number): Promise<Array<{
  id: number;
  action: string;
  old_value: string | null;
  new_value: string | null;
  comment: string | null;
  user: string | null;
  timestamp: string;
}>> {
  return apiFetch(`/api/review/audit/${lineItemId}`);
}

// ── Policy Q&A ───────────────────────────────────────────────────────────

export async function askPolicyQuestion(question: string): Promise<PolicyAnswer> {
  return apiFetch<PolicyAnswer>('/api/policy/ask', {
    method: 'POST',
    body: JSON.stringify({ question }),
  });
}
