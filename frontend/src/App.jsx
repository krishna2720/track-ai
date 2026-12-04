import { useCallback, useEffect, useRef, useState } from "react";
import { analyze, answerFollowUp as sendFollowUpAnswer, chatWithInvestigator, extractScreenshot } from "./api/client";
import { useSpeechSynthesis } from "./hooks/useSpeechSynthesis";
import { prepareImage } from "./utils/image";
import { buildSpeech } from "./utils/speech";
import { FileText } from "lucide-react";
import Header from "./components/Header";
import Home from "./components/Home";
import VoiceCapture from "./components/VoiceCapture";
import { ReviewScreenshot, ReviewTranscript } from "./components/ReviewStep";
import LoadingView from "./components/LoadingView";
import FollowUp from "./components/FollowUp";
import ResultCard from "./components/ResultCard";
import ErrorView from "./components/ErrorView";
import IncidentTimeline from "./components/IncidentTimeline";
import KrishnaAssistant from "./components/KrishnaAssistant";
import IncidentReport from "./components/IncidentReport";

/**
 * Stages: home -> (listening -> review | preview) -> loading -> [followup -> loading]* -> result | error
 * Voice and screenshot differ ONLY until we have text; after that both call the same analyze().
 */
export default function App() {
  const [stage, setStage] = useState("home");
  const [loadingKind, setLoadingKind] = useState("voice");
  const [text, setText] = useState("");
  const [image, setImage] = useState(null); // { file, url }
  const [conversationId, setConversationId] = useState(null);
  const [followupNumber, setFollowupNumber] = useState(0);
  const [question, setQuestion] = useState("");
  const [userLanguage, setUserLanguage] = useState("English");
  const [speechLanguage, setSpeechLanguage] = useState("en-IN");
  const [result, setResult] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [report, setReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");
  const [error, setError] = useState(null);

  const retryRef = useRef(() => {});
  const fileInput = useRef(null);
  const mainRef = useRef(null);
  const { speaking, speak, cancel } = useSpeechSynthesis();

  // Move focus to the new screen so screen-reader users hear it.
  useEffect(() => { mainRef.current?.focus(); }, [stage]);

  const reset = useCallback(() => {
    cancel();
    if (image) URL.revokeObjectURL(image.url);
    setImage(null); setText(""); setConversationId(null); setFollowupNumber(0);
    setQuestion(""); setUserLanguage("English"); setSpeechLanguage("en-IN");
    setResult(null); setTimeline([]); setReport(null);
    setReportLoading(false); setReportError(""); setError(null);
    setStage("home");
  }, [cancel, image]);

  // The single reasoning call used by every input method.
  const showResponse = useCallback((res) => {
    if (res.conversationId) setConversationId(res.conversationId);
    setUserLanguage(res.userLanguage || "English");
    setSpeechLanguage(res.speechLanguage || "en-IN");
    if (res.type === "followup") {
      setFollowupNumber(res.followupNumber);
      setQuestion(res.question);
      setStage("followup");
      speak(res.question, res.speechLanguage || "en-IN");
    } else {
      setResult(res);
      setTimeline(res.timeline || []);
      setStage("result");
      speak(buildSpeech(res), res.speechLanguage || "en-IN"); // every final answer is spoken
    }
  }, [speak]);

  const runAnalysis = useCallback(async (t, source, kind = "voice") => {
    setLoadingKind(kind); setStage("loading");
    try {
      const res = await analyze({ text: t, source });
      showResponse(res);
    } catch (e) {
      retryRef.current = () => runAnalysis(t, source, kind);
      setError(e); setStage("error");
    }
  }, [showResponse]);

  const submitVoice = (t) => { setText(t); runAnalysis(t, "voice"); };

  const submitScreenshot = async () => {
    setLoadingKind("image"); setStage("loading");
    try {
      const { text: extracted } = await extractScreenshot(await prepareImage(image.file));
      setText(extracted);
      await runAnalysis(extracted, "screenshot", "image");
    } catch (e) {
      retryRef.current = e.code === "unreadable" || e.code === "bad_type" ? () => fileInput.current?.click() : submitScreenshot;
      setError(e); setStage("error");
    }
  };

  const answerFollowUp = async (answer) => {
    const request = async () => {
      setLoadingKind("voice"); setStage("loading");
      try {
        const res = await sendFollowUpAnswer({ conversationId, followupNumber, answer });
        showResponse(res);
      } catch (e) {
        retryRef.current = request;
        setError(e); setStage("error");
      }
    };
    await request();
  };

  const generateReport = async () => {
    if (!conversationId || reportLoading) return;
    setReportLoading(true);
    setReportError("");
    try {
      const response = await chatWithInvestigator(conversationId, "Generate Report");
      setReport(response.report);
      setTimeline(response.timeline);
    } catch (requestError) {
      setReportError(requestError.message || "The report could not be generated. Please try again.");
    } finally {
      setReportLoading(false);
    }
  };

  const readReportAloud = () => {
    if (!report) return;
    speak([report.title, report.reportType, ...report.sections.flatMap((section) => [section.heading, section.content])].join(". "), speechLanguage);
  };

  const onFileChosen = (e) => {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-picking the same file
    if (!file) return;
    if (image) URL.revokeObjectURL(image.url);
    setImage({ file, url: URL.createObjectURL(file) });
    setStage("preview");
  };

  const retryLabel = error && (error.code === "unreadable" || error.code === "bad_type")
    ? "Upload a clearer screenshot" : "Try again";

  return (
    <div className="min-h-screen">
      <Header />
      <input ref={fileInput} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={onFileChosen} />
      <main ref={mainRef} tabIndex={-1} className={`mx-auto px-5 py-8 pb-28 outline-none ${stage === "result" ? "max-w-[1440px]" : "max-w-xl"}`}>
        {stage === "home" && <Home onSpeak={() => { setImage(null); setStage("listening"); }} onUpload={() => fileInput.current?.click()} />}
        {stage === "listening" && (
          <VoiceCapture title="Tell us what happened" hint="For example: my bank called and asked for an OTP."
            onDone={(t) => { setText(t); setStage("review"); }} onCancel={reset} />
        )}
        {stage === "review" && <ReviewTranscript text={text} onConfirm={submitVoice} onRetry={() => setStage("listening")} />}
        {stage === "preview" && image && <ReviewScreenshot url={image.url} onConfirm={submitScreenshot} onChoose={() => fileInput.current?.click()} />}
        {stage === "loading" && <LoadingView kind={loadingKind} />}
        {stage === "followup" && <FollowUp key={followupNumber} question={question} followupNumber={followupNumber}
          userLanguage={userLanguage} speechLanguage={speechLanguage} onAnswer={answerFollowUp}
          onReplay={() => speak(question, speechLanguage)} />}
        {stage === "result" && result && (
          <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_390px]">
            <div className="min-w-0 space-y-5">
              <ResultCard result={result} speaking={speaking}
                onReadAloud={() => speak(buildSpeech(result), result.speechLanguage || "en-IN")} onStop={cancel} onAgain={reset} />
              <IncidentTimeline events={timeline} />
              <section className="rounded-3xl bg-white p-5 shadow-card" aria-labelledby="summary-actions-heading">
                <h2 id="summary-actions-heading" className="text-xl font-bold text-brand-900">Summary Actions</h2>
                <p className="mt-1 text-slate-700">Create a facts-only report from details shared in this session.</p>
                <button className="btn-secondary mt-4" onClick={generateReport} disabled={reportLoading}>
                  <FileText size={22} aria-hidden="true" />
                  {reportLoading ? "Preparing report…" : report ? "Refresh Report" : "Generate Incident Report"}
                </button>
                {reportError && <p className="mt-3 text-red-800" role="alert">{reportError}</p>}
              </section>
              {report && <IncidentReport report={report} onReadAloud={readReportAloud} />}
            </div>
            <KrishnaAssistant
              conversationId={conversationId}
              onReport={setReport}
              onTimelineChange={setTimeline}
            />
          </div>
        )}
        {stage === "error" && error && <ErrorView error={error} retryLabel={retryLabel} onRetry={() => retryRef.current()} onHome={reset} />}
      </main>
    </div>
  );
}
