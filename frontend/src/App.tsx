import { useEffect, useState } from "react";
import Chat, { ChatMessage, ChatSource } from "./components/Chat";
import SourcePanel from "./components/SourcePanel";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

type ChatApiResponse = {
  answer: string;
  sources: ChatSource[];
};

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [company, setCompany] = useState("ALL");
  const [companies, setCompanies] = useState<string[]>(["ALL"]);
  const [loading, setLoading] = useState(false);
  const [latestSources, setLatestSources] = useState<ChatSource[]>([]);

  useEffect(() => {
    const loadCompanies = async () => {
      try {
        const res = await fetch(`${API_BASE}/chat/companies`);
        if (!res.ok) return;
        const data = (await res.json()) as { companies: string[] };
        if (Array.isArray(data.companies) && data.companies.length > 0) {
          setCompanies(data.companies);
        }
      } catch {
        setCompanies(["ALL", "GitLab", "Basecamp"]);
      }
    };
    void loadCompanies();
  }, []);

  const sendMessage = async (question: string) => {
    const userMsg: ChatMessage = { role: "user", content: question };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, company })
      });

      if (!res.ok) {
        throw new Error(`Request failed: ${res.status}`);
      }

      const data = (await res.json()) as ChatApiResponse;
      setLatestSources(data.sources ?? []);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer,
          sources: data.sources ?? []
        }
      ]);
    } catch (err) {
      setLatestSources([]);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Request failed. ${err instanceof Error ? err.message : "Unknown error."}`
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="app-shell">
      <section className="chat-column">
        <header className="panel hero">
          <div>
            <p className="eyebrow">HR Policy RAG</p>
            <h1>Handbook Q&A</h1>
            <p className="subtle">
              Ask policy questions and review the handbook excerpts used to answer.
            </p>
          </div>
          <label className="company-picker">
            <span>Company</span>
            <select value={company} onChange={(e) => setCompany(e.target.value)}>
              {companies.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        </header>

        <Chat messages={messages} onSend={sendMessage} loading={loading} />
      </section>

      <aside className="sources-column">
        <SourcePanel sources={latestSources} />
      </aside>
    </main>
  );
}

