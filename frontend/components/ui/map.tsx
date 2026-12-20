"use client";

import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

interface MapContextValue {
  map: maplibregl.Map | null;
  loaded: boolean;
}

const MapContext = createContext<MapContextValue>({ map: null, loaded: false });

export function useMapInstance() {
  return useContext(MapContext);
}

/** High-contrast dark aviation style backed by OpenFreeMap vector tiles + OSM raster fallback. */
export const AVIATION_DARK_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    openmaptiles: {
      type: "vector",
      url: "https://tiles.openfreemap.org/planet",
    },
  },
  layers: [
    {
      id: "background",
      type: "background",
      paint: { "background-color": "#132033" },
    },
    {
      id: "water",
      type: "fill",
      source: "openmaptiles",
      "source-layer": "water",
      paint: { "fill-color": "#070e1a" },
    },
    {
      id: "waterway",
      type: "line",
      source: "openmaptiles",
      "source-layer": "waterway",
      paint: { "line-color": "#0b1a2e", "line-width": 1 },
    },
    {
      id: "aeroway",
      type: "line",
      source: "openmaptiles",
      "source-layer": "aeroway",
      paint: { "line-color": "#38bdf8", "line-opacity": 0.35, "line-width": 1.2 },
    },
    {
      id: "transportation-major",
      type: "line",
      source: "openmaptiles",
      "source-layer": "transportation",
      minzoom: 5,
      filter: ["in", "class", "motorway", "trunk", "primary"],
      paint: { "line-color": "#1f334d", "line-width": 1 },
    },
    {
      id: "boundary-country",
      type: "line",
      source: "openmaptiles",
      "source-layer": "boundary",
      filter: ["==", "admin_level", 2],
      paint: { "line-color": "#47668a", "line-width": 1.2 },
    },
    {
      id: "boundary-state",
      type: "line",
      source: "openmaptiles",
      "source-layer": "boundary",
      filter: ["==", "admin_level", 4],
      paint: { "line-color": "#2d4563", "line-width": 0.8, "line-dasharray": [2, 2] },
    },
  ],
};

export const OSM_RASTER_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "&copy; OpenStreetMap contributors",
    },
  },
  layers: [
    {
      id: "osm-tiles",
      type: "raster",
      source: "osm",
      paint: {
        "raster-brightness-max": 0.65,
        "raster-contrast": 0.15,
        "raster-saturation": -0.35,
      },
    },
  ],
};

export function MapView({
  children,
  className = "h-[520px] w-full rounded-xl",
  center = [-98.35, 39.5],
  zoom = 3.6,
  mapStyle = AVIATION_DARK_STYLE,
}: {
  children?: React.ReactNode;
  className?: string;
  center?: [number, number];
  zoom?: number;
  mapStyle?: maplibregl.StyleSpecification | string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [map, setMap] = useState<maplibregl.Map | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!containerRef.current) return;
    setLoaded(false);

    const instance = new maplibregl.Map({
      container: containerRef.current,
      style: mapStyle,
      center,
      zoom,
      attributionControl: false,
    });

    instance.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-left");
    instance.addControl(new maplibregl.FullscreenControl(), "top-right");
    instance.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-right");

    const markReady = () => {
      instance.resize();
      setLoaded(true);
    };

    instance.on("style.load", markReady);
    instance.on("load", markReady);
    instance.on("error", (e) => {
      // Keep map functional even if a single tile times out
      if (e?.error) console.warn("MapLibre warning:", e.error.message || e.error);
    });

    setMap(instance);
    return () => {
      setLoaded(false);
      instance.remove();
      setMap(null);
    };
  }, [mapStyle]);

  return (
    <MapContext.Provider value={{ map, loaded }}>
      <div className={`relative overflow-hidden ${className}`}>
        <div ref={containerRef} className="h-full w-full min-h-[520px]" />
        {children}
      </div>
    </MapContext.Provider>
  );
}
