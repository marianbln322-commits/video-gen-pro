import type { Metadata } from "next";
import { Ban, Check, Database, Gauge, RadioTower, ShieldCheck, X } from "lucide-react";
import { ErrorState, PageIntro, ProgressBar, SourceStamp, SyntheticBadge, Tag } from "@/components/ui";
import { getProviderCoverage } from "@/lib/api";
import { formatDateTime, formatNumber, titleCase } from "@/lib/format";
import { featureLabel, marketLabel, periodLabel, scopeLabel } from "@/lib/labels";
import type { ProviderCoverage } from "@/lib/types";

export const metadata: Metadata = { title: "Acoperire provider" };
export const dynamic = "force-dynamic";

const capabilityFlags = [
  ["supports_live", "Cote live"],
  ["supports_historical", "Date istorice"],
  ["supports_player_props", "Piețe pe jucători"],
  ["supports_multiple_regions", "Regiuni multiple"],
] as const;

export default async function ProviderCoveragePage() {
  const result = await getProviderCoverage();

  return (
    <div className="space-y-8">
      <PageIntro eyebrow="Transparența sursei" title="Provider Coverage" description="Ce poate livra providerul, ce s-a persistat efectiv și ce rămâne în afara acoperirii Phase 1." actions={<SyntheticBadge />} />
      {!result.ok ? <ErrorState message={result.error} source={result.source} title="Acoperirea nu este disponibilă" /> : <CoverageContent data={result.data} source={result.source} />}
    </div>
  );
}

function CoverageContent({ data, source }: { data: ProviderCoverage; source: string }) {
  const capabilities = data.capabilities;
  return (
    <>
      <section className="grid gap-4 lg:grid-cols-[1.15fr_.85fr]">
        <div className="panel p-5 sm:p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between"><div><p className="eyebrow">Provider activ</p><h2 className="mt-2 font-mono text-3xl font-semibold text-white">{data.provider}</h2><p className="mt-2 text-sm text-slate-500">Ultimul payload: {formatDateTime(data.last_update)}</p></div><Tag tone={data.synthetic_data ? "amber" : "emerald"}>{data.synthetic_data ? "Sintetic" : "Date externe"}</Tag></div>
          <div className="mt-7"><div className="mb-2 flex justify-between text-xs"><span className="text-slate-500">Acoperire piețe declarate / persistate</span><strong className="font-mono text-cyan-200">{data.coverage_percentage.toLocaleString("ro-RO", { maximumFractionDigits: 2 })}%</strong></div><ProgressBar value={data.coverage_percentage} /></div>
          <div className="mt-7 grid grid-cols-2 gap-3 sm:grid-cols-5">
            {[['Case', data.books], ['Sporturi', data.sports], ['Competiții', data.competitions], ['Evenimente', data.events], ['Piețe', data.markets]].map(([label, value]) => <div className="rounded-xl border border-white/7 bg-black/10 p-3" key={String(label)}><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">{label}</p><p className="mt-2 font-mono text-xl text-slate-100">{formatNumber(Number(value))}</p></div>)}
          </div>
        </div>
        <aside className="rounded-2xl border border-rose-300/15 bg-rose-300/[0.045] p-5 sm:p-6">
          <span className="grid size-10 place-items-center rounded-xl border border-rose-300/20 bg-rose-300/8 text-rose-300"><Ban size={19} /></span>
          <h2 className="mt-5 text-lg font-semibold text-rose-100">Casele românești prioritare NU sunt revendicate</h2>
          <p className="mt-3 text-sm leading-6 text-slate-400">Providerul mock nu confirmă disponibilitatea la Superbet, Casa Pariurilor, Fortuna, Betano sau alți operatori reali. Numele de mai jos sunt entități sintetice, nu oferte comerciale.</p>
          <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-rose-300/80">bookmaker_availability_claimed: {String(data.bookmaker_availability_claimed)}</p>
        </aside>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="panel p-5"><div className="flex items-center gap-2"><Database size={17} className="text-cyan-300" /><h2 className="font-semibold text-white">Nume efectiv persistate</h2></div><div className="mt-4 flex flex-wrap gap-2">{data.bookmakers.length ? data.bookmakers.map((book) => <Tag key={book}>{book}</Tag>) : <p className="text-sm text-slate-500">Nicio casă persistată.</p>}</div></div>
        <div className="panel p-5"><div className="flex items-center gap-2"><RadioTower size={17} className="text-violet-300" /><h2 className="font-semibold text-white">Competiții efective</h2></div><div className="mt-4 flex flex-wrap gap-2">{data.competition_names.length ? data.competition_names.map((competition) => <Tag key={competition}>{competition}</Tag>) : <p className="text-sm text-slate-500">Nicio competiție persistată.</p>}</div></div>
      </section>

      <section><div className="mb-4"><p className="eyebrow">Pe sport</p><h2 className="mt-2 text-xl font-semibold text-white">Piețe disponibile și persistate</h2></div>{data.sport_coverage.length ? <div className="grid gap-4 md:grid-cols-2">{data.sport_coverage.map((sport) => <article className="panel p-5" key={sport.sport}><div className="flex items-start justify-between gap-4"><div><h3 className="text-lg font-semibold text-white">{titleCase(sport.sport)}</h3><p className="mt-1 text-xs text-slate-600">{sport.events} evenimente · {sport.competitions} competiții</p></div><span className="font-mono text-lg font-semibold text-cyan-200">{sport.coverage_percentage.toLocaleString("ro-RO")}%</span></div><div className="mt-4"><ProgressBar value={sport.coverage_percentage} /></div><div className="mt-5 grid gap-4 sm:grid-cols-2"><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Suportate</p><div className="mt-2 flex flex-wrap gap-1.5">{sport.supported_markets.map((market) => <Tag key={market}>{marketLabel(market)}</Tag>)}</div></div><div><p className="text-[10px] font-bold uppercase tracking-wider text-slate-600">Persistate</p><div className="mt-2 flex flex-wrap gap-1.5">{sport.persisted_markets.map((market) => <Tag key={market} tone="cyan">{marketLabel(market)}</Tag>)}</div></div></div></article>)}</div> : <p className="panel p-5 text-sm text-slate-500">Nu există acoperire persistată pe sport.</p>}</section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="panel p-5 sm:p-6"><div className="flex items-center gap-2"><ShieldCheck size={18} className="text-emerald-300" /><h2 className="font-semibold text-white">Capabilități declarate</h2></div><div className="mt-5 grid gap-2 sm:grid-cols-2">{capabilityFlags.map(([key, label]) => { const supported = capabilities[key] === true; return <div className="flex items-center gap-2 rounded-lg border border-white/7 p-3 text-sm" key={key}>{supported ? <Check size={15} className="text-emerald-300" /> : <X size={15} className="text-rose-300" />}<span className="text-slate-300">{label}</span><span className="ml-auto text-xs text-slate-600">{supported ? "Da" : "Nu"}</span></div>; })}</div><div className="mt-5 space-y-3 text-xs text-slate-500"><p><strong className="text-slate-400">Perioade:</strong> {(capabilities.periods ?? []).map(periodLabel).join(", ") || "Nedeclarate"}</p><p><strong className="text-slate-400">Decontare:</strong> {(capabilities.settlement_scopes ?? []).map(scopeLabel).join(", ") || "Nedeclarată"}</p><p><strong className="text-slate-400">Cotă API:</strong> {capabilities.quota_requests ?? "Nedeclarată"} cereri / {capabilities.quota_window_seconds ?? "—"} secunde</p></div></div>
        <div className="panel p-5 sm:p-6"><div className="flex items-center gap-2"><Gauge size={18} className="text-amber-300" /><h2 className="font-semibold text-white">Capabilități nesuportate</h2></div><ul className="mt-5 space-y-2">{data.unsupported_features.length ? data.unsupported_features.map((feature) => <li className="flex items-center gap-2 rounded-lg border border-amber-300/10 bg-amber-300/[0.025] p-3 text-sm text-slate-400" key={feature}><X size={14} className="text-amber-300" />{featureLabel(feature)}</li>) : <li className="text-sm text-slate-500">Nicio limitare declarată.</li>}</ul></div>
      </section>

      <section className="panel p-5"><p className="text-xs font-bold uppercase tracking-wider text-slate-600">Tipuri de piață observate</p><div className="mt-3 flex flex-wrap gap-2">{data.market_types.map((market) => <Tag tone="cyan" key={market}>{marketLabel(market)}</Tag>)}</div></section>
      <SourceStamp source={source} />
    </>
  );
}
