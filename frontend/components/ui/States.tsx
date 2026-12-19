"use client";

import { AlertTriangle, Info, Loader2, ShieldAlert } from "lucide-react";

export function LoadingState({ label = "Loading verified data..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 p-10 text-slate-300">
      <Loader2 className="mb-3 h-7 w-7 animate-spin text-cyan-400" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function ErrorBanner({
  title = "Unable to load data",
  message,
  code,
}: {
  title?: string;
  message: string;
  code?: string;
}) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-red-500/30 bg-red-950/30 p-4 text-red-100"
    >
      <div className="flex items-start gap-3">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-red-400" />
        <div>
          <p className="text-sm font-semibold">
            {title} {code ? <span className="ml-2 font-mono text-xs text-red-300">[{code}]</span> : null}
          </p>
          <p className="mt-1 text-sm text-red-200/90">{message}</p>
        </div>
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center">
      <Info className="mx-auto mb-2 h-6 w-6 text-slate-400" />
      <p className="text-sm font-semibold text-slate-200">{title}</p>
      <p className="mt-1 text-xs text-slate-400">{description}</p>
    </div>
  );
}

export function DisclaimerBanner({ text }: { text: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/25 bg-amber-950/20 px-3.5 py-2.5 text-xs text-amber-200/95">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
      <span>{text}</span>
    </div>
  );
}

export function RiskBadge({ category }: { category: string }) {
  const norm = category.trim().toLowerCase();
  let cls = "border-slate-600 bg-slate-800 text-slate-200";
  if (norm === "low") {
    cls = "border-emerald-500/40 bg-emerald-950/50 text-emerald-300";
  } else if (norm === "medium") {
    cls = "border-amber-500/40 bg-amber-950/50 text-amber-300";
  } else if (norm === "high") {
    cls = "border-red-500/40 bg-red-950/50 text-red-300";
  }
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2.5 py-1 text-xs font-semibold uppercase tracking-wide ${cls}`}
    >
      {category}
    </span>
  );
}
