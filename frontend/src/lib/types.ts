// TypeScript interfaces matching the backend API

export interface Employee {
  id: number;
  employee_id: string;
  name: string;
  grade: number;
  title: string;
  department: string;
  manager_id: string | null;
  home_base: string | null;
  created_at: string;
}

export interface PolicyCitation {
  doc_id: string;
  section: string;
  quoted_text: string;
}

export interface LineItem {
  id: number;
  submission_id: number;
  receipt_filename: string;
  original_format: string;
  category: string | null;
  vendor: string | null;
  date: string | null;
  amount: number | null;
  description: string | null;
  extracted_data: Record<string, unknown> | null;
  verdict: 'compliant' | 'flagged' | 'rejected' | 'needs_review' | null;
  confidence: 'high' | 'medium' | 'low' | null;
  reasoning: string | null;
  policy_citations: PolicyCitation[] | null;
  is_overridden: boolean;
  override_verdict: string | null;
  override_comment: string | null;
  override_by: string | null;
  override_at: string | null;
  created_at: string;
}

export interface Submission {
  id: number;
  employee_id: number;
  trip_purpose: string;
  trip_dates: string;
  status: 'pending' | 'reviewing' | 'completed';
  total_amount: number;
  created_at: string;
  reviewed_at: string | null;
  employee: Employee | null;
  line_items: LineItem[];
}

export interface PolicyAnswer {
  question: string;
  answer: string;
  is_in_scope: boolean;
  citations: PolicyCitation[];
  confidence: 'high' | 'medium' | 'low';
}

export interface AuditLog {
  id: number;
  action: string;
  old_value: string | null;
  new_value: string | null;
  comment: string | null;
  user: string | null;
  timestamp: string;
}

export type VerdictType = 'compliant' | 'flagged' | 'rejected' | 'needs_review';
export type ConfidenceType = 'high' | 'medium' | 'low';
