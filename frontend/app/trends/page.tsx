"use client";

import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import { api } from "@/lib/api";
import type { DashboardSummaryResponse, ForecastResponse } from "@/types/api";
import { DisclaimerBanner, ErrorBanner, LoadingState } from "@/components/ui/States";

export default function TrendsPage() {
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getDashboardSummary(), api.getForecast()])
      .then(([s, f]) => {
        setSummary(s);
        setForecast(f);
      })
      .catch((e) => setError(e.message || "Failed to load trends and forecast."));
  }, []);

  if (error) return <ErrorBanner title="Trends Unavailable" message={error} />;
  if (!summary || !forecast) return <LoadingState label="Loading historical trends and Notebook 05 forecast..." />;

  const combinedSeries = [
    ...forecast.historical_recent.map((h) => ({
      month: h.month,
      historical: h.reported_strikes,
      forecast: null as number | null,
    })),
    ...forecast.forecast.map((f) => ({
      month: f.month,
      historical: null as number | null,
      forecast: f.forecast_mean,
    })),
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          Trends & Seasonal Forecasting
        </h2>
        <p className="text-sm text-slate-400">
          Historical FAA strike-report patterns and Notebook 05 system-wide 12-month forecast.
        </p>
      </div>

      <DisclaimerBanner text="Scope: System-wide monthly reported strike counts. Historical zeroes represent no matching report in the collected FAA extract. Forecast intervals are not available for the selected Seasonal naive baseline." />

      {/* Forecast Chart */}
      <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between mb-4">
          <div>
            <h3 className="text-base font-semibold text-white">
              System-Wide Monthly Reported Strikes: Historical vs. 12-Month Forecast
            </h3>
            <p className="text-xs text-slate-400">
              Selected Method: <span className="text-cyan-300 font-medium">{forecast.selected_method}</span> · Horizon: {forecast.horizon_months} months (2027-01 to 2027-12)
            </p>
          </div>
          <span className="rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-300">
            Scope: {forecast.scope.replace("_", " ")}
          </span>
        </div>

        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={combinedSeries}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="month" tick={{ fill: "#94a3b8", fontSize: 11 }} minTickGap={16} />
              <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="historical"
                name="Historical Reported Strikes"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="forecast"
                name="Forecasted Mean (Seasonal Naive)"
                stroke="#f59e0b"
                strokeWidth={2}
                strokeDasharray="5 5"
                dot={{ r: 3 }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Model Comparison & Seasonal Distribution */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">
            Forecast Model Holdout Comparison (Notebook 05)
          </h3>
          <p className="mb-4 text-xs text-slate-400">
            Evaluated on the final 12-month holdout window. Lower MAE and RMSE indicate better fit.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-3 font-medium">Method</th>
                  <th className="py-2 px-3 font-medium">MAE</th>
                  <th className="py-2 pl-3 font-medium">RMSE</th>
                </tr>
              </thead>
              <tbody>
                {forecast.comparison_metrics.map((m) => (
                  <tr key={m.model} className="border-b border-slate-800/60 text-slate-200">
                    <td className="py-2.5 pr-3 font-semibold">
                      {m.model}
                      {m.model === forecast.selected_method ? (
                        <span className="ml-2 rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] text-cyan-300">
                          Selected
                        </span>
                      ) : null}
                    </td>
                    <td className="py-2.5 px-3 font-mono">{m.MAE.toFixed(2)}</td>
                    <td className="py-2.5 pl-3 font-mono">{m.RMSE.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5">
          <h3 className="text-sm font-semibold text-white">Seasonal Distribution (1990–2026)</h3>
          <p className="mb-4 text-xs text-slate-400">
            Peak reporting occurs in Summer and Autumn migration/fledging months.
          </p>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary.seasonal_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="SEASON" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                <Bar dataKey="reported_records" name="Reported Records" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
