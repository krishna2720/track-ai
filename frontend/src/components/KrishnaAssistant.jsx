import { useEffect, useRef, useState } from "react";
import { Bot, ChevronDown, Send, Sparkles } from "lucide-react";
import { chatWithInvestigator } from "../api/client";

const STARTERS = [
  "What should I do now?",
  "I already clicked the link",
  "I paid",
  "What should I tell the bank?",
  "Generate Report",
];

export default function KrishnaAssistant({ conversationId, onReport, onTimelineChange }) {
  const [open, setOpen] = useState(() => window.matchMedia("(min-width: 1024px)").matches);
  const [messages, setMessages] = useState([{
    role: "assistant",
    content: "I’m Krishna AI, your cyber investigation assistant. Tell me what happened or ask what to do next.",
  }]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, open]);

  const send = async (value) => {
    const message = value.trim();
    if (!message || busy) return;
    setDraft("");
    setError("");
    setMessages((current) => [...current, { role: "user", content: message }]);
    setBusy(true);
    try {
      const response = await chatWithInvestigator(conversationId, message);
      setMessages((current) => [...current, {
        role: "assistant",
        content: [response.reply, response.question].filter(Boolean).join("\n\n"),
      }]);
      onTimelineChange(response.timeline);
      if (response.report) onReport(response.report);
    } catch (requestError) {
      setError(requestError.message || "Krishna AI could not reply. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <aside className="fixed bottom-4 right-4 z-40 w-[calc(100vw-2rem)] lg:sticky lg:top-4 lg:right-auto lg:bottom-auto lg:w-full">
      {!open ? (
        <>
          <button
            className="ml-auto flex min-h-14 items-center gap-3 rounded-full bg-brand-700 px-5 text-white shadow-xl lg:hidden"
            onClick={() => setOpen(true)}
            aria-label="Open Krishna AI assistant"
            aria-expanded={open}
          >
            <Bot size={23} aria-hidden="true" /> Krishna AI <Sparkles size={18} aria-hidden="true" />
          </button>
          <button
            className="hidden w-full items-center gap-3 rounded-2xl bg-white p-5 text-left shadow-card lg:flex"
            onClick={() => setOpen(true)}
            aria-expanded={open}
          >
            <Bot className="text-brand-700" size={26} aria-hidden="true" />
            <span><strong className="block text-brand-900">Krishna AI</strong><span className="text-sm text-slate-600">Cyber Investigation Assistant</span></span>
          </button>
        </>
      ) : (
        <section
          id="krishna-ai-panel"
          aria-label="Krishna AI Cyber Investigation Assistant"
          className="flex h-[min(78vh,700px)] flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl lg:h-[calc(100vh-2rem)] lg:max-h-[760px]"
        >
          <header className="flex items-center justify-between bg-brand-800 px-4 py-4 text-white">
            <div className="flex items-center gap-3">
              <span className="grid h-11 w-11 place-items-center rounded-full bg-white/15"><Bot size={25} aria-hidden="true" /></span>
              <div><h2 className="font-bold">Krishna AI</h2><p className="text-sm text-brand-100">Cyber Investigation Assistant</p></div>
            </div>
            <button className="rounded-full p-2 hover:bg-white/15" onClick={() => setOpen(false)}
              aria-label="Collapse assistant" aria-expanded={open} aria-controls="krishna-ai-panel">
              <ChevronDown size={24} aria-hidden="true" />
            </button>
          </header>

          <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-4" aria-live="polite">
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
                <p className={`max-w-[90%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-base leading-relaxed ${
                  message.role === "user" ? "rounded-br-sm bg-brand-700 text-white" : "rounded-bl-sm bg-white text-slate-800 shadow-sm"
                }`}>
                  {message.content}
                </p>
              </div>
            ))}
            {busy && <p className="text-sm text-slate-600" role="status">Krishna AI is thinking…</p>}
            {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-800" role="alert">{error}</p>}
            <div ref={bottomRef} />
          </div>

          <div className="space-y-3 border-t border-slate-200 bg-white p-3">
            <div className="flex gap-2 overflow-x-auto pb-1">
              {STARTERS.map((starter) => (
                <button
                  key={starter}
                  className="shrink-0 rounded-full border border-brand-200 px-3 py-2 text-sm text-brand-800 hover:bg-brand-50 disabled:opacity-50"
                  disabled={busy}
                  onClick={() => send(starter)}
                >
                  {starter}
                </button>
              ))}
            </div>
            <form className="flex items-end gap-2" onSubmit={(event) => { event.preventDefault(); send(draft); }}>
              <label className="sr-only" htmlFor="krishna-message">Message Krishna AI</label>
              <textarea
                id="krishna-message"
                className="max-h-28 min-h-12 flex-1 resize-y rounded-2xl border border-slate-300 p-3 text-base"
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Ask Krishna AI…"
                maxLength={2000}
                disabled={busy}
              />
              <button className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-brand-700 text-white disabled:opacity-50" type="submit" disabled={busy || !draft.trim()} aria-label="Send message">
                <Send size={20} aria-hidden="true" />
              </button>
            </form>
            <p className="text-center text-xs text-slate-500">Never share OTPs, PINs, passwords, or full account numbers here.</p>
          </div>
        </section>
      )}
    </aside>
  );
}
