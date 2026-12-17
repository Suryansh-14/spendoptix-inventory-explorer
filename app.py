import csv
import io
import json
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="SpendOptix · Discover Inventory",
    layout="wide",
)

DATA_PATH = Path(__file__).parent / "inventory_enriched.json"

PLATFORMS = ["Android", "iOS", "Web", "CTV/Smart TV"]
MEDIA_TYPES = ["Display", "Video"]
ENVIRONMENTS = ["App", "OTT", "CTV", "Web/mWeb"]
GEOGRAPHIES = ["National", "Top 8 metros", "Regional / Named states"]
CATEGORIES = [
    "Sports", "News", "Kids", "Entertainment", "Music", "Regional",
    "Finance", "Lifestyle", "Gaming", "Education", "Shopping", "Utilities",
]
LANGUAGES = [
    "Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam",
    "Bengali", "Marathi", "Gujarati", "Punjabi", "Odia",
]
GENDERS = ["Male", "Female", "Unknown"]
AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55+"]
INCOME_BANDS = [
    "Premium", "Upper-Middle", "Middle", "Lower-Middle", "Value"
]
TOP_8_METROS = [
    "Mumbai", "Delhi NCR", "Bengaluru", "Hyderabad",
    "Chennai", "Pune", "Kolkata", "Ahmedabad",
]

TEST_BRIEF = {
    "platforms": [],
    "media_types": ["Video"],
    "environments": ["OTT", "CTV"],
    "geography_mode": "Top 8 metros",
    "categories": [],
    "languages": ["Hindi", "English"],
    "max_floor_cpm": 250,
    "affinities": [],
    "genders": ["Female"],
    "ages": ["25-34"],
    "incomes": ["Premium", "Upper-Middle"],
}


@st.cache_data
def load_inventory() -> list[dict]:
    if not DATA_PATH.exists():
        st.error(
            "Missing `inventory_enriched.json`. Run `python build_inventory.py` first."
        )
        st.stop()
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def init_state():
    defaults = {
        "draft_platforms": [],
        "draft_media": [],
        "draft_env": [],
        "draft_geo": "All",
        "draft_cat": [],
        "draft_lang": [],
        "draft_max_floor": 400,
        "draft_aff": [],
        "draft_gen": [],
        "draft_age": [],
        "draft_inc": [],
        "applied_filters": {
            "platforms": [],
            "media_types": [],
            "environments": [],
            "geography_mode": "All",
            "categories": [],
            "languages": [],
            "max_floor_cpm": 400,
            "affinities": [],
            "genders": [],
            "ages": [],
            "incomes": [],
        },
        "selected_prop": None,
        "shortlist": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def sync_draft_from_applied():
    f = st.session_state.applied_filters
    st.session_state.draft_platforms = list(f["platforms"])
    st.session_state.draft_media = list(f["media_types"])
    st.session_state.draft_env = list(f["environments"])
    st.session_state.draft_geo = f["geography_mode"]
    st.session_state.draft_cat = list(f["categories"])
    st.session_state.draft_lang = list(f["languages"])
    st.session_state.draft_max_floor = int(f["max_floor_cpm"])
    st.session_state.draft_aff = list(f["affinities"])
    st.session_state.draft_gen = list(f["genders"])
    st.session_state.draft_age = list(f["ages"])
    st.session_state.draft_inc = list(f["incomes"])


def commit_draft_to_applied():
    st.session_state.applied_filters = {
        "platforms": list(st.session_state.draft_platforms),
        "media_types": list(st.session_state.draft_media),
        "environments": list(st.session_state.draft_env),
        "geography_mode": st.session_state.draft_geo,
        "categories": list(st.session_state.draft_cat),
        "languages": list(st.session_state.draft_lang),
        "max_floor_cpm": int(st.session_state.draft_max_floor),
        "affinities": list(st.session_state.draft_aff),
        "genders": list(st.session_state.draft_gen),
        "ages": list(st.session_state.draft_age),
        "incomes": list(st.session_state.draft_inc),
    }


def clear_all_filters():
    st.session_state.applied_filters = {
        "platforms": [],
        "media_types": [],
        "environments": [],
        "geography_mode": "All",
        "categories": [],
        "languages": [],
        "max_floor_cpm": 400,
        "affinities": [],
        "genders": [],
        "ages": [],
        "incomes": [],
    }
    sync_draft_from_applied()


def apply_test_brief():
    st.session_state.applied_filters = dict(TEST_BRIEF)
    sync_draft_from_applied()


def compute_filtered_reach(prop: dict, flt: dict) -> int:
    india_mau = int(prop["monthly_users_india"]["value"])
    base_reach = (
        int(prop["top8_metro_users"]["value"])
        if flt["geography_mode"] == "Top 8 metros"
        else india_mau
    )

    factor = 1.0
    if flt["genders"]:
        g_share = sum(prop["gender_split_pct"]["value"].get(g, 0) for g in flt["genders"]) / 100.0
        factor *= max(g_share, 0.02)
    if flt["ages"]:
        a_share = sum(prop["age_bands_pct"]["value"].get(a, 0) for a in flt["ages"]) / 100.0
        factor *= max(a_share, 0.02)
    if flt["incomes"]:
        i_share = sum(prop["household_income_pct"]["value"].get(i, 0) for i in flt["incomes"]) / 100.0
        factor *= max(i_share, 0.02)

    # Live properties must never show 0 reach
    return max(1000, int(round(base_reach * factor)))


def matches_filters(prop: dict, flt: dict) -> bool:
    p_vals = prop["platform"]["value"]
    m_vals = prop["media_type"]["value"]
    e_vals = prop["environment"]["value"]
    geo_val = prop["geography"]["value"]
    cat_val = prop["content_category"]["value"]
    lang_vals = prop["languages"]["value"]
    aff_vals = prop["affinities"]["value"]
    floor_cpm = int(prop["floor_cpm_inr"]["value"])

    # Within each filter: OR. Across filters: AND.
    if flt["platforms"] and not any(x in p_vals for x in flt["platforms"]):
        return False
    if flt["media_types"] and not any(x in m_vals for x in flt["media_types"]):
        return False
    if flt["environments"] and not any(x in e_vals for x in flt["environments"]):
        return False
    if flt["geography_mode"] == "National" and geo_val != "National":
        return False
    if flt["geography_mode"] == "Regional / Named states" and geo_val == "National":
        return False
    if flt["categories"] and cat_val not in flt["categories"]:
        return False
    if flt["languages"] and not any(x in lang_vals for x in flt["languages"]):
        return False
    if floor_cpm > int(flt["max_floor_cpm"]):
        return False
    if flt["affinities"] and not any(x in aff_vals for x in flt["affinities"]):
        return False
    return True


def fmt_m(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(n)


def render_meta_caption(field_obj: dict, label: str):
    st.caption(
        f"**{label}:** {field_obj['source_type']} · "
        f"Method: *{field_obj['method']}* · "
        f"Confidence: **{field_obj['confidence']}**"
    )


def main():
    init_state()
    records = load_inventory()

    st.title("SpendOptix · Discover Inventory")
    st.caption(
        "Indian OTT, CTV, App & Web inventory explorer with explicit heuristic provenance "
        "(Known vs. Estimated, method, and confidence)."
    )

    top_bar_l, top_bar_r = st.columns([3, 1])
    with top_bar_l:
        if st.button("Run Test Brief: Women 25–34 · Metros · Hindi/English · Video · Floor ≤ ₹250"):
            apply_test_brief()
            st.rerun()
    with top_bar_r:
        budget_inr = st.number_input(
            "Planner Budget (₹)", min_value=10000, max_value=100_000_000, value=1_000_000, step=50_000
        )

    # Row 1: Inventory filters
    r1_1, r1_2, r1_3, r1_4 = st.columns(4)
    with r1_1:
        st.multiselect("Platform (OR)", PLATFORMS, key="draft_platforms")
    with r1_2:
        st.multiselect("Media type (OR)", MEDIA_TYPES, key="draft_media")
    with r1_3:
        st.multiselect("Environment (OR)", ENVIRONMENTS, key="draft_env")
    with r1_4:
        st.selectbox("Geography", ["All"] + GEOGRAPHIES, key="draft_geo")

    r2_1, r2_2, r2_3 = st.columns([2, 2, 2])
    with r2_1:
        st.multiselect("Content category (OR)", CATEGORIES, key="draft_cat")
    with r2_2:
        st.multiselect("Language (OR)", LANGUAGES, key="draft_lang")
    with r2_3:
        st.slider("Max Floor CPM (₹)", min_value=40, max_value=400, step=5, key="draft_max_floor")

    # Row 2: Audience filters
    all_affinities = sorted({a for r in records for a in r["affinities"]["value"]})
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        st.multiselect("Affinity (OR)", all_affinities, key="draft_aff")
    with a2:
        st.multiselect("Gender (OR)", GENDERS, key="draft_gen")
    with a3:
        st.multiselect("Age band (OR)", AGE_BANDS, key="draft_age")
    with a4:
        st.multiselect("Household income (OR)", INCOME_BANDS, key="draft_inc")

    act_1, act_2, act_3 = st.columns([1, 1, 4])
    with act_1:
        if st.button("Apply", type="primary", use_container_width=True):
            commit_draft_to_applied()
    with act_2:
        if st.button("Clear all", use_container_width=True):
            clear_all_filters()
            st.rerun()
    with act_3:
        sort_by = st.selectbox(
            "Sort results by",
            ["Reach (Filtered)", "CPM (₹)", "Floor CPM (₹)", "India MAU", "Top-8 Metro Reach"],
        )

    flt = st.session_state.applied_filters
    matched = []
    for rec in records:
        if matches_filters(rec, flt):
            f_reach = compute_filtered_reach(rec, flt)
            est_impr = int((budget_inr / max(1, rec["cpm_inr"]["value"])) * 1000)
            matched.append({
                **rec,
                "_filtered_reach": f_reach,
                "_est_impressions": est_impr,
            })

    sort_key_map = {
        "Reach (Filtered)": lambda x: x["_filtered_reach"],
        "CPM (₹)": lambda x: x["cpm_inr"]["value"],
        "Floor CPM (₹)": lambda x: x["floor_cpm_inr"]["value"],
        "India MAU": lambda x: x["monthly_users_india"]["value"],
        "Top-8 Metro Reach": lambda x: x["top8_metro_users"]["value"],
    }
    reverse_sort = sort_by != "CPM (₹)" and sort_by != "Floor CPM (₹)"
    matched.sort(key=sort_key_map[sort_by], reverse=reverse_sort)

    st.divider()

    if not matched:
        st.warning("No properties match the current filter combination.")
        loosening_hints = []
        if flt["max_floor_cpm"] < 300:
            loosening_hints.append(f"Raise Max Floor CPM above ₹{flt['max_floor_cpm']}")
        if flt["categories"]:
            loosening_hints.append("Remove or broaden Content category")
        if flt["languages"]:
            loosening_hints.append("Add more Languages (e.g., Hindi, English)")
        if flt["environments"] or flt["platforms"] or flt["media_types"]:
            loosening_hints.append("Broaden Environment / Platform / Media type")
        if flt["geography_mode"] != "All":
            loosening_hints.append("Switch Geography to 'All'")
        if loosening_hints:
            st.info("**Suggested filters to loosen:** " + " · ".join(loosening_hints))
        return

    avg_cpm = sum(x["cpm_inr"]["value"] for x in matched) / len(matched)
    total_filtered_reach = sum(x["_filtered_reach"] for x in matched)

    m1, m2, m3 = st.columns(3)
    m1.metric("Matching Properties", len(matched))
    m2.metric("Average Rate-Card CPM", f"₹{avg_cpm:.0f}")
    m3.metric("Sum of Filtered Reach (may overlap)", fmt_m(total_filtered_reach))

    rows_table = []
    for item in matched:
        langs = item["languages"]["value"]
        lang_summary = f"{langs[0]} +{len(langs) - 1}" if len(langs) > 1 else (langs[0] if langs else "-")
        rows_table.append({
            "Property": item["canonical_name"],
            "Environment": ", ".join(item["environment"]["value"]),
            "Media": ", ".join(item["media_type"]["value"]),
            "Category": item["content_category"]["value"],
            "Filtered Reach": fmt_m(item["_filtered_reach"]),
            "India MAU": fmt_m(item["monthly_users_india"]["value"]),
            "CPM (₹)": item["cpm_inr"]["value"],
            "Floor (₹)": item["floor_cpm_inr"]["value"],
            "Est. Impr. @ Budget": f"{item['_est_impressions']:,}",
            "Languages": lang_summary,
            "Flags": ", ".join(item["quality_flags"]) if item["quality_flags"] else "—",
        })

    st.dataframe(pd.DataFrame(rows_table), use_container_width=True, hide_index=True)

    # CSV Export of current filtered results
    csv_buf = io.StringIO()
    writer = csv.DictWriter(csv_buf, fieldnames=list(rows_table[0].keys()))
    writer.writeheader()
    writer.writerows(rows_table)
    st.download_button(
        "Export Filtered Results (CSV)",
        data=csv_buf.getvalue(),
        file_name="spendoptix_filtered_inventory.csv",
        mime="text/csv",
    )

    # Detail Inspector
    st.subheader("Property Detail & Provenance Inspector")
    name_options = [x["canonical_name"] for x in matched]
    chosen = st.selectbox("Select a property to inspect splits & estimation methods", name_options)
    prop = next(x for x in matched if x["canonical_name"] == chosen)

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown(f"### {prop['canonical_name']}")
        st.write(f"**Raw CSV Name:** {prop['raw_property_name']} (`type={prop['raw_type']}`)")
        st.write(f"**Filtered Reach:** {prop['_filtered_reach']:,} · **India MAU:** {prop['monthly_users_india']['value']:,}")
        st.write(f"**CPM:** ₹{prop['cpm_inr']['value']} · **Floor CPM:** ₹{prop['floor_cpm_inr']['value']}")
        render_meta_caption(prop["floor_cpm_inr"], "Floor CPM")
        render_meta_caption(prop["content_category"], f"Category ({prop['content_category']['value']})")
        render_meta_caption(prop["languages"], f"Languages ({', '.join(prop['languages']['value'])})")
        render_meta_caption(prop["top8_metro_users"], f"Top-8 Metro Reach ({prop['top8_metro_users']['value']:,})")
        if prop["quality_flags"]:
            st.caption(f"**Data Quality Flags:** {', '.join(prop['quality_flags'])}")

    with c_right:
        st.markdown("**Gender Split (%)**")
        st.json(prop["gender_split_pct"]["value"])
        render_meta_caption(prop["gender_split_pct"], "Gender")

        st.markdown("**Age Bands (%)**")
        st.json(prop["age_bands_pct"]["value"])
        render_meta_caption(prop["age_bands_pct"], "Age")

        st.markdown("**Household Income (%)**")
        st.json(prop["household_income_pct"]["value"])
        render_meta_caption(prop["household_income_pct"], "Income")


if __name__ == "__main__":
    main()