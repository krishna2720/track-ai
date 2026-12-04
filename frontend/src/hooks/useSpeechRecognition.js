import { useCallback, useEffect, useRef, useState } from "react";

const ERRORS = {
  "not-allowed": "Microphone is blocked. Please allow microphone access in your browser, then try again.",
  "service-not-allowed": "Microphone is blocked. Please allow microphone access in your browser, then try again.",
  "no-speech": "We did not hear anything. Please tap the button and speak again.",
  "audio-capture": "We could not find a microphone on this device.",
  network: "Voice needs an internet connection. Please try again.",
};
const DEFAULT_LANG = typeof navigator !== "undefined"
  && (navigator.languages || [navigator.language || ""]).some((language) => language.toLowerCase().startsWith("hi"))
  ? "hi-IN"
  : "en-IN";

/**
 * Wraps the browser Web Speech API.
 * onEnd(text) fires when listening stops by itself or via stop(); not after abort().
 */
export function useSpeechRecognition({ lang = DEFAULT_LANG, onEnd } = {}) {
  const SR = typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
  const recRef = useRef(null);
  const textRef = useRef("");
  const abortedRef = useRef(false);
  const onEndRef = useRef(onEnd);
  onEndRef.current = onEnd;

  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState(null);

  const start = useCallback(() => {
    if (!SR) return;
    textRef.current = "";
    abortedRef.current = false;
    setTranscript("");
    setError(null);

    const rec = new SR();
    rec.lang = lang;
    rec.continuous = true;
    rec.interimResults = true;
    rec.onstart = () => setListening(true);
    rec.onresult = (e) => {
      let full = "";
      for (let i = 0; i < e.results.length; i++) full += e.results[i][0].transcript + " ";
      textRef.current = full.trim();
      setTranscript(textRef.current);
    };
    rec.onerror = (e) => {
      if (e.error !== "aborted") setError(ERRORS[e.error] || "Voice did not work. Please try again.");
    };
    rec.onend = () => {
      setListening(false);
      if (!abortedRef.current) onEndRef.current?.(textRef.current.trim());
    };
    recRef.current = rec;
    try { rec.start(); } catch { setError("Voice did not start. Please try again."); }
  }, [SR, lang]);

  const stop = useCallback(() => recRef.current?.stop(), []);
  const abort = useCallback(() => { abortedRef.current = true; recRef.current?.abort(); }, []);
  useEffect(() => abort, [abort]); // clean up on unmount

  return { supported: Boolean(SR), listening, transcript, error, start, stop, abort };
}
