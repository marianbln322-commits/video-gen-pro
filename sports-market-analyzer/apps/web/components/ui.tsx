import type { LucideIcon } from "lucide-react";
import { AlertTriangle, DatabaseZap, Info, RefreshCw } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { statusLabel } from "@/lib/labels";

export function SyntheticBadge() {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300/25 bg-amber-300/10 px-2.5 py-1 text-[11px] font-bold uppercase tracking-[0.12em] text-amber-200">
      <DatabaseZap size={13} />
      Date sintetice / Provider mock
    </span>
  );
}

export function SourceStamp({ source }: { source: string }) {
  return (
    <p className="truncate font-mono text-[10px] text-slate-600" title={source}>
      Sursă API: {source}
    </p>
  );
}

export function ResponsibleUseNotice({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`responsible-notice ${compact ? "py-3" : "p-4"}`}>
      <Info className="mt-0.5 shrink-0 text-cyan-300" size={17} />
      <p>
        <strong className="text-slate-200">Utilizare responsabilă:</strong> datele susțin analiza, nu garantează profit și nu declanșează pariuri automate. Orice decizie necesită verificare umană.
      </p>
    </div>
  );
}

export function PageIntro({ eyebrow, title, description, actions }: { eyebrow: string; title: string; description: string; actions?: ReactNode }) {
  return (
    <div className="flex flex-col gap-5 border-b border-white/7 pb-7 lg:flex-row lg:items-end lg:justify-between">
      <div className="max-w-3xl">
        <p className="eyebrow">{eyebrow}</p>
        <h1 className="page-title">{title}</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400 sm:text-base">{description}</p>
      </div>
      {actions && <div className="shrink-0">{actions}</div>}
    </div>
  );
}

export function SectionHeading({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h2 className="text-lg font-semibold tracking-tight text-slate-100">{title}</h2>
        {description && <p className="mt-1 text-sm text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function MetricCard({ label, value, detail, icon: Icon, accent = "cyan" }: { label: string; value: ReactNode; detail: string; icon: LucideIcon; accent?: "cyan" | "violet" | "emerald" | "amber" }) {
  return (
    <article className="metric-card">
      <div className={`metric-icon metric-${accent}`}><Icon size={18} /></div>
      <p className="mt-5 text-[11px] font-bold uppercase tracking-[0.14em] text-slate-500">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight text-white">{value}</p>
      <p className="mt-2 text-xs text-slate-500">{detail}</p>
    </article>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const good = ["healthy", "ok", "upcoming"].includes(status.toLowerCase());
  const waiting = ["not_collected", "pending"].includes(status.toLowerCase());
  return <span className={`status-badge ${good ? "status-good" : waiting ? "status-waiting" : "status-bad"}`}><span className="status-dot" />{statusLabel(status)}</span>;
}

export function Tag({ children, tone = "default" }: { children: ReactNode; tone?: "default" | "cyan" | "amber" | "emerald" }) {
  return <span className={`tag tag-${tone}`}>{children}</span>;
}

export function ErrorState({ title = "Date indisponibile", message, source }: { title?: string; message: string; source?: string }) {
  return (
    <div className="state-panel border-rose-400/15 bg-rose-400/[0.04]">
      <span className="state-icon border-rose-400/20 bg-rose-400/10 text-rose-300"><AlertTriangle size={22} /></span>
      <div>
        <h3 className="font-semibold text-slate-100">{title}</h3>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-400">{message}</p>
        {source && <div className="mt-3"><SourceStamp source={source} /></div>}
      </div>
    </div>
  );
}

export function EmptyState({ title, message, actionHref, actionLabel }: { title: string; message: string; actionHref?: string; actionLabel?: string }) {
  return (
    <div className="state-panel">
      <span className="state-icon"><RefreshCw size={22} /></span>
      <div>
        <h3 className="font-semibold text-slate-100">{title}</h3>
        <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-400">{message}</p>
        {actionHref && actionLabel && <Link className="mt-4 inline-flex text-sm font-semibold text-cyan-300 hover:text-cyan-200" href={actionHref}>{actionLabel} →</Link>}
      </div>
    </div>
  );
}

export function ProgressBar({ value }: { value: number }) {
  const safe = Math.max(0, Math.min(100, value));
  return <div className="progress-track" aria-label={`Acoperire ${safe}%`} role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={safe}><span className="progress-value" style={{ width: `${safe}%` }} /></div>;
}
