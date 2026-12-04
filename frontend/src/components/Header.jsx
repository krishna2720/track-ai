import { ShieldCheck } from "lucide-react";

// Branding only: not a navigation bar.
export default function Header() {
  return (
    <header className="bg-brand-900 text-white">
      <div className="mx-auto flex max-w-xl items-center gap-4 px-5 py-4">
        <span className="grid h-12 w-12 place-items-center rounded-xl bg-white text-brand-700" aria-hidden="true">
          <ShieldCheck size={30} strokeWidth={2.4} />
        </span>
        <div>
          <p className="text-2xl font-bold leading-tight">Track AI</p>
          <p className="text-sm text-brand-100">Understand. Verify. Protect.</p>
        </div>
      </div>
    </header>
  );
}
