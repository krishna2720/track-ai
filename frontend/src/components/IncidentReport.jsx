import { useState } from "react";
import { Clipboard, Download, Share2, Volume2 } from "lucide-react";

function reportText(report) {
  return [
    report.title,
    report.reportType,
    `Classification: ${report.classification}`,
    "",
    ...report.sections.flatMap((section) => [section.heading, section.content, ""]),
  ].join("\n");
}

export default function IncidentReport({ report, onReadAloud }) {
  const [feedback, setFeedback] = useState("");
  const content = reportText(report);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setFeedback("Report copied.");
    } catch {
      setFeedback("Could not copy automatically. Select and copy the report text.");
    }
  };

  const downloadPdf = () => {
    const previousTitle = document.title;
    document.title = "Cyber-Incident-Summary";
    window.print();
    window.setTimeout(() => { document.title = previousTitle; }, 1000);
  };

  const share = async () => {
    try {
      if (navigator.share) {
        await navigator.share({ title: report.title, text: content });
      } else {
        await navigator.clipboard.writeText(content);
        setFeedback("Sharing is not available here. Report copied so you can share it.");
      }
    } catch (error) {
      if (error.name !== "AbortError") setFeedback("Could not share the report from this browser.");
    }
  };

  return (
    <article id="incident-report" className="space-y-5 rounded-3xl bg-white p-6 shadow-card" aria-labelledby="report-title">
      <header>
        <p className="text-sm font-bold uppercase tracking-wide text-brand-700">{report.reportType}</p>
        <h2 id="report-title" className="mt-1 text-2xl font-bold text-brand-900">{report.title}</h2>
        <p className="mt-2 text-slate-700">Classification: <strong>{report.classification}</strong></p>
      </header>

      <div className="space-y-5">
        {report.sections.map((section) => (
          <section key={section.heading} className="break-inside-avoid">
            <h3 className="font-bold text-slate-800">{section.heading}</h3>
            <p className="mt-1 whitespace-pre-wrap break-words leading-relaxed text-slate-700">{section.content}</p>
          </section>
        ))}
      </div>

      <div className="no-print space-y-3 border-t border-slate-200 pt-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <button className="btn-secondary" onClick={copy}><Clipboard size={20} aria-hidden="true" /> Copy Report</button>
          <button className="btn-secondary" onClick={downloadPdf}><Download size={20} aria-hidden="true" /> Download PDF</button>
          <button className="btn-secondary" onClick={onReadAloud}><Volume2 size={20} aria-hidden="true" /> Read Aloud</button>
          <button className="btn-secondary" onClick={share}><Share2 size={20} aria-hidden="true" /> Share</button>
        </div>
        <p className="text-center text-sm text-slate-500">PDF opens the print dialog; choose “Save as PDF”.</p>
        {feedback && <p className="text-center text-sm text-brand-800" role="status">{feedback}</p>}
      </div>
    </article>
  );
}
