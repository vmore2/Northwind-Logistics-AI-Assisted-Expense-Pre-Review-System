"use client";

import { useState, useRef, useEffect } from "react";
import { askPolicyQuestion } from "@/lib/api";
import type { PolicyAnswer, PolicyCitation } from "@/lib/types";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  isOutOfScope?: boolean;
  citations?: PolicyCitation[];
  confidence?: string;
}

export default function PolicyQAPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Welcome! I'm the Northwind Policy Assistant. Ask me anything about Northwind Logistics' travel and expense policies. I'll answer with specific policy citations.\n\nTry asking:\n• \"What is the dinner cap for Tier 2 cities?\"\n• \"Can I expense alcohol on a solo business trip?\"\n• \"What class of airfare is allowed for domestic flights?\"",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const question = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setLoading(true);

    try {
      const answer: PolicyAnswer = await askPolicyQuestion(question);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: answer.answer,
          isOutOfScope: !answer.is_in_scope,
          citations: answer.citations as PolicyCitation[],
          confidence: answer.confidence,
        },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Sorry, I encountered an error: ${error instanceof Error ? error.message : "Unknown error"}`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Policy Q&A</h1>
          <p className="page-subtitle">
            Ask questions about Northwind Logistics travel & expense policies
          </p>
        </div>
      </div>

      <div className="card chat-container">
        {/* Messages */}
        <div className="chat-messages">
          {messages.map((msg, idx) => (
            <div key={idx}>
              <div
                className={`chat-message ${msg.role} ${msg.isOutOfScope ? "out-of-scope" : ""}`}
              >
                {msg.isOutOfScope && (
                  <div style={{ fontSize: 12, fontWeight: 600, color: "var(--color-flagged)", marginBottom: 8 }}>
                    ⚠️ Out of Scope
                  </div>
                )}
                <div style={{ whiteSpace: "pre-wrap" }}>{msg.content}</div>

                {msg.confidence && (
                  <div style={{ marginTop: 8 }}>
                    <span className={`confidence-badge confidence-${msg.confidence}`}>
                      Confidence: {msg.confidence}
                    </span>
                  </div>
                )}
              </div>

              {/* Citations below the message */}
              {msg.citations && msg.citations.length > 0 && (
                <div style={{ maxWidth: "80%", marginTop: 8, display: "flex", flexDirection: "column", gap: 6 }}>
                  {msg.citations.map((cit, cidx) => (
                    <div className="citation-chip" key={cidx}>
                      <span className="citation-doc">{cit.doc_id} {cit.section}</span>
                      <span className="citation-text">&ldquo;{cit.quoted_text}&rdquo;</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="chat-message assistant">
              <div className="flex items-center gap-8">
                <div className="loading-spinner" />
                <span className="text-muted">Searching policies...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <form className="chat-input-area" onSubmit={handleSubmit}>
          <input
            className="chat-input"
            placeholder="Ask about Northwind expense policies..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={!input.trim() || loading}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
