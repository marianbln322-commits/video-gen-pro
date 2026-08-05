import type { Metadata } from "next";
import { ListFilter } from "lucide-react";
import { EventFilters } from "@/components/event-filters";
import { EventsView } from "@/components/events-view";
import { ErrorState, PageIntro, SourceStamp, SyntheticBadge, Tag } from "@/components/ui";
import { getEvents } from "@/lib/api";
import type { EventWindow } from "@/lib/types";

export const metadata: Metadata = { title: "Evenimente" };
export const dynamic = "force-dynamic";

function normalizeWindow(value?: string): EventWindow {
  return value === "next_24h" ? "next_24h" : "today";
}

export default async function EventsPage({ searchParams }: { searchParams: Promise<{ window?: string; sport?: string }> }) {
  const query = await searchParams;
  const window = normalizeWindow(query.window);
  const sport = query.sport;
  const eventsPromise = getEvents(window, sport);
  const allEventsPromise = sport ? getEvents(window) : eventsPromise;
  const [events, allEvents] = await Promise.all([eventsPromise, allEventsPromise]);
  const sports = allEvents.ok ? [...new Set(allEvents.data.map((event) => event.sport))].sort() : [];

  return (
    <div className="space-y-8">
      <PageIntro eyebrow="Piață curentă" title="Evenimente monitorizate" description="Explorează evenimentele viitoare și piețele persistate, fără agregări opace și fără recomandări automate." actions={<SyntheticBadge />} />
      <section className="panel p-4 sm:p-5">
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-200"><ListFilter size={16} className="text-cyan-300" />Filtre URL</div>
          <Tag tone="cyan">{window === "today" ? "Fereastră: astăzi" : "Fereastră: 24h"}</Tag>
        </div>
        <EventFilters sport={sport} sports={sports} window={window} />
      </section>
      <section>
        <div className="mb-4 flex items-center justify-between gap-4"><p className="text-sm text-slate-500">{events.ok ? `${events.data.length} evenimente afișate` : "Rezultate indisponibile"}</p><p className="text-xs text-slate-600">Europe/Bucharest · cote zecimale</p></div>
        {events.ok ? <EventsView events={events.data} /> : <ErrorState message={events.error} source={events.source} title="Lista de evenimente este indisponibilă" />}
        <div className="mt-3"><SourceStamp source={events.source} /></div>
      </section>
    </div>
  );
}
