"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getSubmissions, getEmployees } from "@/lib/api";
import type { Submission, Employee } from "@/lib/types";

export default function DashboardPage() {
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getSubmissions(), getEmployees()])
      .then(([subs, emps]) => {
        setSubmissions(subs);
        setEmployees(emps);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const totalItems = submissions.reduce((s, sub) => s + (sub.line_items?.length || 0), 0);
  const compliantItems = submissions.reduce(
    (s, sub) => s + (sub.line_items?.filter((li) => (li.is_overridden ? li.override_verdict : li.verdict) === "compliant").length || 0), 0
  );
  const flaggedItems = submissions.reduce(
    (s, sub) => s + (sub.line_items?.filter((li) => {
      const v = li.is_overridden ? li.override_verdict : li.verdict;
      return v === "flagged" || v === "rejected";
    }).length || 0), 0
  );
  const totalAmount = submissions.reduce((s, sub) => s + (sub.total_amount || 0), 0);

  if (loading) {
    return (
      <div className="empty-state">
        <div className="loading-spinner lg" />
        <p className="mt-16">Loading dashboard...</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">AI-assisted expense pre-review overview</p>
        </div>
        <Link href="/submissions/new" className="btn btn-primary">
          ➕ New Submission
        </Link>
      </div>

      {/* Stats */}
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Total Submissions</span>
          <span className="stat-value accent">{submissions.length}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Line Items Reviewed</span>
          <span className="stat-value accent">{totalItems}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Compliant</span>
          <span className="stat-value success">{compliantItems}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Flagged / Rejected</span>
          <span className="stat-value danger">{flaggedItems}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Expense Value</span>
          <span className="stat-value accent">${totalAmount.toLocaleString("en-US", { minimumFractionDigits: 2 })}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Employees</span>
          <span className="stat-value accent">{employees.length}</span>
        </div>
      </div>

      {/* Recent Submissions */}
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Recent Submissions</h2>
            <p className="card-subtitle">Latest expense submissions for review</p>
          </div>
          <Link href="/submissions" className="btn btn-secondary btn-sm">
            View All →
          </Link>
        </div>

        {submissions.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">📋</div>
            <div className="empty-state-title">No submissions yet</div>
            <p>Create a new submission to get started.</p>
            <Link href="/submissions/new" className="btn btn-primary mt-16">
              ➕ New Submission
            </Link>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Trip Purpose</th>
                <th>Dates</th>
                <th>Items</th>
                <th>Total</th>
                <th>Status</th>
                <th>Verdict Summary</th>
              </tr>
            </thead>
            <tbody>
              {submissions.slice(0, 10).map((sub) => {
                const flagged = sub.line_items?.filter(
                  (li) => {
                    const v = li.is_overridden ? li.override_verdict : li.verdict;
                    return v === "flagged" || v === "rejected";
                  }
                ).length || 0;
                const total = sub.line_items?.length || 0;

                return (
                  <tr key={sub.id}>
                    <td>
                      <Link href={`/submissions/${sub.id}`} style={{ color: "var(--text-primary)", fontWeight: 500 }}>
                        {sub.employee?.name || "—"}
                      </Link>
                      <div className="text-sm text-muted">{sub.employee?.employee_id}</div>
                    </td>
                    <td style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {sub.trip_purpose}
                    </td>
                    <td className="text-sm">{sub.trip_dates}</td>
                    <td>{total}</td>
                    <td className="font-mono">${sub.total_amount?.toFixed(2) || "0.00"}</td>
                    <td>
                      <span className={`verdict-badge verdict-${sub.status === "completed" ? "compliant" : sub.status === "reviewing" ? "flagged" : "needs-review"}`}>
                        {sub.status}
                      </span>
                    </td>
                    <td>
                      {flagged > 0 ? (
                        <span className="verdict-badge verdict-flagged">
                          ⚠️ {flagged} issue{flagged > 1 ? "s" : ""}
                        </span>
                      ) : total > 0 ? (
                        <span className="verdict-badge verdict-compliant">
                          ✓ All clear
                        </span>
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
