import { ArrowUpRight, Clock3 } from "lucide-react";
import Link from "next/link";
import { formatDateTime, formatEventStart } from "@/lib/format";
import { marketLabel } from "@/lib/labels";
import type { EventSummary } from "@/lib/types";
import { EmptyState, Tag } from "@/components/ui";

export function EventsView({ events }: { events: EventSummary[] }) {
  if (events.length === 0) {
    return <EmptyState title="Niciun eveniment în interval" message="Providerul nu a returnat evenimente viitoare pentru filtrele selectate. Încearcă următoarele 24 de ore sau elimină filtrul de sport." />;
  }

  return (
    <>
      <div className="table-shell hidden md:block">
        <table className="data-table">
          <thead><tr><th>Sport / competiție</th><th>Eveniment</th><th>Start București</th><th>Case</th><th>Piețe</th><th>Ultima actualizare</th><th><span className="sr-only">Detalii</span></th></tr></thead>
          <tbody>
            {events.map((event) => {
              const start = formatEventStart(event.starts_at);
              return (
                <tr key={event.id}>
                  <td><span className="font-medium text-slate-200">{event.sport}</span><span className="cell-subtitle">{event.competition}</span></td>
                  <td><Link className="event-link" href={`/events/${event.id}`}>{event.name}</Link></td>
                  <td><span className="font-mono text-sm text-slate-200">{start.time}</span><span className="cell-subtitle capitalize">{start.day} · EET/EEST</span></td>
                  <td><span className="font-mono text-slate-200">{event.bookmaker_count}</span></td>
                  <td><div className="flex max-w-xs flex-wrap gap-1.5">{event.market_types.slice(0, 3).map((market) => <Tag key={market}>{marketLabel(market)}</Tag>)}{event.market_types.length > 3 && <Tag tone="cyan">+{event.market_types.length - 3}</Tag>}</div></td>
                  <td><span className="text-xs text-slate-400">{formatDateTime(event.last_update)}</span></td>
                  <td><Link aria-label={`Deschide ${event.name}`} className="icon-link" href={`/events/${event.id}`}><ArrowUpRight size={17} /></Link></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="grid gap-3 md:hidden">
        {events.map((event) => {
          const start = formatEventStart(event.starts_at);
          return (
            <Link className="mobile-event-card" href={`/events/${event.id}`} key={event.id}>
              <div className="flex items-start justify-between gap-4"><div><p className="text-xs font-semibold text-cyan-300">{event.sport} · {event.competition}</p><h3 className="mt-1.5 font-semibold text-slate-100">{event.name}</h3></div><ArrowUpRight className="shrink-0 text-slate-500" size={18} /></div>
              <div className="mt-4 flex items-center gap-2 text-sm text-slate-300"><Clock3 size={15} className="text-slate-500" /><span className="font-mono">{start.time}</span><span className="text-slate-600">·</span><span className="capitalize text-slate-500">{start.day}</span></div>
              <div className="mt-4 flex flex-wrap gap-2"><Tag tone="cyan">{event.bookmaker_count} case</Tag>{event.market_types.slice(0, 2).map((market) => <Tag key={market}>{marketLabel(market)}</Tag>)}{event.market_types.length > 2 && <Tag tone="cyan">+{event.market_types.length - 2}</Tag>}</div>
              <p className="mt-3 border-t border-white/7 pt-3 text-[11px] text-slate-600">Ultima actualizare: <span className="text-slate-400">{formatDateTime(event.last_update)}</span></p>
            </Link>
          );
        })}
      </div>
    </>
  );
}
