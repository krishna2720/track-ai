import { useEffect, useState } from "react";
import { Mic, Volume2 } from "lucide-react";
import VoiceCapture from "./VoiceCapture";

/** One short question. Answer by typing, choosing Yes / No, or speaking. */
export default function FollowUp({ question, followupNumber, onAnswer, onReplay }) {
  const [voice, setVoice] = useState(false);
  const [answer, setAnswer] = useState("");
  useEffect(() => { document.getElementById("followup-q")?.focus(); }, []);

  if (voice) {
    return <VoiceCapture title="Say your answer" hint="Speak clearly, then tap the button." onDone={onAnswer} onCancel={() => setVoice(false)} />;
  }
  return (
    <section className="space-y-6">
      <p className="text-lg font-medium text-brand-700">
        {followupNumber === 2 ? "I need one final detail." : "I need one more detail."}
      </p>
      <h2 id="followup-q" tabIndex={-1} className="text-3xl font-bold leading-snug text-brand-900">{question}</h2>
      <form className="space-y-3" onSubmit={(event) => { event.preventDefault(); onAnswer(answer.trim()); }}>
        <textarea
          className="min-h-[100px] w-full rounded-2xl border-2 border-slate-300 bg-white p-4 text-xl"
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          aria-label="Your answer"
          placeholder="Type your answer here"
        />
        <button className="btn-primary" type="submit" disabled={!answer.trim()}>Submit answer</button>
      </form>
      <div className="grid grid-cols-2 gap-4">
        <button className="btn-primary min-h-[72px] text-2xl" onClick={() => onAnswer("Yes")}>Yes</button>
        <button className="btn-primary min-h-[72px] text-2xl" onClick={() => onAnswer("No")}>No</button>
      </div>
      <button className="btn-secondary" onClick={() => setVoice(true)}><Mic size={22} aria-hidden="true" /> Answer by speaking</button>
      <button className="btn-quiet" onClick={onReplay}><Volume2 size={22} aria-hidden="true" /> Hear the question again</button>
    </section>
  );
}
