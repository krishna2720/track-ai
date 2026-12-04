import { useEffect, useState } from "react";
import { Mic, RotateCcw, Square, X } from "lucide-react";
import { useSpeechRecognition } from "../hooks/useSpeechRecognition";

/** Full-screen listening step. Used for the first description AND for spoken follow-up answers. */
export default function VoiceCapture({ title, hint, onDone, onCancel, speechLanguage }) {
  const [typed, setTyped] = useState("");
  const { supported, listening, transcript, error, start, stop, abort } = useSpeechRecognition({
    lang: speechLanguage,
    onEnd: (text) => text && onDone(text),
  });

  useEffect(() => { if (supported) start(); }, [supported, start]); // starts right after the tap

  const cancel = () => { abort(); onCancel(); };

  if (!supported) {
    return (
      <section className="space-y-5">
        <h2 className="text-3xl font-bold text-brand-900">{title}</h2>
        <p className="text-lg text-slate-700">Voice is not available in this browser. Please type instead, or open Track AI in Chrome.</p>
        <textarea className="min-h-[160px] w-full rounded-2xl border-2 border-slate-300 p-4 text-xl" value={typed}
          onChange={(e) => setTyped(e.target.value)} aria-label="Type here" />
        <button className="btn-primary" disabled={typed.trim().length < 3} onClick={() => onDone(typed.trim())}>Check this</button>
        <button className="btn-quiet" onClick={onCancel}>Go back</button>
      </section>
    );
  }

  return (
    <section className="space-y-6 text-center">
      <h2 className="text-3xl font-bold text-brand-900">{listening ? "I am listening…" : title}</h2>
      <p className="text-lg text-slate-700">{hint}</p>

      <div className="grid place-items-center py-4">
        <span className={`relative grid h-28 w-28 place-items-center rounded-full bg-brand-600 text-white ${listening ? "mic-pulse" : ""}`}>
          <Mic size={48} className="relative z-10" aria-hidden="true" />
        </span>
      </div>

      <div className="min-h-[96px] rounded-2xl bg-white p-4 text-left text-xl shadow-card" aria-live="polite">
        {transcript || <span className="text-slate-500">Your words will appear here.</span>}
      </div>

      {error && <p role="alert" className="rounded-xl bg-unsure-soft p-4 text-lg text-unsure">{error}</p>}

      {listening ? (
        <button className="btn-primary" onClick={stop}><Square size={22} aria-hidden="true" /> I am done speaking</button>
      ) : (
        <button className="btn-primary" onClick={start}><RotateCcw size={22} aria-hidden="true" /> Try again</button>
      )}
      <button className="btn-quiet" onClick={cancel}><X size={22} aria-hidden="true" /> Cancel</button>
    </section>
  );
}
