"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Lock, Cpu } from "lucide-react";
import {
  BarChart,
  Bar,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import type { ModelsOverviewResponse } from "@/types/api";
import { DisclaimerBanner, EmptyState, ErrorBanner, LoadingState } from "@/components/ui/States";

export default function ModelsPage() {
  const [data, setData] = useState<ModelsOverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getModelsOverview()
      .then(setData)
      .catch((e) => setError(e.message || "Failed to load model insights."));
  }, []);

  if (error) return <ErrorBanner title="Model Insights Unavailable" message={error} />;
  if (!data) return <LoadingState label="Loading model metadata and evaluation metrics..." />;

  const { risk_classifier: risk, severity_classifier: sev, shap_global: shap } = data;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">Model Insights & Governance</h2>
        <p className="text-sm text-slate-400">
          Separate evaluation of the Next-Month Risk Classifier, gated Damage-Indication Model, and Explainability status.
        </p>
      </div>

      {/* Risk Classifier */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <Cpu className="h-5 w-5 text-cyan-400" />
            <div>
              <h3 className="text-base font-semibold text-white">
                Model A: Next-Month Reported-Strike Activity Classifier ({risk.model_name || "Unavailable"})
              </h3>
              <p className="text-xs text-slate-400">{risk.target_definition}</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-950/40 px-3 py-1 text-xs font-medium text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5" /> Active Inference Enabled
          </span>
        </div>

        {risk.medium_class_note && <DisclaimerBanner text={risk.medium_class_note} />}

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <p className="font-semibold text-white">Bundle Contract</p>
            <p className="text-slate-400">Target: <span className="font-mono text-slate-200">{risk.target_column}</span></p>
            <p className="text-slate-400">Features: <span className="font-mono text-slate-200">{risk.feature_count}</span></p>
            <p className="text-slate-400">Classes: <span className="font-mono text-slate-200">{(risk.classes || []).join(", ")}</span></p>
            <p className="text-slate-400">Train End (excl.): <span className="font-mono text-slate-200">{risk.train_end_exclusive}</span></p>
            <p className="text-slate-400">Test Start: <span className="font-mono text-slate-200">{risk.test_start}</span></p>
          </div>

          <div className="md:col-span-2 rounded-lg border border-slate-800 bg-slate-900/60 p-4">
            <p className="font-semibold text-white mb-2">Chronological Holdout Comparison (Notebook 04)</p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3 font-medium">Model</th>
                    <th className="py-2 px-3 font-medium">Accuracy</th>
                    <th className="py-2 px-3 font-medium">Balanced Accuracy</th>
                    <th className="py-2 pl-3 font-medium">Macro-F1</th>
                  </tr>
                </thead>
                <tbody>
                  {(risk.comparison_metrics || []).map((m) => (
                    <tr key={m.model} className="border-b border-slate-800/60 text-slate-200">
                      <td className="py-2 pr-3 font-semibold">{m.model}</td>
                      <td className="py-2 px-3 font-mono">{(m.accuracy * 100).toFixed(2)}%</td>
                      <td className="py-2 px-3 font-mono">{(m.balanced_accuracy * 100).toFixed(2)}%</td>
                      <td className="py-2 pl-3 font-mono">{m.macro_f1.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      {/* Severity Classifier (Gated) */}
      <section className="rounded-xl border border-amber-500/30 bg-[#0d1627] p-5 space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <Lock className="h-5 w-5 text-amber-400" />
            <div>
              <h3 className="text-base font-semibold text-white">
                Model B: Damage-Indication Classifier (INDICATED_DAMAGE)
              </h3>
              <p className="text-xs text-slate-400">{sev.target_description}</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-950/40 px-3 py-1 text-xs font-semibold text-amber-300">
            <AlertTriangle className="h-3.5 w-3.5" /> {sev.status_banner}
          </span>
        </div>

        <div className="rounded-lg border border-amber-500/20 bg-amber-950/15 p-3.5 text-xs text-amber-200/90">
          <p className="font-semibold">Mandatory Release Gate — Operational Prediction Disabled</p>
          <p className="mt-1">{sev.leakage_audit_summary}</p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4 space-y-1.5">
            <p className="font-semibold text-white">Artifact Metadata</p>
            <p className="text-slate-400">Balance Method: <span className="text-slate-200">{sev.balance_method || "N/A"}</span></p>
            <p className="text-slate-400">Predictor Count: <span className="font-mono text-slate-200">{sev.feature_count ?? "N/A"}</span></p>
            <p className="text-slate-400">Endpoint Enabled: <span className="font-mono text-red-300">False (403 Gated)</span></p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-4">
            <p className="font-semibold text-white mb-2">Research Run Metrics (Notebook 07)</p>
            {(sev.comparison_metrics || []).map((m) => (
              <div key={m.model} className="flex justify-between py-1 text-slate-300 border-b border-slate-800/60">
                <span>{m.model}</span>
                <span className="font-mono">
                  Bal. Acc: {(m.balanced_accuracy * 100).toFixed(2)}% · Macro-F1: {m.macro_f1.toFixed(4)}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* SHAP Explainability */}
      <section className="rounded-xl border border-slate-800/90 bg-[#0d1627] p-5 space-y-4">
        <div>
          <h3 className="text-base font-semibold text-white">
            Global Feature Explainability (Notebook 08 — SHAP)
          </h3>
          <p className="text-xs text-slate-400">{shap.disclaimer}</p>
        </div>

        {!shap.available ? (
          <EmptyState
            title="Global SHAP Report Not Generated"
            description={shap.reason || "SHAP global feature importance CSV was not generated in the latest notebook run."}
          />
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={shap.features.slice(0, 12)}
                  layout="vertical"
                  margin={{ left: 10, right: 20 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis type="number" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <YAxis
                    type="category"
                    dataKey="feature"
                    width={190}
                    tick={{ fill: "#e2e8f0", fontSize: 10 }}
                  />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                  <Bar dataKey="importance_mean" name="Mean |SHAP|" fill="#22d3ee" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="overflow-x-auto max-h-80 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-2 pr-3 font-medium">Transformed Feature</th>
                    <th className="py-2 px-3 font-medium text-right">Mean |SHAP|</th>
                    <th className="py-2 pl-3 font-medium text-right">Std</th>
                  </tr>
                </thead>
                <tbody>
                  {shap.features.map((f) => (
                    <tr key={f.feature} className="border-b border-slate-800/60 text-slate-200">
                      <td className="py-2 pr-3 font-mono text-[11px]">{f.feature}</td>
                      <td className="py-2 px-3 text-right font-mono">{f.importance_mean.toFixed(4)}</td>
                      <td className="py-2 pl-3 text-right font-mono text-slate-400">{f.importance_std.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
