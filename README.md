# SpendOptix · Inventory Explorer

Interactive inventory explorer for Indian digital media (**OTT, CTV, App, and Web/mWeb**) built for the Product Owner technical assignment using the provided 30-row sample CSV (`SpendOptix inventory sample.csv`).

## Live App & Repository
* **Live App:** `https://suryansh-14-spendoptix-inventory-explorer-app-gkpvly.streamlit.app`
* **GitHub Repository:** `https://github.com/Suryansh-14/spendoptix-inventory-explorer`

## Project Structure
* `SpendOptix inventory sample.csv` — Raw 30-row input dataset (`property_name`, `type`, `cpm_inr`, `monthly_users`).
* `build_inventory.py` — Data cleaning, normalization, quality-flagging, and heuristic enrichment pipeline generating `inventory_enriched.json`.
* `inventory_enriched.json` — Enriched dataset with field-level provenance (`Known` vs. `Estimated`, estimation method, and confidence level).
* `app.py` — Streamlit UI with 11 filters, `OR`-within / `AND`-across filtering, sticky filter state, `Apply` and `Clear all` controls, summary metrics, numeric sorting, loosening hints on zero matches, and a property detail & provenance view.
* `requirements.txt` — Python dependencies (`streamlit`, `pandas`).

## Data Hygiene, Deduplication & Edge Cases
* **Known vs. Estimated fields:** Only `property_name`, `type`, `cpm_inr`, and `monthly_users` (India MAU) originate from the input CSV. All other fields are derived via consistent heuristics and explicitly labeled with their `source_type` (`Known` or `Estimated`), `method`, and `confidence` (`High`, `Medium`, or `Low`).
* **Cross-surface & naming variants:** Multi-surface and casing variants (such as `JioHotstar`, `ZEE5`, `JioTV+`, and `Aaj Tak`) are normalized with clear surface labels and explicit quality flags (`cross_surface_...`, `duplicate_brand_aajtak_web`, `casing_variant_...`) rather than silently discarded, so planners see both surface reach and potential overlap.
* **OEM/STB, short-form, and niche/global entries:** Hardware/OEM/STB/TV-browser entries (`Jio Setup Box`, `TCL CHANNEL`, `Xiaomi TV+: Watch Live TV`, `Coolita Channel`, `Browser TV Web - BrowseHere`, `MovieArk: Stream Movies & Live`), short-form drama apps, and global/niche platforms (`Plex`, `Rakuten Viki`) are flagged explicitly so planners can inspect or filter them intentionally.
* **Mathematical invariants:** Percentage splits for gender, age bands, and household income use category/platform priors with a deterministic per-property adjustment and largest-remainder rounding so each distribution sums to `100%` without identical copy-pasted splits across rows. Floor CPM is kept `<=` rate-card CPM, and active properties never render `0` reach.

## Test Brief Walkthrough
* **Brief:** *"Reach women 25-34 in metros, Hindi and English, on premium video, under 250 CPM."*
* **How it behaves in the app:** Clicking the **Test Brief** button sets `Media type = Video`, `Environment = OTT, CTV`, `Geography = Top 8 metros`, `Language = Hindi, English`, `Max Floor CPM = ₹250`, `Gender = Female`, `Age band = 25-34`, and `Household income = Premium, Upper-Middle`.
* **Planning takeaway:** While 18 properties match the broad technical/rate filters, a media planner prioritizing high-scale premium video in metros would lead with major OTT/CTV video properties such as **JioHotstar (OTT)** and **ZEE5 (OTT)** while treating OEM/STB or short-form/niche entries with caution based on their quality flags and confidence ratings.

## Assumptions & AI Usage
* **Key assumptions:** Filtered reach scales `Top-8 Metro Reach` (when metro geography is selected) or `India MAU` by the selected gender, age, and household-income shares, with a floor safeguard so active inventory never shows zero reach. Because demographic and metro splits are heuristic estimates rather than first-party measurement panels, confidence is set conservatively (`Low`–`High` depending on rule directness).
* **How AI tools were used:** AI assistance was used iteratively during development to draft and refine `build_inventory.py` and `app.py`, debug local Python/PowerShell/Git setup, verify test-brief filtering behavior, and structure documentation. All code, heuristic rules, and outputs were reviewed and verified manually against the assignment requirements.

## Run Locally
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python build_inventory.py
streamlit run app.py
```