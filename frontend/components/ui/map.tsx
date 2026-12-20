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

export function MapView({
  children,
  className = "h-[520px] w-full rounded-xl",
  center = [-98.35, 39.5],
  zoom = 3.6,
  styleUrl = "https://tiles.openfreemap.org/styles/dark",
}: {
  children?: React.ReactNode;
  className?: string;
  center?: [number, number];
  zoom?: number;
  styleUrl?: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [map, setMap] = useState<maplibregl.Map | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!containerRef.current) return;
    const instance = new maplibregl.Map({
      container: containerRef.current,
      style: styleUrl,
      center,
      zoom,
      attributionControl: false,
    });

    instance.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-left");
    instance.addControl(new maplibregl.FullscreenControl(), "top-right");
    instance.addControl(
      new maplibregl.AttributionControl({ compact: true }),
      "bottom-right"
    );

    instance.on("load", () => {
      setLoaded(true);
    });

    setMap(instance);
    return () => {
      setLoaded(false);
      instance.remove();
      setMap(null);
    };
  }, [styleUrl]);

  return (
    <MapContext.Provider value={{ map, loaded }}>
      <div className={`relative overflow-hidden ${className}`}>
        <div ref={containerRef} className="h-full w-full" />
        {children}
      </div>
    </MapContext.Provider>
  );
}
