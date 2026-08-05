import type { DecimalValue } from "@/lib/types";

export const TIME_ZONE = "Europe/Bucharest";

const dateTimeFormatter = new Intl.DateTimeFormat("ro-RO", {
  timeZone: TIME_ZONE,
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

const dayFormatter = new Intl.DateTimeFormat("ro-RO", {
  timeZone: TIME_ZONE,
  weekday: "short",
  day: "2-digit",
  month: "short",
});

const timeFormatter = new Intl.DateTimeFormat("ro-RO", {
  timeZone: TIME_ZONE,
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "Nedisponibil";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Nedisponibil" : dateTimeFormatter.format(date);
}

export function formatEventStart(value: string): { day: string; time: string } {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return { day: "Dată necunoscută", time: "--:--" };
  return { day: dayFormatter.format(date), time: timeFormatter.format(date) };
}

export function asNumber(value: DecimalValue | null | undefined): number {
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

export function formatOdds(value: DecimalValue): string {
  return asNumber(value).toLocaleString("ro-RO", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function formatPercent(value: DecimalValue, fraction = true): string {
  const number = asNumber(value) * (fraction ? 100 : 1);
  return `${number.toLocaleString("ro-RO", { minimumFractionDigits: 1, maximumFractionDigits: 2 })}%`;
}

export function formatNumber(value: number): string {
  return value.toLocaleString("ro-RO");
}

export function formatLine(value: DecimalValue | null): string {
  if (value === null) return "Fără linie";
  const number = asNumber(value);
  return `${number > 0 ? "+" : ""}${number.toLocaleString("ro-RO", { maximumFractionDigits: 2 })}`;
}

export function toSportKey(name: string): string {
  return name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export function titleCase(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}
