import type {
  AirportDetailResponse,
  AirportHistoryResponse,
  AirportListResponse,
  ApiErrorPayload,
  DashboardSummaryResponse,
  ForecastResponse,
  HealthResponse,
  HotspotResponse,
  LiveHubsResponse,
  LiveTrafficResponse,
  LiveWeatherResponse,
  MetadataResponse,
  ModelsOverviewResponse,
  RiskPredictionResponse,
  SyncStatusResponse,
} from "@/types/api";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ||
  "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    let code = "HTTP_ERROR";
    let message = `Request failed (${res.status})`;
    try {
      const data = (await res.json()) as ApiErrorPayload;
      if (data?.error) {
        code = data.error.code || code;
        message = data.error.message || message;
      }
    } catch {
      // ignore json parse error
    }
    throw new ApiError(res.status, code, message);
  }
  return (await res.json()) as T;
}

export const api = {
  getHealth: () => request<HealthResponse>("/health"),
  getMetadata: () => request<MetadataResponse>("/api/v1/metadata"),
  getDashboardSummary: () =>
    request<DashboardSummaryResponse>("/api/v1/dashboard/summary"),
  getAirports: (params: {
    search?: string;
    country?: string;
    airport_type?: string;
    limit?: number;
    offset?: number;
  }) => {
    const sp = new URLSearchParams();
    if (params.search) sp.set("search", params.search);
    if (params.country) sp.set("country", params.country);
    if (params.airport_type) sp.set("airport_type", params.airport_type);
    if (params.limit !== undefined) sp.set("limit", String(params.limit));
    if (params.offset !== undefined) sp.set("offset", String(params.offset));
    return request<AirportListResponse>(`/api/v1/airports?${sp.toString()}`);
  },
  getAirportDetail: (airportId: string) =>
    request<AirportDetailResponse>(
      `/api/v1/airports/${encodeURIComponent(airportId)}`
    ),
  getAirportWeather: (airportId: string) =>
    request<LiveWeatherResponse>(
      `/api/v1/airports/${encodeURIComponent(airportId)}/weather`
    ),
  getAirportTraffic: (airportId: string) =>
    request<LiveTrafficResponse>(
      `/api/v1/airports/${encodeURIComponent(airportId)}/traffic`
    ),
  getSyncStatus: (force = false) =>
    request<SyncStatusResponse>(`/api/v1/sync/status${force ? "?force=true" : ""}`),
  getLiveHubs: () => request<LiveHubsResponse>("/api/v1/live/hubs"),
  triggerLiveSync: async (force = false) => {
    const res = await fetch(`${API_BASE}/api/v1/sync/run?force=${force}`, {
      method: "POST",
      headers: { Accept: "application/json" },
    });
    if (!res.ok) throw new ApiError(res.status, "SYNC_ERROR", "Failed to schedule sync.");
    return (await res.json()) as { status: string; message: string };
  },
  getAirportHistory: (
    airportId: string,
    fromMonth?: string,
    toMonth?: string
  ) => {
    const sp = new URLSearchParams();
    if (fromMonth) sp.set("from", fromMonth);
    if (toMonth) sp.set("to", toMonth);
    const qs = sp.toString();
    return request<AirportHistoryResponse>(
      `/api/v1/airports/${encodeURIComponent(airportId)}/history${qs ? `?${qs}` : ""}`
    );
  },
  predictAirportRisk: (airportId: string, asOfMonth: string) =>
    request<RiskPredictionResponse>(
      `/api/v1/airports/${encodeURIComponent(airportId)}/risk?as_of_month=${encodeURIComponent(asOfMonth)}`
    ),
  getForecast: () => request<ForecastResponse>("/api/v1/analytics/forecast"),
  getHotspots: () => request<HotspotResponse>("/api/v1/analytics/hotspots"),
  getModelsOverview: () =>
    request<ModelsOverviewResponse>("/api/v1/models/overview"),
};
