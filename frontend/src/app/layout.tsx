import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "Sentinel — RAG-Driven Multimodal Expense Compliance Engine",
  description: "Sentinel is a RAG-driven multimodal expense compliance engine for Northwind Logistics. Upload receipts, get policy compliance verdicts with cited reasoning.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <div className="app-layout">
          <Sidebar />
          <main className="main-content">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
