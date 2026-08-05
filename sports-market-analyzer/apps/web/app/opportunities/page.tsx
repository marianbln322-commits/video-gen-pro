import type { Metadata } from "next";
import { ArrowUpRight, Eye, Scale } from "lucide-react";
import Link from "next/link";
import { EmptyState, ErrorState, PageIntro, SourceStamp, SyntheticBadge, Tag } from "@/components/ui";
import { getOpportunities } from "@/lib/api";
import { formatDateTime, formatOdds, formatPercent, titleCase } from "@/lib/format";
import { marketLabel } from "@/lib/labels";

export const metadata: Metadata = { title: "Oportunități analitice" };
export const dynamic = "force-dynamic";

function componentValue(value: unknown): string {
  if (typeof value === "number") return value.toLocaleString("ro-RO", { maximumFractionDigits: 4 });
  if (typeof value === "string" || typeof value === "boolean") return String(value);
  return JSON.stringify(value);
}

export default async function OpportunitiesPage() {
  const result = await getOpportunities();

  return (
    <div className="space-y-8">
      <PageIntro eyebrow="Analiză transparentă" title="Oportunități de revizuit" description="Semnale calculate din consens, edge și calitatea datelor. Nu sunt recomandări, promisiuni de câștig sau instrucțiuni de pariere." actions={<SyntheticBadge />} />
      <div className="rounded-xl border border-cyan-300/15 bg-cyan-300/[0.035] p-4 text-sm leading-6 text-slate-400"><div className="flex items-start gap-3"><Scale className="mt-0.5 shrink-0 text-cyan-300" size={18} /><p><strong className="text-slate-200">Interpretare:</strong> EV, edge și scorul sunt estimări de model pe date sintetice. Revizuirea este obligatorie; nicio miză în RON nu este calculată și niciun profit nu este garantat.</p></div></div>
      {!result.ok ? <ErrorState message={result.error} source={result.source} title="Semnalele sunt indisponibile" /> : result.data.length === 0 ? <EmptyState title="Nicio oportunitate activă" message="Analiza nu a produs semnale active în intervalul curent. Aceasta este o stare validă; interfața nu inventează recomandări când pragurile nu sunt îndeplinite." actionHref="/events" actionLabel="Explorează evenimentele" /> : (
        <div className="grid gap-4">
          {result.data.map((item) => (
            <article className="panel p-5 sm:p-6" key={item.id}>
              <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">
                <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><Tag tone="cyan">{item.sport}</Tag><Tag>{item.competition}</Tag>{item.review_required && <Tag tone="amber"><Eye size={12} /> Revizuire obligatorie</Tag>}</div><Link className="mt-3 inline-flex items-center gap-2 text-lg font-semibold text-white hover:text-cyan-200" href={`/events/${item.event_id}`}>{item.event}<ArrowUpRight size={16} /></Link><p className="mt-2 text-sm text-slate-500">{item.bookmaker} · {marketLabel(item.market_type)} · <strong className="text-slate-300">{item.selection}</strong></p><p className="mt-2 text-xs text-slate-600">Start {formatDateTime(item.starts_at)} · observat {formatDateTime(item.last_seen_at)}</p></div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 xl:min-w-[470px]">
                  <div className="rounded-xl border border-white/7 bg-black/10 p-3"><p className="text-[10px] uppercase tracking-wider text-slate-600">Cotă</p><p className="mt-2 font-mono text-xl text-white">{formatOdds(item.decimal_odds)}</p></div>
                  <div className="rounded-xl border border-white/7 bg-black/10 p-3"><p className="text-[10px] uppercase tracking-wider text-slate-600">EV estimat</p><p className="mt-2 font-mono text-xl text-cyan-200">{formatPercent(item.expected_value)}</p></div>
                  <div className="rounded-xl border border-white/7 bg-black/10 p-3"><p className="text-[10px] uppercase tracking-wider text-slate-600">Edge</p><p className="mt-2 font-mono text-xl text-violet-200">{formatPercent(item.edge)}</p></div>
                  <div className="rounded-xl border border-white/7 bg-black/10 p-3"><p className="text-[10px] uppercase tracking-wider text-slate-600">Scor</p><p className="mt-2 font-mono text-xl text-amber-200">{Number(item.score).toLocaleString("ro-RO", { maximumFractionDigits: 3 })}</p></div>
                </div>
              </div>
              <div className="mt-5 border-t border-white/7 pt-4"><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Componente scor · probabilitate consens {formatPercent(item.consensus_probability)}</p><div className="mt-3 flex flex-wrap gap-2">{Object.entries(item.score_components).map(([key, value]) => <Tag key={key}>{titleCase(key)}: <span className="ml-1 font-mono text-slate-300">{componentValue(value)}</span></Tag>)}</div></div>
            </article>
          ))}
        </div>
      )}
      <SourceStamp source={result.source} />
    </div>
  );
}
