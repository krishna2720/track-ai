import { useEffect, useState } from "react";

const MESSAGES = {
  voice: ["Understanding your message…", "Checking for common scam patterns…", "Analyzing safely…"],
  image: ["Reading your screenshot…", "Understanding your message…", "Checking for common scam patterns…", "Analyzing safely…"],
};

export default function LoadingView({ kind }) {
  const list = MESSAGES[kind] || MESSAGES.voice;
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((n) => Math.min(n + 1, list.length - 1)), 2500);
    return () => clearInterval(t);
  }, [list.length]);

  return (
    <section className="grid place-items-center space-y-6 py-16 text-center" role="status" aria-live="polite">
      <span className="h-16 w-16 animate-spin rounded-full border-4 border-brand-100 border-t-brand-600 motion-reduce:animate-none" aria-hidden="true" />
      <p className="text-2xl font-bold text-brand-900">{list[i]}</p>
      <p className="text-lg text-slate-600">Please wait. This takes a few seconds.</p>
    </section>
  );
}
