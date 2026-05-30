"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navLinks = [
  { href: "/", label: "Dashboard", icon: "📊" },
  { href: "/submissions", label: "Submissions", icon: "📋" },
  { href: "/submissions/new", label: "New Submission", icon: "➕" },
  { href: "/employees", label: "Employees", icon: "👥" },
  { href: "/policy-qa", label: "Policy Q&A", icon: "💬" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="sidebar-brand-icon">🏢</div>
        <div>
          <h1>Northwind</h1>
          <p>Expense Review</p>
        </div>
      </div>

      <nav className="sidebar-nav">
        {navLinks.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={`sidebar-link ${pathname === link.href ? "active" : ""}`}
          >
            <span className="sidebar-icon">{link.icon}</span>
            {link.label}
          </Link>
        ))}
      </nav>

      <div style={{ marginTop: "auto", padding: "16px 8px", borderTop: "1px solid var(--border-subtle)" }}>
        <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>
          Northwind Logistics
        </div>
        <div style={{ fontSize: "11px", color: "var(--text-muted)", marginTop: "2px" }}>
          AI-Assisted Expense Review v1.0
        </div>
      </div>
    </aside>
  );
}
