"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight, Search, RotateCcw } from "lucide-react";
import { api } from "@/lib/api";
import type { AirportListResponse } from "@/types/api";
import { DisclaimerBanner, EmptyState, ErrorBanner, LoadingState } from "@/components/ui/States";

export default function AirportsPage() {
  const [search, setSearch] = useState("");
  const [country, setCountry] = useState("");
  const [airportType, setAirportType] = useState("");
  const [offset, setOffset] = useState(0);
  const limit = 25;

  const [data, setData] = useState<AirportListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const timer = setTimeout(() => {
      api
        .getAirports({
          search: search || undefined,
          country: country || undefined,
          airport_type: airportType || undefined,
          limit,
          offset,
        })
        .then(setData)
        .catch((e) => setError(e.message || "Failed to load airports."))
        .finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(timer);
  }, [search, country, airportType, offset]);

  const clearFilters = () => {
    setSearch("");
    setCountry("");
    setAirportType("");
    setOffset(0);
  };

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">Airport Explorer</h2>
        <p className="text-sm text-slate-400">
          Search and inspect airports represented in the FAA-derived airport-month panel.
        </p>
      </div>

      <DisclaimerBanner text="Unmatched FAA identifiers (such as ZZZZ) are preserved as unmapped rather than forced onto a nearest airfield. Counts represent reported incidents only." />

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800/90 bg-[#0d1627] p-4 md:grid-cols-4">
        <div className="relative md:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setOffset(0);
            }}
            placeholder="Search by FAA ID (e.g. KDEN), airport name, or IATA..."
            className="w-full rounded-lg border border-slate-700 bg-slate-900 pl-9 pr-3 py-2 text-sm text-white placeholder-slate-400 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <select
          value={country}
          onChange={(e) => {
            setCountry(e.target.value);
            setOffset(0);
          }}
          aria-label="Filter by country"
          className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
        >
          <option value="">All Countries</option>
          {(data?.countries || []).map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <div className="flex gap-2">
          <select
            value={airportType}
            onChange={(e) => {
              setAirportType(e.target.value);
              setOffset(0);
            }}
            aria-label="Filter by airport type"
            className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
          >
            <option value="">All Types</option>
            {(data?.types || []).map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={clearFilters}
            title="Clear filters"
            className="inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs text-slate-300 hover:bg-slate-700"
          >
            <RotateCcw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingState label="Searching airport directory..." />}

      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title="No matching airports found"
          description={`No airport in the FAA panel matched "${search || country || airportType}". Try clearing filters.`}
        />
      )}

      {!loading && !error && data && data.items.length > 0 && (
        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-900/80 text-slate-400">
                  <th className="px-4 py-3 font-medium">FAA ID</th>
                  <th className="px-4 py-3 font-medium">Airport Name</th>
                  <th className="px-4 py-3 font-medium">IATA</th>
                  <th className="px-4 py-3 font-medium">Country</th>
                  <th className="px-4 py-3 font-medium">Type</th>
                  <th className="px-4 py-3 font-medium">Coordinates</th>
                  <th className="px-4 py-3 font-medium text-right">Reported Strikes</th>
                  <th className="px-4 py-3 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((a) => (
                  <tr
                    key={a.airport_id}
                    className="border-b border-slate-800/60 text-slate-200 hover:bg-slate-800/40"
                  >
                    <td className="px-4 py-3 font-mono font-semibold text-cyan-300">
                      {a.airport_id}
                    </td>
                    <td className="px-4 py-3">
                      {a.airport_name || a.faa_airport_name || "Unknown"}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {a.iata_code || "—"}
                    </td>
                    <td className="px-4 py-3">{a.iso_country || "—"}</td>
                    <td className="px-4 py-3 text-slate-400">{a.airport_type || "—"}</td>
                    <td className="px-4 py-3 font-mono text-slate-400">
                      {a.coordinate_matched && a.latitude != null && a.longitude != null
                        ? `${a.latitude.toFixed(3)}, ${a.longitude.toFixed(3)}`
                        : "Unmatched"}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold">
                      {a.total_reported_strikes.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/airports/${encodeURIComponent(a.airport_id)}`}
                        className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-medium text-cyan-300 hover:bg-cyan-500/20"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between border-t border-slate-800 px-4 py-3 text-xs text-slate-400">
            <span>
              Showing {offset + 1}–{Math.min(offset + limit, data.total)} of{" "}
              {data.total.toLocaleString()} airports
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - limit))}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-slate-200 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Prev
              </button>
              <button
                type="button"
                disabled={offset + limit >= data.total}
                onClick={() => setOffset(offset + limit)}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-slate-200 disabled:opacity-40"
              >
                Next <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
