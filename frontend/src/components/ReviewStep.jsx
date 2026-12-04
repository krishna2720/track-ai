import { useState } from "react";
import { Mic } from "lucide-react";

/** Voice: let the person correct the transcript (speech recognition can mishear). */
export function ReviewTranscript({ text, onConfirm, onRetry }) {
  const [value, setValue] = useState(text);
  return (
    <section className="space-y-5">
      <h2 className="text-3xl font-bold text-brand-900">Is this correct?</h2>
      <textarea className="min-h-[180px] w-full rounded-2xl border-2 border-slate-300 bg-white p-4 text-xl"
        value={value} onChange={(e) => setValue(e.target.value)} aria-label="What you said. You can edit it." />
      <button className="btn-primary" disabled={value.trim().length < 3} onClick={() => onConfirm(value.trim())}>
        Yes, check this
      </button>
      <button className="btn-secondary" onClick={onRetry}><Mic size={22} aria-hidden="true" /> Speak again</button>
    </section>
  );
}

/** Screenshot: preview before sending. */
export function ReviewScreenshot({ url, onConfirm, onChoose }) {
  return (
    <section className="space-y-5">
      <h2 className="text-3xl font-bold text-brand-900">Check this screenshot?</h2>
      <img src={url} alt="Your screenshot" className="max-h-[50vh] w-full rounded-2xl border border-slate-200 bg-white object-contain shadow-card" />
      <button className="btn-primary" onClick={onConfirm}>Yes, check this</button>
      <button className="btn-secondary" onClick={onChoose}>Choose a different one</button>
    </section>
  );
}
