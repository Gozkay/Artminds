import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api";
import { useAuth } from "../AuthContext";
import ArtworkCard from "../components/ArtworkCard";
import Icon from "../components/Icon";
import Mascot from "../components/Mascot";
import { ErrorBanner } from "../components/ui";
import { useGet, useOnce, useTitle } from "../hooks";

const SUGGESTIONS = [
  "Show me modern abstract paintings with blue colour themes",
  "Explain Impressionism",
  "What is the difference between oil and watercolor?",
  "I want something dreamy and mysterious",
];

export default function Assistant() {
  useTitle("AI Art Assistant");
  const { user } = useAuth();
  const [params] = useSearchParams();
  const status = useGet("/assistant/status/");
  const convs = useGet("/assistant/conversations/", undefined, !!user);
  const [messages, setMessages] = useState([]);
  const [convId, setConvId] = useState(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [lastText, setLastText] = useState("");
  const endRef = useRef(null);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, sending]);

  async function send(raw) {
    const text = (raw ?? input).trim();
    if (!text || sending) return;
    setInput(""); setError(""); setLastText(text); setSending(true);
    const history = messages.slice(-8).map((m) => ({ role: m.role, content: m.content }));
    setMessages((m) => [...m, { role: "user", content: text }]);
    try {
      const r = await api.post("/assistant/chat/", { message: text, conversation_id: convId, history });
      setConvId(r.data.conversation_id);
      setMessages((m) => [...m, { role: "assistant", content: r.data.reply, artworks: r.data.artworks, source: r.data.source }]);
      if (user) convs.reload();
    } catch (e) {
      setError(errorMessage(e, "The assistant could not answer. Please try again."));
      setMessages((m) => m.slice(0, -1));
    } finally { setSending(false); }
  }
  useOnce(() => send(params.get("q")), !!params.get("q"));

  async function openConversation(id) {
    try {
      const r = await api.get(`/assistant/conversations/${id}/`);
      setMessages(r.data.messages); setConvId(id); setError("");
    } catch (e) { setError(errorMessage(e)); }
  }
  function newChat() { setMessages([]); setConvId(null); setError(""); }

  return (
    <div className="mx-auto grid max-w-7xl gap-6 px-4 py-8 sm:px-6 lg:grid-cols-[250px_minmax(0,1fr)]">
      <aside className="card h-fit p-4" aria-label="Conversations">
        <button className="btn btn-gold w-full" onClick={newChat}><Icon name="plus" size={16} /> New chat</button>
        <p className="mb-2 mt-5 text-xs font-semibold text-muted">History</p>
        {!user ? <p className="text-xs text-muted"><Link to="/login" className="text-gold underline">Sign in</Link> to keep your conversations.</p>
          : (convs.data || []).length === 0 ? <p className="text-xs text-muted">No conversations yet.</p>
          : <ul className="space-y-1">{convs.data.map((c) => <li key={c.id}><button onClick={() => openConversation(c.id)} className={`w-full truncate rounded-lg px-3 py-2 text-left text-sm hover:bg-surface-2 ${c.id === convId ? "bg-surface-2 font-medium" : ""}`}>{c.title || "Conversation"}</button></li>)}</ul>}
        {status.data && <p className="mt-5 rounded-lg bg-surface-2 p-2 text-xs text-muted"><b className="text-ink">Mode:</b> {status.data.label}</p>}
      </aside>

      <section className="card flex min-h-[70vh] flex-col overflow-hidden" aria-label="Chat">
        <div className="flex-1 space-y-5 overflow-y-auto p-5" aria-live="polite">
          {messages.length === 0 && (
            <div className="grid place-items-center py-8 text-center">
              <Mascot size={120} />
              <h1 className="mt-2 text-3xl">Ask ArtMind anything</h1>
              <p className="mt-1 max-w-md text-sm text-muted">I can suggest paintings from the gallery and explain art styles, media and techniques.</p>
              <div className="mt-6 grid w-full max-w-2xl gap-3 sm:grid-cols-2">
                {SUGGESTIONS.map((s) => <button key={s} onClick={() => send(s)} className="card p-4 text-left text-sm hover:border-gold">{s}</button>)}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${m.role === "user" ? "bg-gold-soft" : "bg-surface-2"}`}>
                <p className="whitespace-pre-line">{m.content}</p>
                {m.artworks?.length > 0 && <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">{m.artworks.map((a) => <ArtworkCard key={a.id} artwork={a} />)}</div>}
                {m.role === "assistant" && m.source && <p className="mt-2 text-[11px] text-muted">{m.source === "llm" ? "Answered by an AI language model using gallery data" : "Answered by the built-in rule-based assistant"}</p>}
              </div>
            </div>
          ))}
          {sending && <div className="flex gap-1 px-2" role="status" aria-label="Assistant is typing">{[0, 1, 2].map((i) => <span key={i} className="h-2 w-2 animate-bounce rounded-full bg-muted" style={{ animationDelay: `${i * 0.15}s` }} />)}</div>}
          {error && <ErrorBanner message={error} onRetry={() => send(lastText)} />}
          <div ref={endRef} />
        </div>
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="flex gap-2 border-t border-line p-4">
          <input className="input" value={input} onChange={(e) => setInput(e.target.value)} maxLength={1000} aria-label="Message" placeholder="Ask about paintings, styles or techniques" />
          <button className="btn btn-ai" disabled={sending || !input.trim()} aria-label="Send"><Icon name="send" size={18} /></button>
        </form>
      </section>
    </div>
  );
}
