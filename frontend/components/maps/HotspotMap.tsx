"use client";

import React, { useEffect, useRef } from "react";
import L from "leaflet";
import type { HotspotClusterItem } from "@/types/api";

export function HotspotMap({
  clusters,
  selectedCluster,
  onSelectCluster,
}: {
  clusters: HotspotClusterItem[];
  selectedCluster: HotspotClusterItem | null;
  onSelectCluster: (cluster: HotspotClusterItem) => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = L.map(containerRef.current, {
      center: [39.5, -98.35],
      zoom: 4,
      zoomControl: true,
    });
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: "&copy; OpenStreetMap contributors &copy; CARTO",
      maxZoom: 18,
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const group = layerRef.current;
    if (!group) return;
    group.clearLayers();

    clusters.forEach((c) => {
      const isSelected = selectedCluster?.cluster_id === c.cluster_id;
      const radius = Math.min(22, Math.max(4, Math.log10(c.records + 1) * 4.5));
      const color = c.is_noise
        ? "#94a3b8"
        : c.records >= 5000
        ? "#ef4444"
        : c.records >= 500
        ? "#f59e0b"
        : "#22d3ee";

      const marker = L.circleMarker([c.centroid_lat, c.centroid_lon], {
        radius: isSelected ? radius + 3 : radius,
        color: isSelected ? "#ffffff" : color,
        weight: isSelected ? 2 : 1,
        fillColor: color,
        fillOpacity: 0.65,
      });

      marker.bindTooltip(
        `Cluster ${c.cluster_id}${c.is_noise ? " (Noise)" : ""}: ${c.records.toLocaleString()} reports`,
        { direction: "top" }
      );
      marker.on("click", () => onSelectCluster(c));
      marker.addTo(group);
    });
  }, [clusters, selectedCluster, onSelectCluster]);

  return <div ref={containerRef} className="h-[520px] w-full rounded-xl z-10" />;
}
