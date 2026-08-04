import Link from "next/link";
import { Activity, Orbit } from "lucide-react";
import { HeaderNav } from "@/components/header-nav";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="shell flex flex-col gap-4 py-4 lg:flex-row lg:items-center lg:justify-between">
        <Link className="group flex items-center gap-3" href="/">
          <span className="brand-mark" aria-hidden="true">
            <Orbit size={23} strokeWidth={1.8} />
          </span>
          <span>
            <span className="block text-[11px] font-semibold uppercase tracking-[0.22em] text-cyan-300">Market Lens</span>
            <span className="block text-sm font-semibold text-slate-100">Analiză cote sportive</span>
          </span>
        </Link>
        <HeaderNav />
        <div className="hidden items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/8 px-3 py-2 text-xs text-emerald-200 xl:flex">
          <Activity size={14} />
          Monitorizare Phase 1
        </div>
      </div>
    </header>
  );
}
