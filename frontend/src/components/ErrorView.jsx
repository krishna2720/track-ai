import { TriangleAlert } from "lucide-react";

export default function ErrorView({ error, retryLabel, onRetry, onHome }) {
  return (
    <section className="space-y-6" role="alert">
      <div className="flex items-start gap-4 rounded-2xl bg-unsure-soft p-5 text-unsure">
        <TriangleAlert size={36} className="shrink-0" aria-hidden="true" />
        <p className="text-xl leading-relaxed">{error.message}</p>
      </div>
      <button className="btn-primary" onClick={onRetry}>{retryLabel}</button>
      <button className="btn-quiet" onClick={onHome}>Go to start</button>
    </section>
  );
}
