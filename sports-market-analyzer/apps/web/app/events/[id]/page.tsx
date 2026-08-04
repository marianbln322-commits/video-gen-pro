import type { Metadata } from "next";
import { AlertTriangle, ArrowLeft, CalendarClock, DatabaseZap, ShieldAlert } from "lucide-react";
import Link from "next/link";
import { ErrorState, PageIntro, SourceStamp, StatusBadge, SyntheticBadge, Tag } from "@/components/ui";
import { getEvent } from "@/lib/api";
import { asNumber, formatDateTime, formatLine, formatOdds, formatPercent } from "@/lib/format";
import { marketLabel, periodLabel, scopeLabel } from "@/lib/labels";
import type { Market } from "@/lib/types";

export const metadata: Metadata = { title: "Detaliu eveniment" };
export const dynamic = "force-dynamic";

export default async function EventDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const result = await getEvent(id);

  if (!result.ok) {
    return (
      <div className="space-y-6">
        <Link className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-cyan-300" href="/events"><ArrowLeft size={15} />Înapoi la evenimente</Link>
        <ErrorState message={result.status === 404 ? "Evenimentul cerut nu există sau nu mai este disponibil în setul curent." : result.error} source={result.source} title={result.status === 404 ? "Eveniment negăsit" : "Detaliul este indisponibil"} />
      </div>
    );
  }

  const event = result.data;
  const groups = event.markets.reduce<Record<string, Market[]>>((accumulator, market) => {
    (accumulator[market.market_type] ??= []).push(market);
    return accumulator;
  }, {});
  const suspendedCount = event.markets.flatMap((market) => market.selections).filter((selection) => selection.suspended).length;
  const lowConfidence = asNumber(event.mapping_confidence) < 0.9;

  return (
    <div className="space-y-8">
      <Link className="inline-flex items-center gap-2 text-sm text-slate-400 hover:text-cyan-300" href="/events"><ArrowLeft size={15} />Înapoi la evenimente</Link>
      <PageIntro eyebrow={`${event.sport} · ${event.competition}`} title={event.name} description={`Start: ${formatDateTime(event.starts_at)} · Ora Bucureștiului`} actions={<div className="flex flex-wrap gap-2"><StatusBadge status={event.status} /><SyntheticBadge /></div>} />

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="panel p-4"><p className="text-xs uppercase tracking-wider text-slate-600">Case curente</p><p className="mt-2 font-mono text-2xl text-white">{event.bookmaker_count}</p></div>
        <div className="panel p-4"><p className="text-xs uppercase tracking-wider text-slate-600">Tipuri de piață</p><p className="mt-2 font-mono text-2xl text-white">{event.market_types.length}</p></div>
        <div className="panel p-4"><p className="text-xs uppercase tracking-wider text-slate-600">Încredere mapare</p><p className="mt-2 font-mono text-2xl text-white">{formatPercent(event.mapping_confidence)}</p></div>
        <div className="panel p-4"><p className="text-xs uppercase tracking-wider text-slate-600">Ultima cotă</p><p className="mt-2 text-sm font-semibold text-white">{formatDateTime(event.last_update)}</p></div>
      </section>

      <section className="rounded-xl border border-amber-300/15 bg-amber-300/[0.045] p-4">
        <div className="flex items-start gap-3"><ShieldAlert className="mt-0.5 shrink-0 text-amber-300" size={18} /><div><h2 className="font-semibold text-amber-100">Avertismente privind datele</h2><ul className="mt-2 space-y-1 text-sm leading-6 text-slate-400"><li>• Date sintetice de la providerul mock; disponibilitatea la case reale nu este confirmată.</li>{lowConfidence && <li>• Încrederea mapării este sub pragul de 90%; verifică participanții manual.</li>}{suspendedCount > 0 && <li>• {suspendedCount} selecții sunt suspendate și nu trebuie considerate disponibile.</li>}<li>• Timestamp-urile indică observația providerului, nu garantarea cotei în acest moment.</li></ul></div></div>
      </section>

      {Object.keys(groups).length === 0 ? (
        <div className="panel p-6 text-center"><DatabaseZap className="mx-auto text-slate-600" size={25} /><h2 className="mt-3 font-semibold text-white">Nu există cote curente</h2><p className="mt-2 text-sm text-slate-500">Evenimentul există, dar providerul nu a persistat încă piețe cu selecții curente.</p></div>
      ) : (
        <div className="space-y-8">
          {Object.entries(groups).map(([marketType, markets]) => (
            <section key={marketType}>
              <div className="mb-4 flex items-center justify-between border-b border-white/7 pb-3"><div><p className="eyebrow">Piață</p><h2 className="mt-1 text-xl font-semibold text-white">{marketLabel(marketType)}</h2></div><Tag tone="cyan">{markets.length} {markets.length === 1 ? "casă" : "case"}</Tag></div>
              <div className="grid gap-4 xl:grid-cols-2">
                {markets.map((market) => (
                  <article className="panel overflow-hidden" key={market.id}>
                    <header className="flex flex-col gap-3 border-b border-white/7 bg-white/[0.015] p-4 sm:flex-row sm:items-center sm:justify-between">
                      <div><p className="font-semibold text-slate-100">{market.bookmaker}</p><p className="mt-1 text-xs text-slate-600">{periodLabel(market.period)} · {scopeLabel(market.settlement_scope)}</p></div>
                      <div className="flex gap-2"><Tag>Linie: {formatLine(market.line)}</Tag></div>
                    </header>
                    <div className="divide-y divide-white/7">
                      {market.selections.map((selection) => (
                        <div className="grid grid-cols-[1fr_auto] items-center gap-4 p-4" key={selection.selection_id}>
                          <div><div className="flex flex-wrap items-center gap-2"><p className="text-sm font-medium text-slate-200">{selection.selection}</p>{selection.suspended && <Tag tone="amber">Suspendată</Tag>}</div><p className="mt-1.5 flex items-center gap-1.5 text-[11px] text-slate-600"><CalendarClock size={12} />{formatDateTime(selection.provider_timestamp)}</p></div>
                          <div className="text-right"><p className={`font-mono text-xl font-semibold ${selection.suspended ? "text-slate-600 line-through" : "text-cyan-200"}`}>{formatOdds(selection.decimal_odds)}</p><p className="mt-1 text-[10px] uppercase tracking-wider text-slate-600">Cotă zecimală</p></div>
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      <div className="flex items-start gap-2 border-t border-white/7 pt-5 text-xs leading-5 text-slate-600"><AlertTriangle className="mt-0.5 shrink-0" size={14} /><p>Această pagină prezintă observații de piață, nu recomandări. Nu este calculată nicio miză în RON și nu se transmite niciun pariu.</p></div>
      <SourceStamp source={result.source} />
    </div>
  );
}
