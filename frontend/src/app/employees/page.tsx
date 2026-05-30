"use client";

import { useEffect, useState } from "react";
import { getEmployees } from "@/lib/api";
import type { Employee } from "@/lib/types";

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getEmployees()
      .then(setEmployees)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="empty-state">
        <div className="loading-spinner lg" />
        <p className="mt-16">Loading employees...</p>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Employees</h1>
          <p className="page-subtitle">{employees.length} employees registered in the system</p>
        </div>
      </div>

      <div className="card" style={{ padding: 0, overflow: "hidden" }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Employee ID</th>
              <th>Name</th>
              <th>Grade</th>
              <th>Title</th>
              <th>Department</th>
              <th>Home Base</th>
              <th>Manager</th>
            </tr>
          </thead>
          <tbody>
            {employees.map((emp) => (
              <tr key={emp.id} style={{ cursor: "default" }}>
                <td>
                  <span className="font-mono" style={{ color: "var(--accent-secondary)" }}>
                    {emp.employee_id}
                  </span>
                </td>
                <td style={{ fontWeight: 500 }}>{emp.name}</td>
                <td>
                  <span style={{
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                    width: 28,
                    height: 28,
                    borderRadius: "50%",
                    background: "var(--accent-glow)",
                    border: "1px solid var(--border-accent)",
                    fontSize: 13,
                    fontWeight: 600,
                    color: "var(--accent-secondary)",
                  }}>
                    {emp.grade}
                  </span>
                </td>
                <td>{emp.title}</td>
                <td>{emp.department}</td>
                <td className="text-muted">{emp.home_base || "—"}</td>
                <td className="font-mono text-sm text-muted">{emp.manager_id || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
