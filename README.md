# AeroGuard AI — PS08 Datathon Notebooks

This package contains three sequential Jupyter notebooks for **Round 1 (data collection, cleaning, EDA)** and **Round 2 (visualization)**.

## Notebooks

1. `notebooks/01_Data_Collection_and_Cleaning.ipynb`
   - Collects the FAA wildlife strike workbook and OurAirports metadata directly from their source URLs.
   - Preserves original source files in `data/raw/`.
   - Inspects schemas, standardizes/validates fields, flags duplicates and missing values, and writes cleaned copies.
   - Has an optional NASA POWER monthly weather collection section, disabled by default.

2. `notebooks/02_EDA_and_Feature_Engineering.ipynb`
   - Profiles data coverage and missingness.
   - Analyzes airport, time, species, damage and flight-phase patterns.
   - Creates an airport-month panel and strictly prior-period lag/rolling features.
   - Documents that zero means no report in the collected FAA dataset, not confirmed absence of a strike.

3. `notebooks/03_Data_Visualization.ipynb`
   - Creates interactive Plotly charts and a geographic airport map.
   - Exports charts as HTML to `reports/visualizations/`.

## Environment setup

Recommended: Python 3.10 or newer.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start Jupyter:

```bash
jupyter lab
```

Run the notebooks in order: **01 → 02 → 03**. Run every cell from top to bottom.

## Important configuration

- Notebook 01 has `FORCE_DOWNLOAD = False`. Set it to `True` to intentionally refresh cached downloads.
- NASA POWER weather collection is optional and is disabled by default (`COLLECT_NASA_WEATHER = False`). Enable it only after the primary FAA collection succeeds.
- If the FAA workbook format changes, inspect `reports/faa_workbook_sheet_inspection.csv` and adjust the worksheet/header selection explicitly.
- The collection code uses source-published URLs and does not rely on Kaggle.

## Data sources and limitations

- FAA Wildlife Strike Database: <https://wildlife.faa.gov/assets/database_excel.zip>
- FAA field dictionary: <https://wildlife.faa.gov/assets/fieldlist.pdf>
- FAA wildlife hazard page: <https://www.faa.gov/airports/airport_safety/wildlife>
- OurAirports data: <https://ourairports.com/data/>
- OurAirports data dictionary: <https://ourairports.com/help/data-dictionary.html>
- NASA POWER monthly API: <https://power.larc.nasa.gov/docs/services/api/temporal/monthly/>
- NASA POWER parameter dictionary: <https://power.larc.nasa.gov/docs/tutorials/parameters/>

**Scope warning:** FAA incident reports are US reported wildlife strike records, not Indian airport incident records. Reporting is incomplete/voluntary. The dataset is not a complete census of all wildlife strikes. Raw incident counts are not exposure-adjusted risk; use compatible aircraft movement data if you want to compare exposure-adjusted rates.

**No synthetic data:** The notebooks do not create artificial wildlife incidents. The airport-month panel does create calendar rows for airport-month combinations with no matching report, with a strike count of zero to represent *no report in the collected source*. These rows are analytical panel construction, not observed zero-strike events. This distinction is explicitly documented in the data and notebook.

**Licensing:** Review the terms of each source before redistribution. OurAirports states that its data is public domain but is supplied without accuracy guarantees. Follow NASA/FAA source terms and citation practices. eBird/GBIF are not included in the automated collection pipeline; their separate access conditions should be reviewed before adding them.

## Expected generated files

- `data/raw/`: original FAA archive/workbook and OurAirports CSV; optional NASA POWER JSON responses.
- `data/processed/`: cleaned incident/airport tables and airport-month analytical panel.
- `data/metadata/source_manifest.json`: source URLs, collection timestamps, checksums and collection method.
- `reports/`: missing-value reports, quality summaries, findings template and visual outputs.

The ZIP intentionally does not include downloaded third-party datasets. Run Notebook 01 to collect the data independently and maintain a clear provenance trail.
