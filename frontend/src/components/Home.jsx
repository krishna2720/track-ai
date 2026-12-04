import { ImageUp, Mic } from "lucide-react";

export default function Home({ onSpeak, onUpload }) {
  return (
    <section className="space-y-8">
      <div>
        <h1 className="text-4xl font-bold leading-tight text-brand-900">Is this a scam?</h1>
        <p className="mt-3 text-xl text-slate-700">
          Tell us what happened, or show us the message. We will help you check it.
        </p>
      </div>
      <div className="space-y-4">
        <button className="btn-primary min-h-[72px] text-xl" onClick={onSpeak}>
          <Mic size={30} aria-hidden="true" /> Speak about it
        </button>
        <button className="btn-secondary min-h-[72px] text-xl" onClick={onUpload}>
          <ImageUp size={30} aria-hidden="true" /> Upload a screenshot
        </button>
      </div>
      <p className="text-base text-slate-600">
        Messages are sent to Gemini for analysis and kept in server memory for this conversation, not saved to disk by Track AI.
        Never enter an OTP, PIN, password, CVV, or full account number. If you have lost money, call <strong>1930</strong> now.
      </p>
    </section>
  );
}
