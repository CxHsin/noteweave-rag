"use client";

import { FormEvent, useState, useTransition } from "react";

type Citation = {
  document_id: string;
  title: string;
  path: string;
  heading: string;
  excerpt: string;
  score: number;
};

type ChatPayload = {
  answer: string;
  query_type: "factual_qa" | "topic_summary" | "comparison";
  retrieval_mode: "lexical" | "hybrid_semantic";
  citations: Citation[];
  related_notes: string[];
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export default function Home() {
  const [question, setQuestion] = useState(
    "Compare GraphRAG and classic RAG in my notes."
  );
  const [result, setResult] = useState<ChatPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);

    startTransition(async () => {
      try {
        const response = await fetch(`${API_URL}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question }),
        });

        if (!response.ok) {
          throw new Error(`Request failed with status ${response.status}`);
        }

        const payload = (await response.json()) as ChatPayload;
        setResult(payload);
      } catch (caught) {
        const message =
          caught instanceof Error ? caught.message : "Unknown request error.";
        setError(message);
      }
    });
  };

  return (
    <main
      style={{
        padding: "48px 20px 72px",
        display: "grid",
        gap: 24,
        maxWidth: 1120,
        margin: "0 auto",
      }}
    >
      <section
        style={{
          border: "1px solid var(--line)",
          borderRadius: 28,
          padding: 28,
          background: "rgba(255, 250, 242, 0.9)",
          boxShadow: "0 18px 48px rgba(61, 50, 28, 0.09)",
        }}
      >
        <div style={{ display: "grid", gap: 10 }}>
          <span
            style={{
              color: "var(--warm)",
              textTransform: "uppercase",
              letterSpacing: "0.12em",
              fontSize: 12,
              fontWeight: 700,
            }}
          >
            Personal Knowledge Base RAG
          </span>
          <h1 style={{ margin: 0, fontSize: "clamp(2.4rem, 7vw, 4.8rem)" }}>
            Ask your notes, not just your model.
          </h1>
          <p style={{ margin: 0, color: "var(--muted)", maxWidth: 760 }}>
            This first pass focuses on grounded answers, visible citations,
            and lightweight note relationships instead of hiding the retrieval
            chain behind a generic chatbot.
          </p>
        </div>
      </section>

      <section
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
          gap: 24,
          alignItems: "start",
        }}
      >
        <form
          onSubmit={submit}
          style={{
            display: "grid",
            gap: 16,
            border: "1px solid var(--line)",
            borderRadius: 28,
            background: "var(--panel)",
            padding: 24,
            boxShadow: "0 14px 34px rgba(31, 109, 82, 0.07)",
          }}
        >
          <div style={{ display: "grid", gap: 8 }}>
            <label htmlFor="question" style={{ fontWeight: 700 }}>
              Question
            </label>
            <textarea
              id="question"
              rows={7}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Summarize what I wrote about chunking strategies."
              style={{
                width: "100%",
                borderRadius: 20,
                border: "1px solid var(--line)",
                background: "#fffdfa",
                color: "var(--ink)",
                padding: 16,
                resize: "vertical",
              }}
            />
          </div>

          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <button
              type="submit"
              disabled={isPending}
              style={{
                border: "none",
                borderRadius: 999,
                padding: "12px 20px",
                background: "var(--accent)",
                color: "white",
                cursor: "pointer",
              }}
            >
              {isPending ? "Searching..." : "Ask knowledge base"}
            </button>
            <button
              type="button"
              onClick={() =>
                setQuestion("Summarize my notes about chunking strategies.")
              }
              style={{
                borderRadius: 999,
                border: "1px solid var(--line)",
                padding: "12px 20px",
                background: "transparent",
                cursor: "pointer",
              }}
            >
              Try summary prompt
            </button>
          </div>

          {error ? (
            <div
              style={{
                borderRadius: 18,
                padding: 14,
                background: "#fdebe4",
                color: "#7a3a1b",
              }}
            >
              {error}
            </div>
          ) : null}

          {result ? (
            <div
              style={{
                display: "grid",
                gap: 16,
                borderTop: "1px solid var(--line)",
                paddingTop: 18,
              }}
            >
              <div>
                <div
                  style={{
                    display: "flex",
                    gap: 10,
                    flexWrap: "wrap",
                    marginBottom: 10,
                  }}
                >
                  <div
                    style={{
                      display: "inline-flex",
                      borderRadius: 999,
                      background: "var(--accent-soft)",
                      color: "var(--accent)",
                      padding: "6px 12px",
                      fontSize: 12,
                      textTransform: "uppercase",
                      letterSpacing: "0.08em",
                    }}
                  >
                    {result.query_type}
                  </div>
                  <div
                    style={{
                      display: "inline-flex",
                      borderRadius: 999,
                      background:
                        result.retrieval_mode === "hybrid_semantic"
                          ? "#e3f0fb"
                          : "#f2ead8",
                      color:
                        result.retrieval_mode === "hybrid_semantic"
                          ? "#215d91"
                          : "#7a5c2e",
                      padding: "6px 12px",
                      fontSize: 12,
                      textTransform: "uppercase",
                      letterSpacing: "0.08em",
                    }}
                  >
                    {result.retrieval_mode === "hybrid_semantic"
                      ? "semantic + rerank"
                      : "lexical fallback"}
                  </div>
                </div>
                <pre
                  style={{
                    margin: 0,
                    whiteSpace: "pre-wrap",
                    fontFamily: "inherit",
                    lineHeight: 1.6,
                  }}
                >
                  {result.answer}
                </pre>
              </div>

              <div style={{ display: "grid", gap: 10 }}>
                <strong>Citations</strong>
                {result.citations.map((citation) => (
                  <article
                    key={citation.document_id + citation.heading}
                    style={{
                      border: "1px solid var(--line)",
                      borderRadius: 18,
                      padding: 14,
                      background: "#fffdfa",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        gap: 12,
                      }}
                    >
                      <strong>{citation.title}</strong>
                      <span style={{ color: "var(--muted)", fontSize: 13 }}>
                        score {citation.score}
                      </span>
                    </div>
                    <div style={{ color: "var(--muted)", marginTop: 4 }}>
                      {citation.heading} · {citation.path}
                    </div>
                    <p style={{ marginBottom: 0 }}>{citation.excerpt}</p>
                  </article>
                ))}
              </div>
            </div>
          ) : null}
        </form>

        <aside
          style={{
            display: "grid",
            gap: 16,
            border: "1px solid var(--line)",
            borderRadius: 28,
            background: "rgba(255, 250, 242, 0.85)",
            padding: 24,
          }}
        >
          <div style={{ display: "grid", gap: 8 }}>
            <strong>What this first build does</strong>
            <p style={{ margin: 0, color: "var(--muted)" }}>
              It indexes local notes, retrieves relevant chunks, and shows the
              answer with visible sources. The retrieval stage now supports
              semantic mode when OpenAI embeddings are configured.
            </p>
          </div>

          <div style={{ display: "grid", gap: 10 }}>
            <strong>Relationship hints</strong>
            {result?.related_notes?.length ? (
              result.related_notes.map((item) => (
                <div
                  key={item}
                  style={{
                    borderRadius: 999,
                    background: "var(--accent-soft)",
                    padding: "10px 14px",
                  }}
                >
                  {item}
                </div>
              ))
            ) : (
              <p style={{ margin: 0, color: "var(--muted)" }}>
                Related notes will appear here after a query.
              </p>
            )}
          </div>
        </aside>
      </section>
    </main>
  );
}
