import Link from "next/link";
import type { EventWindow } from "@/lib/types";
import { toSportKey } from "@/lib/format";

function filterHref(basePath: string, window: EventWindow, sport?: string) {
  const params = new URLSearchParams({ window });
  if (sport) params.set("sport", sport);
  return `${basePath}?${params.toString()}`;
}

export function EventFilters({ window, sport, sports, basePath = "/events" }: { window: EventWindow; sport?: string; sports: string[]; basePath?: string }) {
  return (
    <div className="space-y-3">
      <div className="filter-row" aria-label="Interval evenimente">
        <Link className={`filter-button ${window === "today" ? "filter-active" : ""}`} href={filterHref(basePath, "today", sport)}>Astăzi</Link>
        <Link className={`filter-button ${window === "next_24h" ? "filter-active" : ""}`} href={filterHref(basePath, "next_24h", sport)}>Următoarele 24h</Link>
      </div>
      <div className="filter-row" aria-label="Filtru sport">
        <Link className={`sport-pill ${!sport ? "sport-pill-active" : ""}`} href={filterHref(basePath, window)}>Toate sporturile</Link>
        {sports.map((name) => {
          const key = toSportKey(name);
          return <Link className={`sport-pill ${sport === key ? "sport-pill-active" : ""}`} href={filterHref(basePath, window, key)} key={name}>{name}</Link>;
        })}
      </div>
    </div>
  );
}
