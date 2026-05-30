"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getSubmissions } from "@/lib/api";
import type { Submission } from "@/lib/types";

export default function SubmissionsPage() {
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterStatus, setFilterStatus] = useState<string>("");
  const [filterEmployee, setFilterEmployee] = useState<string>("");

  useEffect(() => {
    getSubmissions()
      .then(setSubmissions)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const filtered = submissions.filter((sub) => {
    if (filterStatus && sub.status !== filterStatus) return false;
    if (filterEmployee && !sub.employee?.name?.toLowerCase().includes(filterEmployee.toLowerCase())) return false;
    return true;
  });

  if (loading) {
    return (
      <div className="empty-state">
        <div className="loading-spinner lg" />
        <p className="mt-16">Loading submissions...</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Submissions</h1>
          <p className="page-subtitle">Browse and filter expense submissions</p>
        </div>
        <Link href="/submissions/new" className="btn btn-primary">
          ➕ New Submission
        </Link>
      </div>

      {/* Filters */}
      <div className="card mb-24" style={{ padding: 16 }}>
        <div className="flex gap-16 items-center">
          <div className="form-group" style={{ minWidth: 200 }}>
            <label className="form-label">Filter by Status</label>
            <select
              className="form-select"
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
            >
              <option value="">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="reviewing">Reviewing</option>
              <option value="completed">Completed</option>
            </select>
          </div>
          <div className="form-group" style={{ minWidth: 200 }}>
            <label className="form-label">Search Employee</label>
            <input
              className="form-input"
              placeholder="Search by name..."
              value={filterEmployee}
              onChange={(e) => setFilterEmployee(e.target.value)}
            />
          </div>
          <div style={{ marginTop: "auto", fontSize: 13, color: "var(--text-muted)" }}>
            {filtered.length} submission{filtered.length !== 1 ? "s" : ""}
          </div>
        </div>
      </div>

      {/* Table */}
      {filtered.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon">📋</div>
            <div className="empty-state-title">No submissions found</div>
            <p className="text-muted">Try adjusting your filters or create a new submission.</p>
          </div>
        </div>
      ) : (
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Employee</th>
                <th>Trip Purpose</th>
                <th>Dates</th>
                <th>Items</th>
                <th>Total</th>
                <th>Status</th>
                <th>Issues</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((sub) => {
                const flaggedCount = sub.line_items?.filter(
                  (li) => {
                    const v = li.is_overridden ? li.override_verdict : li.verdict;
                    return v === "flagged" || v === "rejected";
                  }
                ).length || 0;

                return (
                  <tr key={sub.id}>
                    <td>
                      <Link href={`/submissions/${sub.id}`} className="font-mono" style={{ color: "var(--accent-secondary)" }}>
                        #{sub.id}
                      </Link>
                    </td>
                    <td>
                      <div style={{ fontWeight: 500, color: "var(--text-primary)" }}>{sub.employee?.name || "—"}</div>
                      <div className="text-sm text-muted">{sub.employee?.title}</div>
                    </td>
                    <td style={{ maxWidth: 250, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {sub.trip_purpose}
                    </td>
                    <td className="text-sm">{sub.trip_dates}</td>
                    <td>{sub.line_items?.length || 0}</td>
                    <td className="font-mono font-semibold">${sub.total_amount?.toFixed(2) || "0.00"}</td>
                    <td>
                      <span className={`verdict-badge verdict-${sub.status === "completed" ? "compliant" : sub.status === "reviewing" ? "flagged" : "needs-review"}`}>
                        {sub.status}
                      </span>
                    </td>
                    <td>
                      {flaggedCount > 0 ? (
                        <span className="verdict-badge verdict-flagged">⚠️ {flaggedCount}</span>
                      ) : sub.line_items?.length > 0 ? (
                        <span className="verdict-badge verdict-compliant">✓</span>
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                    <td className="text-sm text-muted">
                      {sub.created_at ? new Date(sub.created_at).toLocaleDateString() : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
