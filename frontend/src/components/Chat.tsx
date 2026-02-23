import { FormEvent, useState } from "react";

export type ChatSource = {
  company: string;
  source_url: string;
  section_title?: string | null;
  page_range?: string | null;
  snippet: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
};

type Props = {
  messages: ChatMessage[];
  onSend: (question: string) => Promise<void> | void;
  loading?: boolean;
};

export default function Chat({ messages, onSend, loading = false }: Props) {
  const [draft, setDraft] = useState("");

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text || loading) return;
    setDraft("");
    await onSend(text);
  };

  return (
    <section className="panel chat-panel">
      <div className="chat-log" aria-live="polite">
        {messages.length === 0 ? (
          <div className="empty-state">
            <p>Try asking:</p>
            <ul>
              <li>What does the handbook say about vacation/PTO?</li>
              <li>How are expenses or reimbursements handled?</li>
              <li>What is the approach to remote work?</li>
            </ul>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <article key={idx} className={`bubble ${msg.role}`}>
              <div className="bubble-label">{msg.role === "user" ? "You" : "Assistant"}</div>
              <p>{msg.content}</p>
            </article>
          ))
        )}
      </div>

      <form className="chat-form" onSubmit={submit}>
        <textarea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Ask about an HR policy..."
          rows={3}
          disabled={loading}
        />
        <button type="submit" disabled={loading || !draft.trim()}>
          {loading ? "Thinking..." : "Send"}
        </button>
      </form>
    </section>
  );
}

