import { useEffect, useState } from "react";
import { Mic, Volume2 } from "lucide-react";
import VoiceCapture from "./VoiceCapture";

/** One short question. Answer with Yes / No buttons or by voice. */
export default function FollowUp({ question, onAnswer, onReplay }) {
  const [voice, setVoice] = useState(false);
  useEffect(() => { document.getElementById("followup-q")?.focus(); }, []);

  if (voice) {
    return <VoiceCapture title="Say your answer" hint="Speak clearly, then tap the button." onDone={onAnswer} onCancel={() => setVoice(false)} />;
  }
  return (
    <section className="space-y-6">
      <p className="text-lg font-medium text-brand-700">One quick question</p>
      <h2 id="followup-q" tabIndex={-1} className="text-3xl font-bold leading-snug text-brand-900">{question}</h2>
      <div className="grid grid-cols-2 gap-4">
        <button className="btn-primary min-h-[72px] text-2xl" onClick={() => onAnswer("Yes")}>Yes</button>
        <button className="btn-primary min-h-[72px] text-2xl" onClick={() => onAnswer("No")}>No</button>
      </div>
      <button className="btn-secondary" onClick={() => setVoice(true)}><Mic size={22} aria-hidden="true" /> Answer by speaking</button>
      <button className="btn-quiet" onClick={onReplay}><Volume2 size={22} aria-hidden="true" /> Hear the question again</button>
    </section>
  );
}
