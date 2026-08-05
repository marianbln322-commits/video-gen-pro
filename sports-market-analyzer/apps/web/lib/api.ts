import type {
  ApiResult,
  DashboardData,
  EventDetail,
  EventSummary,
  EventWindow,
  Opportunity,
  ProviderCoverage,
  ProviderStatus,
} from "@/lib/types";

const DEFAULT_API_URL = "http://localhost:8000/api/v1";
const API_URL = (
  process.env.INTERNAL_API_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  DEFAULT_API_URL
).replace(/\/$/, "");

async function request<T>(path: string): Promise<ApiResult<T>> {
  const source = `${API_URL}${path}`;

  try {
    const response = await fetch(source, {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });

    if (!response.ok) {
      let detail = `Serviciul de date a răspuns cu status ${response.status}.`;
      try {
        const payload = (await response.json()) as { detail?: string };
        if (payload.detail) detail = payload.detail;
      } catch {
        // The fallback message already contains the useful HTTP status.
      }
      return { ok: false, error: detail, status: response.status, source };
    }

    return { ok: true, data: (await response.json()) as T, source };
  } catch {
    return {
      ok: false,
      error: "API-ul nu este disponibil momentan. Interfața rămâne funcțională și poate fi reîncărcată când serviciul revine.",
      source,
    };
  }
}

export function getDashboard() {
  return request<DashboardData>("/dashboard");
}

export function getProviderStatus() {
  return request<ProviderStatus[]>("/providers/status");
}

export function getEvents(window: EventWindow, sport?: string) {
  const params = new URLSearchParams({ window });
  if (sport) params.set("sport", sport);
  return request<EventSummary[]>(`/events?${params.toString()}`);
}

export function getEvent(id: string) {
  return request<EventDetail>(`/events/${encodeURIComponent(id)}`);
}

export function getProviderCoverage() {
  return request<ProviderCoverage>("/provider-coverage");
}

export function getOpportunities() {
  return request<Opportunity[]>("/opportunities");
}

export function publicApiUrl() {
  return API_URL;
}
