"use client";

import { AlertTriangle, RotateCcw } from "lucide-react";
import { useEffect } from "react";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => { console.error(error); }, [error]);

  return (
    <div className="panel mx-auto max-w-2xl p-7 text-center sm:p-10">
      <span className="mx-auto grid size-12 place-items-center rounded-xl border border-rose-400/20 bg-rose-400/10 text-rose-300"><AlertTriangle size={23} /></span>
      <h1 className="mt-5 text-2xl font-semibold text-white">Interfața nu a putut afișa această pagină</h1>
      <p className="mt-3 text-sm leading-6 text-slate-400">Datele nu au fost modificate. Poți încerca din nou; dacă API-ul este oprit, pagina va afișa starea de indisponibilitate când revine.</p>
      <button className="mt-6 inline-flex items-center gap-2 rounded-lg border border-cyan-300/20 bg-cyan-300/10 px-4 py-2 text-sm font-semibold text-cyan-200" onClick={reset} type="button"><RotateCcw size={15} />Reîncearcă</button>
    </div>
  );
}
