"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, Database, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { MetadataResponse, SyncStatusResponse } from "@/types/api";
import { ErrorBanner, LoadingState } from "@/components/ui/States";

export default function MethodologyPage() {
  const [meta, setMeta] = useState<MetadataResponse | null>(null);
  const [sync, setSync] = useState<SyncStatusResponse | null>(null);
  const [checkingSync, setCheckingSync] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getMetadata()
      .then(setMeta)
      .catch((e) => setError(e.message || "Failed to load methodology metadata."));
    api.getSyncStatus().then(setSync).catch(() => {});
  }, []);

  if (error) return <ErrorBanner title="Methodology Unavailable" message={error} />;
  if (!meta) return <LoadingState label="Loading provenance and methodology..." />;

  const manifestEntries = Object.entries(meta.source_manifest || {});

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          Methodology, Provenance & Data Transparency
        </h2>
        <p className="text-sm text-slate-400">{meta.problem_statement}</p>
      </div>

      {/* Data Sources */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Database className="h-5 w-5 text-cyan-400" />
          <h3 className="text-base font-semibold text-white">Collected vs. Uncollected Data Sources</h3>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <p className="font-semibold text-cyan-300">FAA Wildlife Strike Database (Collected)</p>
            <p className="text-slate-300">Records: {meta.data.reported_incident_records?.toLocaleString() ?? "N/A"}</p>
            <p className="text-slate-400">Range: {meta.data.date_start} to {meta.data.date_end}</p>
            <p className="text-slate-400">Scope: {meta.data.geographic_scope}</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <p className="font-semibold text-cyan-300">OurAirports Metadata (Collected)</p>
            <p className="text-slate-300">Airports in Panel: {meta.data.airport_count?.toLocaleString() ?? "N/A"}</p>
            <p className="text-slate-400">Panel Rows: {meta.data.airport_month_rows?.toLocaleString() ?? "N/A"}</p>
            <p className="text-slate-400">Role: Airport reference & coordinate join (ident).</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <p className="font-semibold text-slate-300">Optional Sources (Not Collected)</p>
            <p className="text-slate-400">NASA POWER Monthly API: {meta.data.nasa_power_collected ? "Collected" : "Not Collected (disabled by default)"}</p>
            <p className="text-slate-400">eBird / GBIF Biodiversity: {meta.data.ebird_gbif_collected ? "Collected" : "Not Integrated"}</p>
          </div>
        </div>
      </section>

      {/* Provenance Manifest */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-3">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-cyan-400" />
          <h3 className="text-base font-semibold text-white">Source Manifest & Checksums</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-3 font-medium">Dataset Key</th>
                <th className="py-2 px-3 font-medium">Publisher</th>
                <th className="py-2 px-3 font-medium">Downloaded UTC</th>
                <th className="py-2 px-3 font-medium">SHA-256</th>
              </tr>
            </thead>
            <tbody>
              {manifestEntries.map(([key, val]) => (
                <tr key={key} className="border-b border-slate-800/60 text-slate-300">
                  <td className="py-2.5 pr-3 font-mono font-semibold text-cyan-300">{key}</td>
                  <td className="py-2.5 px-3">{String(val.publisher || "—")}</td>
                  <td className="py-2.5 px-3 font-mono">{String(val.downloaded_at_utc || "—")}</td>
                  <td className="py-2.5 px-3 font-mono text-[11px] break-all">{String(val.sha256 || "—")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Limitations */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-3">
        <div className="flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-amber-400" />
          <h3 className="text-base font-semibold text-white">Key Limitations & Interpretation Rules</h3>
        </div>
        <ul className="list-disc pl-5 space-y-2 text-xs text-slate-300">
          {meta.limitations.map((lim, idx) => (
            <li key={idx}>{lim}</li>
          ))}
        </ul>
      </section>

      {/* Live Upstream Sync Status */}
      {sync && (
        <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-white">Live Upstream Source Sync Status</h3>
              <p className="text-xs text-slate-400">
                Checked: {sync.checked_at_utc} · Sync CLI: <span className="font-mono text-slate-300">{sync.sync_command}</span>
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  setCheckingSync(true);
                  api.getSyncStatus(true).then(setSync).finally(() => setCheckingSync(false));
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs text-slate-200 hover:bg-slate-700"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${checkingSync ? "animate-spin" : ""}`} /> Check Upstream
              </button>
              <button
                type="button"
                onClick={() => {
                  setCheckingSync(true);
                  api
                    .triggerLiveSync(false)
                    .then((res) => setSyncMsg(res.message))
                    .catch((e) => setSyncMsg(e.message))
                    .finally(() => setCheckingSync(false));
                }}
                className="inline-flex items-center gap-1.5 rounded-md border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-medium text-cyan-300 hover:bg-cyan-500/25"
              >
                Sync &amp; Hot-Reload
              </button>
            </div>
          </div>
          {syncMsg && <p className="text-xs text-cyan-300">{syncMsg}</p>}
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 text-xs">
            {Object.entries(sync.sources).map(([key, s]) => (
              <div key={key} className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-cyan-300">{key}</span>
                  <span
                    className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                      !s.reachable
                        ? "bg-slate-800 text-slate-400"
                        : s.update_available
                        ? "bg-amber-950/50 text-amber-300 border border-amber-500/30"
                        : "bg-emerald-950/50 text-emerald-300 border border-emerald-500/30"
                    }`}
                  >
                    {!s.reachable ? "Unreachable" : s.update_available ? "Update Available" : "In Sync"}
                  </span>
                </div>
                <p className="text-slate-400">
                  Local: {s.local_size_bytes?.toLocaleString() ?? "—"} bytes · Remote: {s.remote_size_bytes?.toLocaleString() ?? "—"} bytes
                </p>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
