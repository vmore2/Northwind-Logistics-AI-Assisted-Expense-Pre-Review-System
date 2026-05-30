"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import { getEmployees, createSubmission, uploadReceipts } from "@/lib/api";
import type { Employee } from "@/lib/types";

type Step = "info" | "upload" | "processing" | "done";

export default function NewSubmissionPage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);
  const [step, setStep] = useState<Step>("info");

  // Form state
  const [selectedEmployee, setSelectedEmployee] = useState<number>(0);
  const [tripPurpose, setTripPurpose] = useState("");
  const [tripDates, setTripDates] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);

  // Processing state
  const [submissionId, setSubmissionId] = useState<number | null>(null);
  const [processingStatus, setProcessingStatus] = useState("");
  const [processedResults, setProcessedResults] = useState<Array<{
    id?: number;
    receipt_filename?: string;
    status?: string;
    vendor?: string;
    amount?: number;
    category?: string;
    verdict?: string;
    confidence?: string;
    error?: string;
  }>>([]);

  useEffect(() => {
    getEmployees()
      .then((emps) => {
        setEmployees(emps);
        if (emps.length > 0) setSelectedEmployee(emps[0].id);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const handleFiles = useCallback((newFiles: FileList | File[]) => {
    const arr = Array.from(newFiles).filter(
      (f) => f.type === "application/pdf" || f.type.startsWith("image/") || f.name.endsWith(".txt")
    );
    setFiles((prev) => [...prev, ...arr]);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      if (e.dataTransfer.files) handleFiles(e.dataTransfer.files);
    },
    [handleFiles]
  );

  const removeFile = (idx: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleSubmit = async () => {
    if (!selectedEmployee || !tripPurpose.trim() || !tripDates.trim()) return;
    if (files.length === 0) return;

    try {
      setStep("processing");
      setProcessingStatus("Creating submission...");

      // 1. Create submission
      const sub = await createSubmission({
        employee_id: selectedEmployee,
        trip_purpose: tripPurpose,
        trip_dates: tripDates,
      });
      setSubmissionId(sub.id);

      // 2. Upload & process receipts
      setProcessingStatus(`Processing ${files.length} receipt(s)... This may take a minute.`);
      const result = await uploadReceipts(sub.id, files);

      setProcessedResults(result.results);
      setStep("done");
    } catch (error) {
      console.error("Submission error:", error);
      setProcessingStatus(`Error: ${error instanceof Error ? error.message : "Unknown error"}`);
    }
  };

  if (loading) {
    return (
      <div className="empty-state">
        <div className="loading-spinner lg" />
        <p className="mt-16">Loading...</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">New Expense Submission</h1>
          <p className="page-subtitle">Upload receipts for AI-powered policy review</p>
        </div>
      </div>

      {/* Progress steps */}
      <div className="flex gap-16 mb-24">
        {(["info", "upload", "processing", "done"] as Step[]).map((s, i) => (
          <div key={s} className="flex items-center gap-8">
            <div
              style={{
                width: 28,
                height: 28,
                borderRadius: "50%",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 13,
                fontWeight: 600,
                background:
                  step === s
                    ? "var(--gradient-primary)"
                    : ["info", "upload", "processing", "done"].indexOf(step) > i
                    ? "var(--color-compliant)"
                    : "var(--bg-glass)",
                color: step === s || ["info", "upload", "processing", "done"].indexOf(step) > i ? "white" : "var(--text-muted)",
                border: step === s ? "none" : "1px solid var(--border-medium)",
              }}
            >
              {["info", "upload", "processing", "done"].indexOf(step) > i ? "✓" : i + 1}
            </div>
            <span style={{ fontSize: 13, color: step === s ? "var(--text-primary)" : "var(--text-muted)", fontWeight: step === s ? 600 : 400 }}>
              {s === "info" ? "Trip Info" : s === "upload" ? "Upload" : s === "processing" ? "Processing" : "Complete"}
            </span>
            {i < 3 && (
              <div style={{ width: 40, height: 1, background: "var(--border-medium)", margin: "0 4px" }} />
            )}
          </div>
        ))}
      </div>

      {/* Step 1: Trip Info */}
      {step === "info" && (
        <div className="card animate-slide-up" style={{ maxWidth: 600 }}>
          <h2 className="card-title mb-24">Trip Information</h2>
          <div className="flex flex-col gap-16">
            <div className="form-group">
              <label className="form-label">Employee *</label>
              <select
                className="form-select"
                value={selectedEmployee}
                onChange={(e) => setSelectedEmployee(Number(e.target.value))}
              >
                {employees.map((emp) => (
                  <option key={emp.id} value={emp.id}>
                    {emp.name} — {emp.employee_id} (Grade {emp.grade})
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Trip Purpose *</label>
              <input
                className="form-input"
                placeholder="e.g. Client meeting, Conference, Training..."
                value={tripPurpose}
                onChange={(e) => setTripPurpose(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Trip Dates *</label>
              <input
                className="form-input"
                placeholder="e.g. Apr 14–16, 2025"
                value={tripDates}
                onChange={(e) => setTripDates(e.target.value)}
              />
            </div>
            <button
              className="btn btn-primary"
              disabled={!selectedEmployee || !tripPurpose.trim() || !tripDates.trim()}
              onClick={() => setStep("upload")}
            >
              Continue to Upload →
            </button>
          </div>
        </div>
      )}

      {/* Step 2: File Upload */}
      {step === "upload" && (
        <div className="card animate-slide-up" style={{ maxWidth: 700 }}>
          <h2 className="card-title mb-24">Upload Receipts</h2>

          <div
            className={`upload-zone ${dragging ? "dragging" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <div className="upload-zone-icon">📎</div>
            <div className="upload-zone-text">
              Drop receipts here or <span style={{ color: "var(--accent-secondary)" }}>browse</span>
            </div>
            <div className="upload-zone-hint">Supports PDF, JPG, PNG, TXT</div>
          </div>

          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.jpg,.jpeg,.png,.gif,.txt"
            style={{ display: "none" }}
            onChange={(e) => e.target.files && handleFiles(e.target.files)}
          />

          {files.length > 0 && (
            <div className="file-list">
              {files.map((file, idx) => (
                <div className="file-item" key={idx}>
                  <span style={{ fontSize: 18 }}>
                    {file.type === "application/pdf" ? "📄" : file.type.startsWith("image/") ? "🖼️" : "📝"}
                  </span>
                  <span className="file-item-name">{file.name}</span>
                  <span className="file-item-size">{(file.size / 1024).toFixed(1)} KB</span>
                  <button className="file-item-remove" onClick={() => removeFile(idx)}>✕</button>
                </div>
              ))}
            </div>
          )}

          <div className="flex gap-12 mt-24">
            <button className="btn btn-secondary" onClick={() => setStep("info")}>
              ← Back
            </button>
            <button
              className="btn btn-primary"
              disabled={files.length === 0}
              onClick={handleSubmit}
            >
              🚀 Submit for Review ({files.length} file{files.length !== 1 ? "s" : ""})
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Processing */}
      {step === "processing" && (
        <div className="card animate-slide-up" style={{ maxWidth: 600, textAlign: "center" }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>🔍</div>
          <h2 className="card-title mb-8">Processing Receipts</h2>
          <p className="text-secondary mb-24">{processingStatus}</p>
          <div className="loading-spinner lg" style={{ margin: "0 auto" }} />
          <p className="text-sm text-muted mt-16">
            Each receipt is being extracted and checked against Northwind policies...
          </p>
        </div>
      )}

      {/* Step 4: Done */}
      {step === "done" && (
        <div className="card animate-slide-up" style={{ maxWidth: 700 }}>
          <div style={{ textAlign: "center", marginBottom: 24 }}>
            <div style={{ fontSize: 48, marginBottom: 12 }}>✅</div>
            <h2 className="card-title">Submission Complete</h2>
            <p className="text-secondary mt-8">
              {processedResults.length} receipt(s) processed successfully
            </p>
          </div>

          <div className="flex flex-col gap-8 mb-24">
            {processedResults.map((r, i) => (
              <div
                key={i}
                className="flex items-center gap-12"
                style={{
                  padding: "12px 16px",
                  background: "var(--bg-glass)",
                  borderRadius: "var(--radius-md)",
                  border: "1px solid var(--border-subtle)",
                }}
              >
                <span style={{ fontSize: 16 }}>{r.status === "processed" ? "✅" : "❌"}</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 500, fontSize: 14 }}>{r.vendor || r.receipt_filename}</div>
                  <div className="text-sm text-muted">
                    {r.category} · ${r.amount?.toFixed(2) || "—"}
                  </div>
                </div>
                {r.verdict && (
                  <span className={`verdict-badge verdict-${r.verdict}`}>
                    {r.verdict}
                  </span>
                )}
              </div>
            ))}
          </div>

          <div className="flex gap-12">
            <button className="btn btn-primary" onClick={() => router.push(`/submissions/${submissionId}`)}>
              View Detailed Review →
            </button>
            <button className="btn btn-secondary" onClick={() => router.push("/submissions")}>
              All Submissions
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
