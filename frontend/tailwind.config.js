/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ['"Noto Sans"', "system-ui", "Segoe UI", "Arial", "sans-serif"] },
      colors: {
        brand: { 50: "#EEF4FF", 100: "#DCE8FF", 600: "#1557C0", 700: "#0F4499", 900: "#0A2A5E" },
        surface: "#F2F5FA",
        scam: { DEFAULT: "#B42318", soft: "#FEF3F2" },
        safe: { DEFAULT: "#05603A", soft: "#ECFDF3" },
        unsure: { DEFAULT: "#93370D", soft: "#FFFAEB" },
      },
      boxShadow: { card: "0 4px 24px rgba(10, 42, 94, 0.08)" },
    },
  },
  plugins: [],
};
