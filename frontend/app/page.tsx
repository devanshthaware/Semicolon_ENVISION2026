"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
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
import { ArrowRight, CloudSun, Database, FileText, MapPin, Plane, PlaneTakeoff, Cpu, Calendar, Radio } from "lucide-react";
import { api, API_BASE } from "@/lib/api";
import type { DashboardSummaryResponse, LiveHubsResponse } from "@/types/api";
import { DisclaimerBanner, ErrorBanner, LoadingState } from "@/components/ui/States";

function KpiCard({
  label,
  value,
  sub,
  icon: Icon,
}: {
  label: string;
  value: string;
  sub: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-4">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-400">{label}</span>
        <Icon className="h-4 w-4 text-cyan-400" />
      </div>
      <p className="mt-2 text-2xl font-bold tracking-tight text-white">{value}</p>
      <p className="mt-1 text-[11px] text-slate-400">{sub}</p>
    </div>
  );
}

export default function OverviewPage() {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [liveHubs, setLiveHubs] = useState<LiveHubsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadAll = () => {
      api
        .getDashboardSummary()
        .then(setData)
        .catch((e) => setError(e.message || "Failed to load dashboard summary."));
      api.getLiveHubs().then(setLiveHubs).catch(() => {});
    };

    loadAll();
    const interval = setInterval(() => {
      api.getLiveHubs().then(setLiveHubs).catch(() => {});
    }, 60000);

    const es = new EventSource(`${API_BASE}/api/v1/stream/events`);
    es.addEventListener("data_reloaded", loadAll);
    es.addEventListener("sensor_detection", () => {
      api.getLiveHubs().then(setLiveHubs).catch(() => {});
    });

    return () => {
      clearInterval(interval);
      es.close();
    };
  }, []);

  if (error) return <ErrorBanner title="Dashboard Unavailable" message={error} />;
  if (!data) return <LoadingState label="Loading verified FAA & panel summary..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white">
            Wildlife-Strike Intelligence Overview
          </h2>
          <p className="text-sm text-slate-400">
            {data.source_scope} · Verified range: {data.date_range.start} to {data.date_range.end}
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            href="/airports"
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
          >
            Explore Airports <ArrowRight className="h-3.5 w-3.5" />
          </Link>
          <Link
            href="/hotspots"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
          >
            Hotspots Map <MapPin className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      <DisclaimerBanner text={data.count_interpretation} />

      {/* Live Hub Operations Strip */}
      {liveHubs && (
        <section className="rounded-xl border border-emerald-500/25 bg-[#0d1627] p-4 space-y-3">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-2 text-xs text-emerald-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
              <span className="font-semibold">Live Airfield Operations Context (NOAA METAR + OpenSky ADS-B)</span>
              <span className="text-slate-400 font-normal">· Refreshes every 60s</span>
            </div>
            <div className="flex items-center gap-2 text-[11px]">
              <Radio className={`h-3.5 w-3.5 ${liveHubs.sensors.sensors_active ? "text-emerald-400" : "text-slate-500"}`} />
              <span className="text-slate-400">
                {liveHubs.sensors.sensors_active
                  ? `Active Sensor Feeds: ${liveHubs.sensors.connected_sensor_airports.join(", ")}`
                  : "Physical Bird Radar / CV Sensors: Not Connected"}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {liveHubs.hubs.map((hub) => (
              <Link
                key={hub.airport_id}
                href={`/airports/${encodeURIComponent(hub.airport_id)}`}
                className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 hover:border-cyan-500/40 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-cyan-300">{hub.airport_id}</span>
                  {hub.weather.available && hub.weather.flight_category && (
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-mono text-cyan-300">
                      {hub.weather.flight_category}
                    </span>
                  )}
                </div>
                <p className="mt-1 truncate text-[11px] text-slate-300">{hub.airport_name}</p>
                <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                  <span className="inline-flex items-center gap-1">
                    <CloudSun className="h-3 w-3 text-cyan-400" />
                    {hub.weather.available ? `${hub.weather.temp_c ?? "—"}°C` : "No METAR"}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Plane className="h-3 w-3 text-emerald-400" />
                    {hub.traffic.available ? `${hub.traffic.airborne_aircraft ?? 0} air` : "ADS-B N/A"}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <KpiCard
          label="Reported Strike Records"
          value={data.reported_incident_records.toLocaleString()}
          sub="Cleaned FAA wildlife-strike reports (1990–2026)"
          icon={PlaneTakeoff}
        />
        <KpiCard
          label="Airports in Panel"
          value={data.airports_in_panel.toLocaleString()}
          sub={`${data.airports_mapped.toLocaleString()} coordinate-matched · ${data.airports_unmapped.toLocaleString()} unmapped`}
          icon={MapPin}
        />
        <KpiCard
          label="Airport-Month Panel"
          value={data.panel_rows.toLocaleString()}
          sub={`${data.panel_months} monthly periods (zero = no report)`}
          icon={Database}
        />
        <KpiCard
          label="Date Coverage"
          value={`${data.date_range.start?.slice(0, 4)} – ${data.date_range.end?.slice(0, 4)}`}
          sub={`${data.date_range.start} to ${data.date_range.end}`}
          icon={Calendar}
        />
        <KpiCard
          label="Trained ML Bundles"
          value="2"
          sub="Risk Classifier (Active) · Severity Model (Gated)"
          icon={Cpu}
        />
        <KpiCard
          label="Generated Reports"
          value={String(data.available_reports.length)}
          sub="CSV/JSON/MD artifacts in reports/"
          icon={FileText}
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">
            Monthly Reported Strike Trend (Last 120 Months)
          </h3>
          <p className="mb-4 text-xs text-slate-400">
            System-wide FAA reported counts per month (not exposure-adjusted).
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.monthly_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month" tick={{ fill: "#94a3b8", fontSize: 11 }} minTickGap={24} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }}
                />
                <Line
                  type="monotone"
                  dataKey="reported_strikes"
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
          <h3 className="text-sm font-semibold text-white">
            Annual Reported Strike Distribution (1990–2026)
          </h3>
          <p className="mb-4 text-xs text-slate-400">
            2026 is a partial year through {data.date_range.end}.
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.annual_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="YEAR" tick={{ fill: "#94a3b8", fontSize: 11 }} minTickGap={16} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }}
                />
                <Bar dataKey="reported_records" name="Reported Strikes" fill="#38bdf8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">
            Top Airports by Reported Strike Count
          </h3>
          <p className="mb-4 text-xs text-slate-400">
            Includes ZZZZ (unknown airport identifier) if present in top ranks; counts reflect reporting volume.
          </p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data.top_airports.slice(0, 10)}
                layout="vertical"
                margin={{ left: 10, right: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="AIRPORT_ID"
                  width={56}
                  tick={{ fill: "#e2e8f0", fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }}
                />
                <Bar dataKey="total_reported_strikes" name="Reported Strikes" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Risk Classifier Evaluation Summary (Notebook 04)
            </h3>
            <p className="mb-4 text-xs text-slate-400">
              Chronological holdout evaluation for next-month reported-strike category.
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3 font-medium">Model</th>
                    <th className="py-2 px-3 font-medium">Accuracy</th>
                    <th className="py-2 px-3 font-medium">Balanced Acc.</th>
                    <th className="py-2 pl-3 font-medium">Macro-F1</th>
                  </tr>
                </thead>
                <tbody>
                  {data.risk_model_comparison.map((m) => (
                    <tr key={m.model} className="border-b border-slate-800/60 text-slate-200">
                      <td className="py-2.5 pr-3 font-semibold">{m.model}</td>
                      <td className="py-2.5 px-3">{(m.accuracy * 100).toFixed(2)}%</td>
                      <td className="py-2.5 px-3">{(m.balanced_accuracy * 100).toFixed(2)}%</td>
                      <td className="py-2.5 pl-3">{m.macro_f1.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-5 rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 text-xs text-slate-300">
            <p className="font-semibold text-white">12-Month System-Wide Forecast Preview (Notebook 05)</p>
            <p className="mt-1 text-slate-400">
              {data.forecast_preview.length} monthly periods forecasted (2027-01 to 2027-12) using Seasonal naive baseline.{" "}
              <Link href="/trends" className="text-cyan-400 hover:underline">
                View full forecast &rarr;
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
