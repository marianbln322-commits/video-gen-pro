import { Activity, ArrowUpRight, CalendarDays, CircleGauge, Database, Layers3, Radio, Trophy, Users } from "lucide-react";
import Link from "next/link";
import { EventFilters } from "@/components/event-filters";
import { EventsView } from "@/components/events-view";
import { ErrorState, MetricCard, PageIntro, SectionHeading, SourceStamp, StatusBadge, SyntheticBadge, Tag } from "@/components/ui";
import { getDashboard, getEvents, getProviderStatus } from "@/lib/api";
import { formatDateTime, formatNumber, toSportKey } from "@/lib/format";
import type { EventWindow } from "@/lib/types";

export const dynamic = "force-dynamic";

function normalizeWindow(value?: string): EventWindow {
  return value === "next_24h" ? "next_24h" : "today";
}

export default async function DashboardPage({ searchParams }: { searchParams: Promise<{ window?: string; sport?: string }> }) {
  const query = await searchParams;
  const window = normalizeWindow(query.window);
  const sport = query.sport;
  const eventsPromise = getEvents(window, sport);
  const allEventsPromise = sport ? getEvents(window) : eventsPromise;
  const [dashboard, providerStatus, events, allEvents] = await Promise.all([
    getDashboard(),
    getProviderStatus(),
    eventsPromise,
    allEventsPromise,
  ]);

  const sports = allEvents.ok ? [...new Set(allEvents.data.map((event) => event.sport))].sort() : [];
  const metrics = dashboard.ok ? dashboard.data : null;
  const statuses = providerStatus.ok ? providerStatus.data : [];
  const primaryStatus = statuses[0];

  return (
    <div className="space-y-10">
      <PageIntro
        eyebrow="Centru operațional"
        title="Semnal clar într-o piață zgomotoasă."
        description="Monitorizează acoperirea, prospețimea cotelor și rezultatele analitice într-un singur spațiu. Datele Phase 1 sunt demonstrative și complet trasabile."
        actions={<SyntheticBadge />}
      />

      {!dashboard.ok && <ErrorState message={dashboard.error} source={dashboard.source} title="Rezumatul nu este disponibil" />}

      <section aria-label="Indicatori principali" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <MetricCard accent="cyan" detail="Evenimente viitoare înregistrate" icon={CalendarDays} label="Evenimente" value={metrics ? formatNumber(metrics.upcoming_events) : "—"} />
        <MetricCard accent="violet" detail="Case active în setul de date" icon={Users} label="Case de pariuri" value={metrics ? formatNumber(metrics.bookmakers) : "—"} />
        <MetricCard accent="emerald" detail="Discipline monitorizate" icon={Trophy} label="Sporturi" value={metrics ? formatNumber(metrics.sports) : "—"} />
        <MetricCard accent="amber" detail="Competiții persistate" icon={Layers3} label="Competiții" value={metrics ? formatNumber(metrics.competitions) : "—"} />
        <MetricCard accent="cyan" detail="Necesită întotdeauna revizuire" icon={CircleGauge} label="Oportunități active" value={metrics ? formatNumber(metrics.active_opportunities) : "—"} />
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.35fr_.65fr]">
        <div className="panel p-5 sm:p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <p className="eyebrow">Ingestie date</p>
              <h2 className="mt-2 text-xl font-semibold text-white">Provider, cotă și polling</h2>
              <p className="mt-2 text-sm text-slate-500">Starea colectării, latența și limitele declarate de sursă.</p>
            </div>
            {metrics && <StatusBadge status={metrics.provider_status} />}
          </div>
          {providerStatus.ok ? (
            statuses.length > 0 ? (
              <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {statuses.map((item) => (
                  <div className="rounded-xl border border-white/7 bg-black/10 p-4" key={item.provider}>
                    <div className="flex items-center justify-between gap-2"><span className="font-mono text-xs font-bold uppercase text-cyan-300">{item.provider}</span><StatusBadge status={item.status} /></div>
                    <dl className="mt-4 space-y-2 text-xs">
                      <div className="flex justify-between gap-3"><dt className="text-slate-600">Latență</dt><dd className="font-mono text-slate-300">{item.latency_ms === null ? "—" : `${item.latency_ms} ms`}</dd></div>
                      <div className="flex justify-between gap-3"><dt className="text-slate-600">Cotă rămasă</dt><dd className="font-mono text-slate-300">{item.quota_remaining ?? "Nedeclarată"}</dd></div>
                      <div className="flex justify-between gap-3"><dt className="text-slate-600">Eșecuri</dt><dd className="font-mono text-slate-300">{item.consecutive_failures}</dd></div>
                    </dl>
                  </div>
                ))}
                <div className="rounded-xl border border-white/7 bg-black/10 p-4 sm:col-span-1 lg:col-span-3">
                  <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-400"><Radio size={14} className="text-violet-300" />Fereastră polling</div>
                  <p className="mt-3 text-sm text-slate-300">Următoarea colectare: <strong>{formatDateTime(primaryStatus?.next_due_at)}</strong></p>
                  <p className="mt-1 text-xs text-slate-600">Ultimul payload: {formatDateTime(primaryStatus?.last_payload_at)}</p>
                </div>
              </div>
            ) : <p className="mt-6 text-sm text-slate-500">Providerul nu a înregistrat încă o rundă de colectare.</p>
          ) : <div className="mt-6"><ErrorState message={providerStatus.error} source={providerStatus.source} /></div>}
          <div className="mt-5"><SourceStamp source={providerStatus.source} /></div>
        </div>

        <aside className="panel flex flex-col justify-between p-5 sm:p-6">
          <div>
            <span className="grid size-10 place-items-center rounded-xl border border-cyan-300/15 bg-cyan-300/7 text-cyan-300"><Database size={18} /></span>
            <p className="eyebrow mt-5">Prospețime set date</p>
            <p className="mt-2 text-2xl font-semibold tracking-tight text-white">{formatDateTime(metrics?.latest_provider_update)}</p>
            <p className="mt-2 text-sm leading-6 text-slate-500">Ora afișată în Europe/Bucharest. O actualizare recentă nu validează disponibilitatea comercială a unei cote.</p>
          </div>
          <Link className="mt-7 inline-flex items-center gap-2 text-sm font-semibold text-cyan-300 hover:text-cyan-200" href="/provider-coverage">Vezi acoperirea completă <ArrowUpRight size={16} /></Link>
        </aside>
      </section>

      <section>
        <SectionHeading title={window === "today" ? "Evenimentele de astăzi" : "Evenimente în următoarele 24h"} description="Start și actualizări în ora Bucureștiului; cotele sunt zecimale." action={<Tag tone="cyan"><Activity size={12} /> Sursă: provider mock</Tag>} />
        <EventFilters basePath="/" sport={sport} sports={sports} window={window} />
        <div className="mt-4">
          {events.ok ? <EventsView events={events.data} /> : <ErrorState message={events.error} source={events.source} title="Evenimentele nu pot fi încărcate" />}
        </div>
        <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <SourceStamp source={events.source} />
          {sport && <p className="text-xs text-slate-600">Filtru API: <span className="font-mono text-slate-400">{toSportKey(sport)}</span></p>}
        </div>
      </section>
    </div>
  );
}
