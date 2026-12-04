import { useCallback, useEffect, useRef, useState } from "react";
import { analyze, extractScreenshot } from "./api/client";
import { useSpeechSynthesis } from "./hooks/useSpeechSynthesis";
import { prepareImage } from "./utils/image";
import { buildSpeech } from "./utils/speech";
import Header from "./components/Header";
import Home from "./components/Home";
import VoiceCapture from "./components/VoiceCapture";
import { ReviewScreenshot, ReviewTranscript } from "./components/ReviewStep";
import LoadingView from "./components/LoadingView";
import FollowUp from "./components/FollowUp";
import ResultCard from "./components/ResultCard";
import ErrorView from "./components/ErrorView";

/**
 * Stages: home -> (listening -> review | preview) -> loading -> [followup -> loading]* -> result | error
 * Voice and screenshot differ ONLY until we have text; after that both call the same analyze().
 */
export default function App() {
  const [stage, setStage] = useState("home");
  const [loadingKind, setLoadingKind] = useState("voice");
  const [text, setText] = useState("");
  const [image, setImage] = useState(null); // { file, url }
  const [history, setHistory] = useState([]);
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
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
    setImage(null); setText(""); setHistory([]); setQuestion(""); setResult(null); setError(null);
    setStage("home");
  }, [cancel, image]);

  // The single reasoning call used by every input method.
  const runAnalysis = useCallback(async (t, source, hist) => {
    setLoadingKind("voice"); setStage("loading");
    try {
      const res = await analyze({ text: t, source, history: hist });
      if (res.type === "followup") {
        setQuestion(res.question); setStage("followup"); speak(res.question);
      } else {
        setResult(res); setStage("result"); speak(buildSpeech(res)); // every final answer is spoken
      }
    } catch (e) {
      retryRef.current = () => runAnalysis(t, source, hist);
      setError(e); setStage("error");
    }
  }, [speak]);

  const submitVoice = (t) => { setText(t); setHistory([]); runAnalysis(t, "voice", []); };

  const submitScreenshot = async () => {
    setLoadingKind("image"); setStage("loading");
    try {
      const { text: extracted } = await extractScreenshot(await prepareImage(image.file));
      setText(extracted); setHistory([]);
      await runAnalysis(extracted, "screenshot", []);
    } catch (e) {
      retryRef.current = e.code === "unreadable" || e.code === "bad_type" ? () => fileInput.current?.click() : submitScreenshot;
      setError(e); setStage("error");
    }
  };

  const answerFollowUp = (answer) => {
    const next = [...history, { question, answer }];
    setHistory(next);
    runAnalysis(text, image ? "screenshot" : "voice", next);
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
      <main ref={mainRef} tabIndex={-1} className="mx-auto max-w-xl px-5 py-8 outline-none">
        {stage === "home" && <Home onSpeak={() => { setImage(null); setStage("listening"); }} onUpload={() => fileInput.current?.click()} />}
        {stage === "listening" && (
          <VoiceCapture title="Tell us what happened" hint="For example: my bank called and asked for an OTP."
            onDone={(t) => { setText(t); setStage("review"); }} onCancel={reset} />
        )}
        {stage === "review" && <ReviewTranscript text={text} onConfirm={submitVoice} onRetry={() => setStage("listening")} />}
        {stage === "preview" && image && <ReviewScreenshot url={image.url} onConfirm={submitScreenshot} onChoose={() => fileInput.current?.click()} />}
        {stage === "loading" && <LoadingView kind={loadingKind} />}
        {stage === "followup" && <FollowUp key={history.length} question={question} onAnswer={answerFollowUp} onReplay={() => speak(question)} />}
        {stage === "result" && result && (
          <ResultCard result={result} speaking={speaking} onReadAloud={() => speak(buildSpeech(result))} onStop={cancel} onAgain={reset} />
        )}
        {stage === "error" && error && <ErrorView error={error} retryLabel={retryLabel} onRetry={() => retryRef.current()} onHome={reset} />}
      </main>
    </div>
  );
}
