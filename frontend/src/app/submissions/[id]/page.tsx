"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getSubmission, overrideVerdict, updateSubmissionStatus } from "@/lib/api";
import type { Submission, LineItem, PolicyCitation } from "@/lib/types";

export default function SubmissionDetailPage() {
  const params = useParams();
  const id = Number(params.id);

  const [submission, setSubmission] = useState<Submission | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedItem, setExpandedItem] = useState<number | null>(null);
  const [overrideModal, setOverrideModal] = useState<LineItem | null>(null);
  const [overrideVerdict_, setOverrideVerdict_] = useState("compliant");
  const [overrideComment, setOverrideComment] = useState("");
  const [saving, setSaving] = useState(false);

  const fetchData = () => {
    getSubmission(id)
      .then(setSubmission)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { fetchData(); }, [id]);

  const handleOverride = async () => {
    if (!overrideModal || !overrideComment.trim()) return;
    setSaving(true);
    try {
      await overrideVerdict(overrideModal.id, {
        verdict: overrideVerdict_,
        comment: overrideComment,
      });
      setOverrideModal(null);
      setOverrideComment("");
      fetchData(); // reload
    } catch (e) {
      console.error("Override error:", e);
    } finally {
      setSaving(false);
    }
  };

  const handleComplete = async () => {
    try {
      await updateSubmissionStatus(id, "completed");
      fetchData();
    } catch (e) {
      console.error(e);
    }
  };

  const getVerdictClass = (li: LineItem) => {
    const v = li.is_overridden ? li.override_verdict : li.verdict;
    return v?.replace("_", "-") || "needs-review";
  };

  const getEffectiveVerdict = (li: LineItem) => {
    return li.is_overridden ? li.override_verdict : li.verdict;
  };

  if (loading) {
    return (
      <div className="empty-state">
        <div className="loading-spinner lg" />
        <p className="mt-16">Loading submission...</p>
      </div>
    );
  }

  if (!submission) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">❌</div>
        <div className="empty-state-title">Submission not found</div>
        <Link href="/submissions" className="btn btn-primary mt-16">← Back to Submissions</Link>
      </div>
    );
  }

  const flaggedCount = submission.line_items?.filter(
    (li) => {
      const v = getEffectiveVerdict(li);
      return v === "flagged" || v === "rejected";
    }
  ).length || 0;

  return (
    <div className="animate-fade-in">
      {/* Header */}
      <div className="page-header">
        <div>
          <div className="flex items-center gap-12 mb-8">
            <Link href="/submissions" style={{ color: "var(--text-muted)", fontSize: 13 }}>
              ← Submissions
            </Link>
            <span className={`verdict-badge verdict-${submission.status === "completed" ? "compliant" : "flagged"}`}>
              {submission.status}
            </span>
          </div>
          <h1 className="page-title">{submission.employee?.name || "Submission"}&apos;s Expense Report</h1>
          <p className="page-subtitle">{submission.trip_purpose} · {submission.trip_dates}</p>
        </div>
        <div className="flex gap-12">
          {submission.status !== "completed" && (
            <button className="btn btn-success btn-sm" onClick={handleComplete}>
              ✓ Mark Complete
            </button>
          )}
        </div>
      </div>

      {/* Summary cards */}
      <div className="stats-grid" style={{ gridTemplateColumns: "repeat(5, 1fr)" }}>
        <div className="stat-card">
          <span className="stat-label">Employee</span>
          <span style={{ fontSize: 16, fontWeight: 600 }}>{submission.employee?.name}</span>
          <span className="text-sm text-muted">
            {submission.employee?.employee_id} · Grade {submission.employee?.grade}
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Amount</span>
          <span className="stat-value accent">${submission.total_amount?.toFixed(2)}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Line Items</span>
          <span className="stat-value accent">{submission.line_items?.length || 0}</span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Compliant</span>
          <span className="stat-value success">
            {submission.line_items?.filter((li) => getEffectiveVerdict(li) === "compliant").length || 0}
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Issues Found</span>
          <span className="stat-value danger">{flaggedCount}</span>
        </div>
      </div>

      {/* Line Items */}
      <div className="flex flex-col gap-16">
        {submission.line_items?.map((li) => (
          <div
            key={li.id}
            className={`line-item-card ${getVerdictClass(li)}`}
            style={{ cursor: "pointer" }}
            onClick={() => setExpandedItem(expandedItem === li.id ? null : li.id)}
          >
            <div className="line-item-header">
              <div>
                <div className="line-item-vendor">{li.vendor || li.receipt_filename}</div>
                <div className="line-item-meta">
                  <span>📅 {li.date || "—"}</span>
                  <span>📁 {li.category?.replace(/_/g, " ") || "—"}</span>
                  <span>📎 {li.receipt_filename}</span>
                </div>
              </div>
              <div style={{ textAlign: "right" }}>
                <div className="line-item-amount">${li.amount?.toFixed(2) || "0.00"}</div>
                <div className="flex gap-8 items-center" style={{ justifyContent: "flex-end", marginTop: 4 }}>
                  <span className={`verdict-badge verdict-${getVerdictClass(li)}`}>
                    {li.is_overridden ? "🔄 " : ""}{getEffectiveVerdict(li) || "pending"}
                  </span>
                  {li.confidence && (
                    <span className={`confidence-badge confidence-${li.confidence}`}>
                      {li.confidence}
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Override banner */}
            {li.is_overridden && (
              <div className="override-banner">
                <div className="override-banner-title">
                  🔄 Overridden by {li.override_by}
                </div>
                <div className="text-sm text-secondary">
                  Original: {li.verdict} → Override: {li.override_verdict}
                </div>
                <div className="text-sm text-muted mt-8">&ldquo;{li.override_comment}&rdquo;</div>
              </div>
            )}

            {/* Expanded detail */}
            {expandedItem === li.id && (
              <div className="animate-fade-in" onClick={(e) => e.stopPropagation()}>
                {/* Reasoning */}
                {li.reasoning && (
                  <div className="line-item-reasoning">
                    <div style={{ fontWeight: 600, marginBottom: 8, color: "var(--text-primary)" }}>
                      🤖 AI Reasoning
                    </div>
                    {li.reasoning}
                  </div>
                )}

                {/* Citations */}
                {li.policy_citations && li.policy_citations.length > 0 && (
                  <div className="line-item-citations">
                    <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text-primary)", marginBottom: 4 }}>
                      📜 Policy Citations
                    </div>
                    {(li.policy_citations as PolicyCitation[]).map((cit, idx) => (
                      <div className="citation-chip" key={idx}>
                        <span className="citation-doc">{cit.doc_id} {cit.section}</span>
                        <span className="citation-text">&ldquo;{cit.quoted_text}&rdquo;</span>
                      </div>
                    ))}
                  </div>
                )}

                {/* Extracted data preview */}
                {li.extracted_data && (
                  <details style={{ marginTop: 12 }}>
                    <summary style={{ fontSize: 13, color: "var(--text-muted)", cursor: "pointer" }}>
                      📋 View Raw Extraction Data
                    </summary>
                    <pre style={{
                      marginTop: 8,
                      padding: 12,
                      background: "var(--bg-glass)",
                      borderRadius: "var(--radius-md)",
                      fontSize: 11,
                      fontFamily: "var(--font-mono)",
                      color: "var(--text-secondary)",
                      overflow: "auto",
                      maxHeight: 300,
                    }}>
                      {JSON.stringify(li.extracted_data, null, 2)}
                    </pre>
                  </details>
                )}

                {/* Actions */}
                <div className="line-item-actions">
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      setOverrideVerdict_("compliant");
                      setOverrideComment("");
                      setOverrideModal(li);
                    }}
                  >
                    🔄 Override Verdict
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Override Modal */}
      {overrideModal && (
        <div className="modal-overlay" onClick={() => setOverrideModal(null)}>
          <div className="modal-content animate-slide-up" onClick={(e) => e.stopPropagation()}>
            <h3 className="modal-title">Override Verdict</h3>
            <p className="text-sm text-secondary mb-16">
              Overriding verdict for <strong>{overrideModal.vendor || overrideModal.receipt_filename}</strong> (${overrideModal.amount?.toFixed(2)})
            </p>
            <p className="text-sm text-muted mb-16">
              Current verdict: <span className={`verdict-badge verdict-${getVerdictClass(overrideModal)}`}>
                {getEffectiveVerdict(overrideModal)}
              </span>
            </p>

            <div className="form-group mb-16">
              <label className="form-label">New Verdict</label>
              <select
                className="form-select"
                value={overrideVerdict_}
                onChange={(e) => setOverrideVerdict_(e.target.value)}
              >
                <option value="compliant">✅ Compliant</option>
                <option value="flagged">⚠️ Flagged</option>
                <option value="rejected">❌ Rejected</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Reviewer Comment *</label>
              <textarea
                className="form-textarea"
                placeholder="Explain why you're overriding this verdict..."
                value={overrideComment}
                onChange={(e) => setOverrideComment(e.target.value)}
              />
            </div>

            <div className="modal-actions">
              <button className="btn btn-secondary" onClick={() => setOverrideModal(null)}>
                Cancel
              </button>
              <button
                className="btn btn-primary"
                disabled={!overrideComment.trim() || saving}
                onClick={handleOverride}
              >
                {saving ? "Saving..." : "Apply Override"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
