import { useState } from "react";
import { CircleHelp, Landmark, PhoneCall, RotateCcw, ShieldAlert, ShieldCheck, Square, Volume2 } from "lucide-react";

// Static class names so Tailwind can see them. Colour is never the only signal: label + icon too.
const THEME = {
  SCAM: { Icon: ShieldAlert, band: "bg-scam", bar: "bg-scam", soft: "bg-scam-soft", text: "text-scam" },
  "LOOKS SAFE": { Icon: ShieldCheck, band: "bg-safe", bar: "bg-safe", soft: "bg-safe-soft", text: "text-safe" },
  "NOT SURE": { Icon: CircleHelp, band: "bg-unsure", bar: "bg-unsure", soft: "bg-unsure-soft", text: "text-unsure" },
};

export default function ResultCard({ result, speaking, onReadAloud, onStop, onAgain }) {
  const [showBankGuidance, setShowBankGuidance] = useState(false);
  const t = THEME[result.classification];
  const urgentScam = result.classification === "SCAM" && result.confidence >= 90;
  return (
    <section className="space-y-5">
      <article className="overflow-hidden rounded-3xl bg-white shadow-card">
        {/* 1. Large status card */}
        <div className={`${t.band} flex items-center gap-4 px-6 py-6 text-white`}>
          <t.Icon size={52} strokeWidth={2.2} aria-hidden="true" />
          <h1 className="text-4xl font-bold">{result.classification}</h1>
        </div>

        <div className="space-y-6 p-6">
          {urgentScam && (
            <section className="space-y-4 rounded-2xl border-4 border-red-300 bg-red-50 p-5" aria-labelledby="emergency-heading">
              <h2 id="emergency-heading" className="flex items-center gap-2 text-2xl font-extrabold text-red-900">
                <ShieldAlert size={27} aria-hidden="true" /> High Confidence Scam Detected
              </h2>
              <a className="flex min-h-[64px] items-center justify-center gap-3 rounded-xl bg-red-700 px-5 py-4 text-xl font-bold text-white hover:bg-red-800"
                href="tel:1930">
                <PhoneCall size={24} aria-hidden="true" /> Call 1930 Now
              </a>
              <div className="rounded-xl border border-red-200 bg-white p-4">
                <button className="flex w-full items-center gap-3 text-left text-lg font-bold text-slate-800"
                  aria-expanded={showBankGuidance} onClick={() => setShowBankGuidance((value) => !value)}>
                  <Landmark size={23} aria-hidden="true" /> Contact Your Bank
                  <span className="ml-auto text-sm">{showBankGuidance ? "Hide" : "Show guidance"}</span>
                </button>
                {showBankGuidance && (
                  <p className="mt-3 leading-relaxed text-slate-700">
                    Call your bank using the official customer care number listed on your passbook or official website.
                    Never use a number sent by the suspicious caller or message.
                  </p>
                )}
              </div>
            </section>
          )}

          {/* 2. Confidence */}
          <div>
            <p className="text-lg font-bold text-slate-700">Confidence: <span className={t.text}>{result.confidence}%</span></p>
            <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-200" role="presentation">
              <div className={`${t.bar} h-full rounded-full`} style={{ width: `${result.confidence}%` }} />
            </div>
          </div>

          {/* 3. One clear reason */}
          <div>
            <h2 className="text-lg font-bold text-slate-700">Why</h2>
            <p className="mt-1 text-xl leading-relaxed">{result.reason}</p>
          </div>

          {/* 4. What to do next */}
          <div className={`${t.soft} rounded-2xl p-5`}>
            <h2 className="text-lg font-bold text-slate-800">What you should do</h2>
            <ul className="mt-2 list-disc space-y-2 pl-6 text-xl leading-relaxed">
              {result.actions.map((a) => <li key={a}>{a}</li>)}
            </ul>
          </div>

          <div>
            <h2 className="text-lg font-bold text-slate-700">Official Guidance</h2>
            <ul className="mt-2 space-y-3">
              {result.officialResources.map((resource) => (
                <li key={resource.url}>
                  <a
                    className="text-lg font-semibold text-brand-700 underline underline-offset-2"
                    href={resource.url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {resource.title}
                  </a>
                  <p className="break-all text-sm text-slate-600">{resource.url}</p>
                </li>
              ))}
            </ul>
          </div>

          {/* 6. Read aloud */}
          {speaking ? (
            <button className="btn-secondary" onClick={onStop}><Square size={22} aria-hidden="true" /> Stop reading</button>
          ) : (
            <button className="btn-secondary" onClick={onReadAloud}><Volume2 size={22} aria-hidden="true" /> Read aloud</button>
          )}
        </div>
      </article>
      <button className="btn-primary" onClick={onAgain}><RotateCcw size={22} aria-hidden="true" /> Check something else</button>
    </section>
  );
}
