"use client";

import React, { useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { Layers, MapPin } from "lucide-react";
import { api } from "@/lib/api";
import type { HotspotClusterItem, HotspotResponse } from "@/types/api";
import { DisclaimerBanner, ErrorBanner, LoadingState } from "@/components/ui/States";

const HotspotMap = dynamic(
  () => import("@/components/maps/HotspotMap").then((m) => m.HotspotMap),
  { ssr: false, loading: () => <LoadingState label="Initializing interactive map..." /> }
);

export default function HotspotsPage() {
  const [data, setData] = useState<HotspotResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [minRecords, setMinRecords] = useState<number>(8);
  const [selected, setSelected] = useState<HotspotClusterItem | null>(null);

  useEffect(() => {
    api
      .getHotspots()
      .then((res) => {
        setData(res);
        if (res.clusters.length > 0) {
          setSelected(res.clusters[0]);
        }
      })
      .catch((e) => setError(e.message || "Failed to load hotspot clustering data."));
  }, []);

  const filteredClusters = useMemo(() => {
    if (!data) return [];
    return data.clusters.filter((c) => c.records >= minRecords);
  }, [data, minRecords]);

  if (error) return <ErrorBanner title="Hotspots Unavailable" message={error} />;
  if (!data) return <LoadingState label="Loading Notebook 06 DBSCAN clusters..." />;

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">
          Reported Records Grouped by Airport Location (DBSCAN)
        </h2>
        <p className="text-sm text-slate-400">
          Exploratory airport-level report-concentration clustering (eps = {data.eps_km} km, min_samples = {data.min_samples}, earth radius = {data.earth_radius_km} km).
        </p>
      </div>

      <DisclaimerBanner text={data.coordinate_provenance} />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Clusters (excl. noise)</p>
          <p className="mt-1 text-2xl font-bold text-white">{data.total_clusters_excluding_noise}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Clustered Records</p>
          <p className="mt-1 text-2xl font-bold text-white">{data.total_clustered_records.toLocaleString()}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <p className="text-xs text-slate-400">Showing Clusters (&ge; {minRecords} reports)</p>
          <p className="mt-1 text-2xl font-bold text-cyan-300">{filteredClusters.length}</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-[#0d1627] p-4">
          <label htmlFor="min-records" className="text-xs text-slate-400 flex items-center gap-1.5">
            <Layers className="h-3.5 w-3.5 text-cyan-400" /> Filter Min Reports: {minRecords}
          </label>
          <input
            id="min-records"
            type="range"
            min={8}
            max={2000}
            step={10}
            value={minRecords}
            onChange={(e) => setMinRecords(Number(e.target.value))}
            className="mt-3 w-full accent-cyan-400"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-slate-800/90 bg-[#0d1627] p-3">
          <HotspotMap
            clusters={filteredClusters}
            selectedCluster={selected}
            onSelectCluster={setSelected}
          />
          <div className="mt-3 flex flex-wrap items-center gap-4 px-2 text-xs text-slate-400">
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-red-500" /> &ge; 5,000 reports
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> 500–4,999 reports
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-cyan-400" /> &lt; 500 reports
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-slate-400" /> Noise (-1, unassigned — not low risk)
            </span>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-4">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">Selected Cluster Details</h3>
          </div>

          {selected ? (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 space-y-2">
                <div className="flex justify-between">
                  <span className="text-slate-400">Cluster ID</span>
                  <span className="font-mono font-bold text-cyan-300">
                    {selected.cluster_id} {selected.is_noise ? "(Noise / Unassigned)" : ""}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Reported Records</span>
                  <span className="font-semibold text-white">{selected.records.toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Centroid Latitude</span>
                  <span className="font-mono text-slate-200">{selected.centroid_lat.toFixed(5)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Centroid Longitude</span>
                  <span className="font-mono text-slate-200">{selected.centroid_lon.toFixed(5)}</span>
                </div>
              </div>

              <div className="rounded-lg border border-slate-800 bg-slate-900/40 p-3.5 text-[11px] text-slate-400 space-y-1.5">
                <p className="font-semibold text-slate-200">DBSCAN Parameters & Caveats</p>
                <p>Fields: {data.coordinate_fields.join(", ")}</p>
                <ul className="list-disc pl-4 space-y-1">
                  {data.limitations.map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">Click any cluster marker on the map to inspect its centroid and record count.</p>
          )}
        </div>
      </div>
    </div>
  );
}
