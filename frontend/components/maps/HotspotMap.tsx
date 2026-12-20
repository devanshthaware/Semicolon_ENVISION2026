"use client";

import React, { useEffect, useMemo, useState } from "react";
import * as maplibregl from "maplibre-gl";
import type { HotspotClusterItem } from "@/types/api";
import {
  AVIATION_DARK_STYLE,
  MapView,
  OSM_RASTER_STYLE,
  useMapInstance,
} from "@/components/ui/map";

const SOURCE_ID = "dbscan-clusters";
const LAYER_ID = "dbscan-circles";
const SELECTED_LAYER_ID = "dbscan-selected-ring";

function ClusterLayer({
  clusters,
  selectedCluster,
  onSelectCluster,
}: {
  clusters: HotspotClusterItem[];
  selectedCluster: HotspotClusterItem | null;
  onSelectCluster: (cluster: HotspotClusterItem) => void;
}) {
  const { map, loaded } = useMapInstance();

  const geojson = useMemo(
    () => ({
      type: "FeatureCollection" as const,
      features: clusters.map((c) => ({
        type: "Feature" as const,
        geometry: {
          type: "Point" as const,
          coordinates: [c.centroid_lon, c.centroid_lat],
        },
        properties: {
          cluster_id: c.cluster_id,
          is_noise: c.is_noise,
          records: c.records,
          centroid_lat: c.centroid_lat,
          centroid_lon: c.centroid_lon,
          radius: Math.min(22, Math.max(4, Math.log10(c.records + 1) * 4.5)),
          color: c.is_noise
            ? "#94a3b8"
            : c.records >= 5000
            ? "#ef4444"
            : c.records >= 500
            ? "#f59e0b"
            : "#22d3ee",
        },
      })),
    }),
    [clusters]
  );

  useEffect(() => {
    if (!map || !loaded) return;

    if (!map.getSource(SOURCE_ID)) {
      map.addSource(SOURCE_ID, {
        type: "geojson",
        data: geojson,
      });

      map.addLayer({
        id: LAYER_ID,
        type: "circle",
        source: SOURCE_ID,
        paint: {
          "circle-radius": ["get", "radius"],
          "circle-color": ["get", "color"],
          "circle-opacity": 0.78,
          "circle-stroke-width": 1.2,
          "circle-stroke-color": "#09111f",
        },
      });

      map.addLayer({
        id: SELECTED_LAYER_ID,
        type: "circle",
        source: SOURCE_ID,
        filter: ["==", ["get", "cluster_id"], selectedCluster?.cluster_id ?? -99999],
        paint: {
          "circle-radius": ["+", ["get", "radius"], 4],
          "circle-color": "transparent",
          "circle-stroke-width": 2.5,
          "circle-stroke-color": "#ffffff",
        },
      });

      const popup = new maplibregl.Popup({
        closeButton: false,
        closeOnClick: false,
      });

      map.on("mouseenter", LAYER_ID, (e) => {
        map.getCanvas().style.cursor = "pointer";
        const feat = e.features?.[0];
        if (!feat || feat.geometry.type !== "Point") return;
        const props = feat.properties as Record<string, unknown>;
        const coords = (feat.geometry.coordinates as [number, number]).slice() as [number, number];
        popup
          .setLngLat(coords)
          .setHTML(
            `<div style="font-size:12px;color:#0f172a;"><strong>Cluster ${props.cluster_id}</strong>${
              props.is_noise ? " (Noise)" : ""
            }<br/>${Number(props.records).toLocaleString()} reports</div>`
          )
          .addTo(map);
      });

      map.on("mouseleave", LAYER_ID, () => {
        map.getCanvas().style.cursor = "";
        popup.remove();
      });

      map.on("click", LAYER_ID, (e) => {
        const feat = e.features?.[0];
        if (!feat) return;
        const props = feat.properties as Record<string, unknown>;
        onSelectCluster({
          cluster_id: Number(props.cluster_id),
          is_noise: Boolean(props.is_noise),
          records: Number(props.records),
          centroid_lat: Number(props.centroid_lat),
          centroid_lon: Number(props.centroid_lon),
        });
      });
    } else {
      const src = map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource;
      src.setData(geojson);
    }
  }, [map, loaded, geojson, onSelectCluster, selectedCluster]);

  useEffect(() => {
    if (!map || !loaded || !map.getLayer(SELECTED_LAYER_ID)) return;
    map.setFilter(SELECTED_LAYER_ID, [
      "==",
      ["get", "cluster_id"],
      selectedCluster?.cluster_id ?? -99999,
    ]);
  }, [map, loaded, selectedCluster]);

  return null;
}

export function HotspotMap({
  clusters,
  selectedCluster,
  onSelectCluster,
}: {
  clusters: HotspotClusterItem[];
  selectedCluster: HotspotClusterItem | null;
  onSelectCluster: (cluster: HotspotClusterItem) => void;
}) {
  const [basemap, setBasemap] = useState<"vector" | "osm">("vector");

  return (
    <div className="relative">
      <div className="absolute left-12 top-2.5 z-10 flex gap-1 rounded-lg border border-slate-700 bg-slate-900/90 p-1 text-[11px]">
        <button
          type="button"
          onClick={() => setBasemap("vector")}
          className={`rounded px-2 py-1 font-medium ${
            basemap === "vector" ? "bg-cyan-500/20 text-cyan-300" : "text-slate-300 hover:text-white"
          }`}
        >
          Dark Vector
        </button>
        <button
          type="button"
          onClick={() => setBasemap("osm")}
          className={`rounded px-2 py-1 font-medium ${
            basemap === "osm" ? "bg-cyan-500/20 text-cyan-300" : "text-slate-300 hover:text-white"
          }`}
        >
          OpenStreetMap
        </button>
      </div>

      <MapView
        className="h-[520px] w-full rounded-xl border border-slate-800"
        mapStyle={basemap === "vector" ? AVIATION_DARK_STYLE : OSM_RASTER_STYLE}
      >
        <ClusterLayer
          clusters={clusters}
          selectedCluster={selectedCluster}
          onSelectCluster={onSelectCluster}
        />
      </MapView>
    </div>
  );
}
