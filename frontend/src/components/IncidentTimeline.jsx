import { Clock3 } from "lucide-react";

export default function IncidentTimeline({ events = [] }) {
  return (
    <section className="rounded-3xl bg-white p-6 shadow-card" aria-labelledby="timeline-heading">
      <h2 id="timeline-heading" className="flex items-center gap-2 text-xl font-bold text-brand-900">
        <Clock3 size={22} aria-hidden="true" /> Conversation Timeline
      </h2>
      {events.length ? (
        <ol className="mt-5 space-y-4">
          {events.map((event, index) => {
            const date = new Date(event.timestamp);
            const time = Number.isNaN(date.getTime()) ? "" : date.toLocaleString();
            return (
              <li key={`${event.timestamp}-${index}`} className="relative border-l-2 border-brand-200 pb-1 pl-5 last:border-transparent">
                <span className="absolute -left-[7px] top-1 h-3 w-3 rounded-full bg-brand-600" aria-hidden="true" />
                <p className="font-semibold text-slate-800">{event.title}</p>
                <p className="mt-1 whitespace-pre-wrap break-words text-slate-700">{event.detail}</p>
                {time && <time className="mt-1 block text-sm text-slate-500" dateTime={event.timestamp}>{time}</time>}
              </li>
            );
          })}
        </ol>
      ) : <p className="mt-3 text-slate-600">No conversation details have been recorded.</p>}
    </section>
  );
}
