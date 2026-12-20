"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BookOpen,
  Compass,
  Cpu,
  LayoutDashboard,
  MapPin,
  Menu,
  Plane,
  TrendingUp,
  X,
} from "lucide-react";
import { api, API_BASE } from "@/lib/api";
import type { HealthResponse } from "@/types/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/airports", label: "Airports", icon: Compass },
  { href: "/trends", label: "Trends & Forecast", icon: TrendingUp },
  { href: "/hotspots", label: "Hotspots Map", icon: MapPin },
  { href: "/models", label: "Model Insights", icon: Cpu },
  { href: "/methodology", label: "Methodology", icon: BookOpen },
];

function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav className="flex flex-col gap-1 px-3 py-4" aria-label="Main navigation">
      {NAV_ITEMS.map((item) => {
        const active =
          item.href === "/"
            ? pathname === "/"
            : pathname === item.href || pathname.startsWith(`${item.href}/`);
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
              active
                ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                : "text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent"
            }`}
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [apiDown, setApiDown] = useState(false);
  const [sseConnected, setSseConnected] = useState(false);
  const [dataVersion, setDataVersion] = useState<number>(1);

  useEffect(() => {
    api
      .getHealth()
      .then((h) => {
        setHealth(h);
        setApiDown(false);
      })
      .catch(() => setApiDown(true));

    const es = new EventSource(`${API_BASE}/api/v1/stream/events`);
    es.addEventListener("connected", (evt) => {
      setSseConnected(true);
      setApiDown(false);
      try {
        const parsed = JSON.parse((evt as MessageEvent).data);
        if (parsed?.data_version) setDataVersion(parsed.data_version);
      } catch {}
    });
    es.addEventListener("heartbeat", (evt) => {
      setSseConnected(true);
      try {
        const parsed = JSON.parse((evt as MessageEvent).data);
        if (parsed?.data_version) setDataVersion(parsed.data_version);
      } catch {}
    });
    es.addEventListener("data_reloaded", () => {
      api.getHealth().then(setHealth).catch(() => {});
    });
    es.onerror = () => {
      setSseConnected(false);
    };
    return () => es.close();
  }, []);

  const navContent = (
    <Suspense fallback={<div className="p-4 text-xs text-slate-500">Loading nav...</div>}>
      <SidebarNav onNavigate={() => setMobileOpen(false)} />
    </Suspense>
  );

  return (
    <div className="min-h-screen bg-[#070d18] text-slate-100 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-800/90 bg-[#0b1322]">
        <div className="flex items-center gap-2.5 border-b border-slate-800/90 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-500/30 text-cyan-300">
            <Plane className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-white">AeroGuard AI</p>
            <p className="text-[11px] text-slate-400">Airport Wildlife Intelligence</p>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto">{navContent}</div>

        <div className="border-t border-slate-800/90 p-4 text-xs">
          <div className="flex items-center gap-2 text-slate-300">
            <Activity
              className={`h-3.5 w-3.5 ${
                apiDown ? "text-red-400" : health?.ready ? "text-emerald-400" : "text-amber-400"
              }`}
            />
            <span className="font-medium">
              {apiDown
                ? "API Offline"
                : health?.ready
                ? "API & Models Ready"
                : "Checking Artifacts..."}
            </span>
          </div>
          <p className="mt-1.5 text-[11px] text-slate-400">
            PS08 Research Prototype · FAA U.S. Reported Data (1990–2026)
          </p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64 bg-[#0b1322] border-r border-slate-800 flex flex-col">
            <div className="flex items-center justify-between border-b border-slate-800 px-4 py-4">
              <div className="flex items-center gap-2">
                <Plane className="h-5 w-5 text-cyan-400" />
                <span className="text-sm font-bold text-white">AeroGuard AI</span>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded p-1 text-slate-400 hover:text-white"
                aria-label="Close navigation"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#070d18]/90 backdrop-blur px-4 sm:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-md border border-slate-800 p-1.5 text-slate-300 hover:bg-slate-800"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-sm font-semibold text-white">
                PS08 · Airport Wildlife Intelligence Platform
              </h1>
              <p className="text-[11px] text-slate-400">
                Historical FAA reported strikes · OurAirports metadata · Research decision-support
              </p>
            </div>
          </div>

          <div className="hidden sm:flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                apiDown
                  ? "border-red-500/30 bg-red-950/40 text-red-300"
                  : "border-cyan-500/30 bg-cyan-950/30 text-cyan-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  apiDown ? "bg-red-400" : "bg-emerald-400"
                }`}
              />
              {apiDown
                ? "Backend Unreachable"
                : sseConnected
                ? `Live SSE · Data v${dataVersion} (1990–2026)`
                : "Data: 1990-01-02 to 2026-12-11"}
            </span>
          </div>
        </header>

        <main className="flex-1 px-4 sm:px-6 py-6 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
