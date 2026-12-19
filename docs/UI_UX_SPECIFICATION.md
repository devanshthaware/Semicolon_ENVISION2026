# UI/UX Specification — AeroGuard AI

## 1. Product experience

The dashboard should feel like a professional airport-safety analytics console: calm, clear, data-dense without being cluttered, and explicit about evidence quality. Users should be able to move from an overview to a specific airport, inspect its report history and understand how model outputs were produced.

Recommended frontend: Next.js App Router, TypeScript, Tailwind CSS and shadcn/ui. This is a proposed stack; confirm the actual repository before generating files.

## 2. Primary navigation

1. **Overview** — data coverage, reported record totals, airport coverage, latest available outputs.
2. **Airports** — searchable airport directory and airport detail pages.
3. **Trends & Forecast** — historical monthly/annual reports, seasonal distribution and saved forecast.
4. **Hotspots Map** — geographic report clusters with coordinate provenance.
5. **Model Insights** — risk classifier, evaluation metrics, global SHAP importance and gated damage-indication research result.
6. **Methodology** — source datasets, data pipeline, model definitions, evaluation design, limitations and provenance.

Do not create a “Live Radar” or “Real-time Threats” page unless a real live source is added and verified.

## 3. Overview page

### Suggested layout

- Header with AeroGuard AI identity, data freshness and source-scope label.
- Summary cards: reported records, airports represented, data coverage dates, available models/reports.
- Monthly/annual reported-record trend.
- Top airports by reported record count.
- Small geographic overview map.
- Latest model/report status.
- Persistent data caveat near the summary: “FAA reported records; voluntary reporting; U.S.-focused; counts are not exposure-adjusted.”

Only show figures derived from the actual processed datasets or report files. If a number cannot be computed, display “Unavailable” and explain why.

## 4. Airport directory and detail

### Directory

- Search airport name or identifier.
- Filters for country and airport type only when those fields exist and are validated.
- Table columns: airport name, airport identifier, country, airport type, reported record count, available month coverage.
- Pagination and empty states.

### Airport detail

- Airport identity and identifier-match status.
- Coordinate marker with provenance label.
- Monthly reported-count trend.
- Top reported species and phase-of-flight breakdown where available.
- Damage-related distribution where the fields exist.
- Next-month reported-strike activity category from Notebook 04, with as-of month, target month, saved threshold context and model name.
- Clear explanation that the category is about reported counts, not collision probability.

Do not show a risk prediction for an airport outside the FAA-derived model domain or with missing required feature rows.

## 5. Trends and forecast page

- Trend chart: reported records by month and year.
- Year-month heatmap.
- Forecast chart: historical observations plus next 12 forecast months.
- Display the method selected from the actual Notebook 05 result and the holdout MAE/RMSE.
- Display interval bands only if the selected model output actually includes forecast intervals. The current seasonal-naive fallback produces a mean-only forecast.
- Show forecast scope (system-wide or airport-filtered).
- Explain that zero-filled months represent no records in the collected extract, not confirmed absence of strikes.

## 6. Hotspot map

- Use only actual generated point/cluster outputs.
- Provide legend for DBSCAN cluster IDs and noise (`-1`).
- Show cluster counts and centroids.
- Show `EPS_KM` and `MIN_SAMPLES` used for the run.
- Display a coordinate-source label such as “Airport coordinates” or “Strike coordinates” only after the notebook's actual selected columns have been verified.
- If FAA airport coordinates are used, title the visualization “Reported records grouped by airport location” rather than “Exact wildlife strike hotspots”.
- Include a note that DBSCAN groups spatially dense records; it does not calculate collision risk or wildlife population density.

## 7. Model Insights page

### Risk model

- Task: next consecutive calendar month's reported-strike-count category.
- Show Low/Medium/High target rule and training positive median from model metadata.
- Display the actual model chosen, test period, macro-F1, balanced accuracy, per-class precision/recall/F1 and confusion matrix when the corresponding outputs exist.
- Display model class scores only as model scores; never call them collision probabilities.

### Damage-indication model

- Title it “Damage-indication model” unless the target is changed to a validated multi-class target.
- Display `INDICATED_DAMAGE` target and class distribution.
- Show an explicit “Research only / feature audit pending” status until target coding and post-event feature leakage are reviewed.
- Do not present the output as a forecast of the severity of a future collision before an incident occurs.

### Explainability

- Display the global SHAP ranking generated by Notebook 08.
- Add a caption: “Feature contributions explain model behaviour, not causal effects.”

## 8. Methodology page

Include:

- FAA, OurAirports and optional NASA POWER source links.
- Collection timestamp, file checksum, local row/column counts and date coverage from the source manifest/reports.
- Data-cleaning actions and duplicate-review status.
- Airport-month zero semantics.
- Model objectives, targets, features, validation split and metrics.
- Dataset geography and the fact that current incident training is U.S.-focused.
- Movement-exposure limitation.
- Coordinate provenance and join match rate.
- Explicit statement that GBIF/eBird are not currently integrated unless proven otherwise.

## 9. Visual design system

Use a high-contrast, modern analytics layout with restrained color and consistent spacing. A dark navy/charcoal base with neutral surfaces and a small semantic palette is a reasonable starting point, but confirm any existing project brand assets before introducing new ones.

Suggested semantic usage:

- Low: neutral/cool green accent.
- Medium: amber accent.
- High: red accent.
- Unknown / unavailable: neutral grey.
- Data-quality warning: amber, with explanatory text.

Never rely on color alone. Show text labels and accessible contrast. Avoid dramatic warning effects that could make a research indicator look like an operational aircraft warning.

## 10. Responsive behaviour and accessibility

- Desktop: persistent sidebar and wide analytics canvas.
- Tablet: collapsible navigation and two-column summaries.
- Mobile: single-column cards, compact charts, scrollable tables and touch-sized controls.
- Provide chart summaries, accessible names, keyboard focus styles and text alternatives for map information.
- Do not hide essential methodology or limitations in hover-only tooltips.

## 11. Loading, error and empty states

- Loading: show skeletons with clear section labels.
- Missing dataset: show the unavailable artifact name in developer logs and a user-friendly status in the page.
- Missing airport: show a searchable empty state and preserve the entered query.
- No risk prediction: explain whether the airport is unknown, outside model coverage or missing required features.
- Missing report: show “Not generated in the latest notebook run”, not a fabricated chart.
- API unavailable: distinguish backend connectivity from unavailable model/data assets.

## 12. Content and terminology rules

Prefer “reported wildlife-strike records”, “reported activity category”, “monthly reported-count forecast”, “exploratory spatial cluster” and “damage indication”.

Avoid “real-time collision probability”, “guaranteed risk”, “safe airport”, “dangerous airport” and “AI confirms no wildlife risk”.
