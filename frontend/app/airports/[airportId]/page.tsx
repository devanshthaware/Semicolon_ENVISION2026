"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  BarChart,
  Bar,
  CartesianGrid,
  LineChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowLeft, CloudSun, Cpu, MapPin, Plane, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import type {
  AirportDetailResponse,
  AirportHistoryResponse,
  LiveTrafficResponse,
  LiveWeatherResponse,
  RiskPredictionResponse,
} from "@/types/api";
import {
  DisclaimerBanner,
  ErrorBanner,
  LoadingState,
  RiskBadge,
} from "@/components/ui/States";

function AirportDetailInner() {
  const params = useParams<{ airportId: string }>();
  const airportId = decodeURIComponent(params.airportId || "");

  const [detail, setDetail] = useState<AirportDetailResponse | null>(null);
  const [history, setHistory] = useState<AirportHistoryResponse | null>(null);
  const [weather, setWeather] = useState<LiveWeatherResponse | null>(null);
  const [traffic, setTraffic] = useState<LiveTrafficResponse | null>(null);
  const [liveRefreshing, setLiveRefreshing] = useState(false);
  const [selectedMonth, setSelectedMonth] = useState<string>("");
  const [risk, setRisk] = useState<RiskPredictionResponse | null>(null);
  const [riskError, setRiskError] = useState<string | null>(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!airportId) return;
    setError(null);
    Promise.all([
      api.getAirportDetail(airportId),
      api.getAirportHistory(airportId),
    ])
      .then(([d, h]) => {
        setDetail(d);
        setHistory(h);
        if (d.latest_month) {
          setSelectedMonth(d.latest_month);
        }
      })
      .catch((e) => setError(e.message || "Failed to load airport details."));

    const fetchLiveFeeds = () => {
      setLiveRefreshing(true);
      Promise.all([
        api.getAirportWeather(airportId).then(setWeather).catch(() => setWeather(null)),
        api.getAirportTraffic(airportId).then(setTraffic).catch(() => setTraffic(null)),
      ]).finally(() => setLiveRefreshing(false));
    };

    fetchLiveFeeds();
    const interval = setInterval(fetchLiveFeeds, 60000);
    return () => clearInterval(interval);
  }, [airportId]);

  useEffect(() => {
    if (!airportId || !selectedMonth) return;
    setRiskLoading(true);
    setRiskError(null);
    api
      .predictAirportRisk(airportId, selectedMonth)
      .then(setRisk)
      .catch((e) => {
        setRisk(null);
        setRiskError(e.message || "Prediction unavailable for this airport-month.");
      })
      .finally(() => setRiskLoading(false));
  }, [airportId, selectedMonth]);

  if (error) {
    return (
      <div className="space-y-4">
        <Link href="/airports" className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Airports
        </Link>
        <ErrorBanner title="Airport Unavailable" message={error} />
      </div>
    );
  }
  if (!detail || !history) return <LoadingState label={`Loading ${airportId} intelligence...`} />;

  const a = detail.airport;
  const recentHistory = history.items.slice(-60);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link href="/airports" className="inline-flex items-center gap-1.5 text-xs text-cyan-400 hover:underline mb-2">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Airport Directory
          </Link>
          <h2 className="text-2xl font-bold tracking-tight text-white">
            {a.airport_id} — {a.airport_name || a.faa_airport_name || "Unknown Airport"}
          </h2>
          <p className="text-sm text-slate-400">
            Country: {a.iso_country || "Unknown"} · Type: {a.airport_type || "Unknown"} · IATA: {a.iata_code || "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] px-4 py-3 text-xs">
          <div className="flex items-center gap-2 text-slate-300 font-medium">
            <MapPin className="h-4 w-4 text-cyan-400" />
            {a.coordinate_matched && a.latitude != null && a.longitude != null
              ? `${a.latitude.toFixed(4)}, ${a.longitude.toFixed(4)}`
              : "Coordinates Unmatched"}
          </div>
          <p className="mt-1 text-[11px] text-slate-400">{detail.coordinate_provenance}</p>
        </div>
      </div>

      <DisclaimerBanner text={detail.coverage_note} />

      {/* Summary metrics */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Total Reported Strikes</p>
          <p className="mt-1 text-2xl font-bold text-white">{a.total_reported_strikes.toLocaleString()}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Months With Reports</p>
          <p className="mt-1 text-2xl font-bold text-white">
            {a.positive_months} <span className="text-xs font-normal text-slate-400">/ {a.total_months}</span>
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Panel Coverage</p>
          <p className="mt-1 text-sm font-semibold text-white">{a.date_start} to {a.date_end}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">OurAirports Match</p>
          <p className="mt-1 text-sm font-semibold text-white">{a.ourairports_ident || "Unmatched"}</p>
        </div>
      </div>

      {/* Live Aviation Telemetry (METAR + OpenSky ADS-B, auto-refreshes every 60s) */}
      {(weather || traffic) && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="font-medium">Live Telemetry · Auto-refreshes every 60s</span>
            </div>
            <button
              type="button"
              onClick={() => {
                setLiveRefreshing(true);
                Promise.all([
                  api.getAirportWeather(airportId).then(setWeather).catch(() => {}),
                  api.getAirportTraffic(airportId).then(setTraffic).catch(() => {}),
                ]).finally(() => setLiveRefreshing(false));
              }}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-700"
            >
              <RefreshCw className={`h-3 w-3 ${liveRefreshing ? "animate-spin" : ""}`} /> Refresh Live
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {weather && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CloudSun className="h-4 w-4 text-cyan-400" />
                    <h3 className="text-sm font-semibold text-white">
                      Live Airfield Weather ({weather.source})
                    </h3>
                  </div>
                  {weather.available && weather.flight_category && (
                    <span className="rounded bg-cyan-500/15 border border-cyan-500/30 px-2 py-0.5 text-[11px] font-mono text-cyan-300">
                      {weather.flight_category}
                    </span>
                  )}
                </div>
                {weather.available ? (
                  <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <p className="text-slate-400">Temp / Dewpoint</p>
                      <p className="font-mono text-slate-200">
                        {weather.temp_c ?? "—"}°C / {weather.dewpoint_c ?? "—"}°C
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Wind</p>
                      <p className="font-mono text-slate-200">
                        {weather.wind_dir_deg ?? "—"}° @ {weather.wind_speed_kt ?? "—"} kt
                        {weather.wind_gust_kt ? ` (G${weather.wind_gust_kt})` : ""}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Visibility</p>
                      <p className="font-mono text-slate-200">{weather.visibility ?? "—"} SM</p>
                    </div>
                    <div>
                      <p className="text-slate-400">Altimeter</p>
                      <p className="font-mono text-slate-200">{weather.altimeter_hpa ?? "—"} hPa</p>
                    </div>
                    {weather.raw_metar && (
                      <div className="col-span-2 rounded bg-slate-900/70 px-3 py-2 font-mono text-[11px] text-slate-300">
                        {weather.raw_metar}
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-400">Unavailable: {weather.reason}</p>
                )}
                <p className="mt-2 text-[11px] text-slate-500">{weather.note}</p>
              </div>
            )}

            {traffic && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Plane className="h-4 w-4 text-cyan-400" />
                    <h3 className="text-sm font-semibold text-white">
                      Live Airspace Activity ({traffic.source})
                    </h3>
                  </div>
                </div>
                {traffic.available ? (
                  <div className="mt-3 grid grid-cols-3 gap-3 text-xs">
                    <div className="rounded-lg bg-slate-900/60 p-3">
                      <p className="text-slate-400">Total Tracked</p>
                      <p className="mt-1 text-xl font-bold text-white">{traffic.total_aircraft ?? 0}</p>
                    </div>
                    <div className="rounded-lg bg-slate-900/60 p-3">
                      <p className="text-slate-400">Airborne</p>
                      <p className="mt-1 text-xl font-bold text-cyan-300">{traffic.airborne_aircraft ?? 0}</p>
                    </div>
                    <div className="rounded-lg bg-slate-900/60 p-3">
                      <p className="text-slate-400">On Ground</p>
                      <p className="mt-1 text-xl font-bold text-slate-200">{traffic.on_ground_aircraft ?? 0}</p>
                    </div>
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-400">Unavailable: {traffic.reason}</p>
                )}
                <p className="mt-2 text-[11px] text-slate-500">{traffic.note}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Next-Month Risk Prediction Panel */}
      <div className="rounded-xl border border-cyan-500/30 bg-[#0d1627] p-5 space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <Cpu className="h-5 w-5 text-cyan-400" />
            <div>
              <h3 className="text-base font-semibold text-white">
                Next-Month Reported-Strike Activity Classification
              </h3>
              <p className="text-xs text-slate-400">
                Uses the saved Notebook 04 pipeline and exact 12-feature row for the selected as-of month.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <label htmlFor="as-of-month" className="text-xs text-slate-300">
              As-of Month:
            </label>
            <select
              id="as-of-month"
              value={selectedMonth}
              onChange={(e) => setSelectedMonth(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-white focus:border-cyan-500 focus:outline-none"
            >
              {detail.available_months
                .slice()
                .reverse()
                .map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
            </select>
          </div>
        </div>

        {riskLoading && <LoadingState label="Running saved risk_classifier.joblib pipeline..." />}
        {riskError && <ErrorBanner title="Prediction Unavailable" message={riskError} />}
        {!riskLoading && !riskError && risk && (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs text-slate-400">Predicted Category for {risk.target_month}</p>
              <div className="mt-2 flex items-center gap-3">
                <RiskBadge category={risk.risk_category} />
                <span className="text-xs text-slate-300">Model: {risk.model_name}</span>
              </div>
              <p className="mt-3 text-[11px] text-amber-300/90">{risk.score_semantics}</p>
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
              <p className="text-xs font-medium text-slate-300 mb-2">Model Class Scores</p>
              {risk.class_scores ? (
                <div className="space-y-2">
                  {Object.entries(risk.class_scores).map(([cls, score]) => (
                    <div key={cls}>
                      <div className="flex justify-between text-xs text-slate-300 mb-1">
                        <span>{cls}</span>
                        <span className="font-mono">{(score * 100).toFixed(2)}%</span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-slate-800">
                        <div
                          className="h-1.5 rounded-full bg-cyan-400"
                          style={{ width: `${Math.min(100, score * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-400">Class scores not available.</p>
              )}
            </div>

            <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-300">
              <p className="font-medium text-white mb-1.5">Threshold & Limitations</p>
              <p className="text-[11px] text-slate-400">
                Training positive median: {risk.risk_threshold_positive_median ?? "N/A"}
              </p>
              <ul className="mt-2 list-disc pl-4 space-y-1 text-[11px] text-slate-400">
                {risk.limitations.slice(0, 3).map((lim, idx) => (
                  <li key={idx}>{lim}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">
            Monthly Reported Strike History (Last 60 Months)
          </h3>
          <p className="mb-4 text-xs text-slate-400">
            Zero values mean no matching report in the collected FAA dataset.
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={recentHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month_start" tick={{ fill: "#94a3b8", fontSize: 11 }} minTickGap={18} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                <Line
                  type="monotone"
                  dataKey="reported_strike_count"
                  name="Reported Strikes"
                  stroke="#22d3ee"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">Seasonal Reported Breakdown</h3>
          <p className="mb-4 text-xs text-slate-400">
            Cumulative reported strike records by meteorological season (1990–2026).
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={detail.seasonal_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="season" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                <Bar dataKey="reported_strikes" name="Reported Strikes" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AirportDetailPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading airport details..." />}>
      <AirportDetailInner />
    </Suspense>
  );
}
