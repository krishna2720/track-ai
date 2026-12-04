import { useCallback, useEffect, useState } from "react";

// Read-aloud helper. Uses the user's language when a matching voice is available.
export function useSpeechSynthesis() {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  const [speaking, setSpeaking] = useState(false);

  const cancel = useCallback(() => {
    if (!supported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }, [supported]);

  const speak = useCallback((text, lang = "en-IN") => {
    if (!supported || !text) return;
    window.speechSynthesis.cancel(); // avoids Chrome's stuck-queue bug
    const u = new SpeechSynthesisUtterance(text);
    const voices = window.speechSynthesis.getVoices();
    const language = lang.toLowerCase().split("-")[0];
    u.voice = voices.find((v) => v.lang.toLowerCase() === lang.toLowerCase())
      || voices.find((v) => v.lang.toLowerCase().startsWith(`${language}-`))
      || null;
    u.lang = lang;
    u.rate = 0.9; // slightly slower for clarity
    u.onstart = () => setSpeaking(true);
    u.onend = () => setSpeaking(false);
    u.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(u);
  }, [supported]);

  useEffect(() => cancel, [cancel]); // stop talking on unmount
  return { supported, speaking, speak, cancel };
}
