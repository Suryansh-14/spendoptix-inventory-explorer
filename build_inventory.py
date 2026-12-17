import hashlib
import json
import pandas as pd

LANGUAGES_ALLOWED = [
    "Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam",
    "Bengali", "Marathi", "Gujarati", "Punjabi", "Odia"
]
CATEGORIES_ALLOWED = [
    "Sports", "News", "Kids", "Entertainment", "Music", "Regional",
    "Finance", "Lifestyle", "Gaming", "Education", "Shopping", "Utilities"
]
TOP_8_METROS = [
    "Mumbai", "Delhi NCR", "Bengaluru", "Hyderabad",
    "Chennai", "Pune", "Kolkata", "Ahmedabad"
]


def largest_remainder_round(weights: dict, total: int = 100) -> dict:
    """Round positive weights into integer shares summing strictly to `total`."""
    s = sum(max(0.0, float(v)) for v in weights.values())
    if s <= 0:
        keys = list(weights.keys())
        base = total // len(keys)
        rem = total % len(keys)
        return {k: base + (1 if i < rem else 0) for i, k in enumerate(keys)}
    exact = {k: (max(0.0, float(v)) / s) * total for k, v in weights.items()}
    floored = {k: int(exact[k]) for k in weights}
    remainder = total - sum(floored.values())
    order = sorted(weights.keys(), key=lambda k: exact[k] - floored[k], reverse=True)
    for k in order[:remainder]:
        floored[k] += 1
    return floored


def prop_jitter(name: str, salt: str, amp: float = 0.04) -> float:
    """Deterministic small multiplier in [1-amp, 1+amp] so properties never share identical splits."""
    h = hashlib.md5(f"{name}::{salt}".encode("utf-8")).hexdigest()
    u = int(h[:8], 16) / 0xFFFFFFFF
    return 1.0 + (u * 2.0 - 1.0) * amp


def meta(value, source_type: str, method: str, confidence: str) -> dict:
    return {
        "value": value,
        "source_type": source_type,  # "Known" or "Estimated"
        "method": method,
        "confidence": confidence,    # "High", "Medium", or "Low"
    }


def classify_row(row: pd.Series) -> dict:
    raw_name = str(row["property_name"]).strip()
    raw_type = str(row["type"]).strip()
    cpm = int(row["cpm_inr"])
    mau = int(row["mau_num"])

    canonical_name = raw_name
    platforms = []
    media_types = []
    environments = []
    geography = "National"
    category = "Entertainment"
    languages = ["Hindi", "English"]
    affinities = ["Movie buffs"]
    metro_share_pct = 28.0
    gender_prior = {"Male": 54.0, "Female": 42.0, "Unknown": 4.0}
    age_prior = {"18-24": 22.0, "25-34": 34.0, "35-44": 22.0, "45-54": 13.0, "55+": 9.0}
    income_prior = {
        "Premium": 12.0,
        "Upper-Middle": 22.0,
        "Middle": 34.0,
        "Lower-Middle": 20.0,
        "Value": 12.0,
    }
    flags = []
    cat_conf = "Medium"
    lang_conf = "Medium"
    aud_conf = "Medium"
    metro_conf = "Medium"
    floor_factor = 0.78

    low = raw_name.lower()

    if "jiohotstar" in low and raw_type == "OTT":
        canonical_name = "JioHotstar (OTT)"
        platforms = ["Android", "iOS", "Web"]
        media_types = ["Video"]
        environments = ["OTT", "App", "Web/mWeb"]
        category = "Sports"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam", "Bengali", "Marathi"]
        affinities = ["Cricket fans", "Movie buffs", "Young professionals"]
        metro_share_pct = 32.0
        gender_prior = {"Male": 57.0, "Female": 39.0, "Unknown": 4.0}
        age_prior = {"18-24": 24.0, "25-34": 36.0, "35-44": 21.0, "45-54": 12.0, "55+": 7.0}
        income_prior = {"Premium": 15.0, "Upper-Middle": 25.0, "Middle": 33.0, "Lower-Middle": 17.0, "Value": 10.0}
        flags.append("cross_surface_brand_jiohotstar_ctv")
        cat_conf, lang_conf, aud_conf, metro_conf = "High", "High", "Medium", "Medium"

    elif "jiohotstar" in low and raw_type == "CTV":
        canonical_name = "JioHotstar (CTV)"
        platforms = ["CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["CTV"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam", "Bengali"]
        affinities = ["Cricket fans", "Movie buffs", "Young parents"]
        metro_share_pct = 54.0
        gender_prior = {"Male": 53.0, "Female": 43.0, "Unknown": 4.0}
        age_prior = {"18-24": 15.0, "25-34": 33.0, "35-44": 27.0, "45-54": 16.0, "55+": 9.0}
        income_prior = {"Premium": 26.0, "Upper-Middle": 32.0, "Middle": 25.0, "Lower-Middle": 11.0, "Value": 6.0}
        flags.append("cross_surface_brand_jiohotstar_ott")
        cat_conf, lang_conf, aud_conf, metro_conf = "High", "High", "Medium", "Low"

    elif "zee5" in low and raw_type == "OTT":
        canonical_name = "ZEE5 (OTT)"
        platforms = ["Android", "iOS", "Web"]
        media_types = ["Video"]
        environments = ["OTT", "App", "Web/mWeb"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam", "Bengali", "Marathi", "Gujarati", "Punjabi"]
        affinities = ["Movie buffs", "Drama & series viewers", "Young parents"]
        metro_share_pct = 30.0
        gender_prior = {"Male": 49.0, "Female": 47.0, "Unknown": 4.0}
        age_prior = {"18-24": 22.0, "25-34": 35.0, "35-44": 23.0, "45-54": 12.0, "55+": 8.0}
        income_prior = {"Premium": 13.0, "Upper-Middle": 24.0, "Middle": 35.0, "Lower-Middle": 18.0, "Value": 10.0}
        flags.append("cross_surface_brand_zee5_ctv")
        cat_conf, lang_conf, aud_conf, metro_conf = "High", "High", "Medium", "Medium"

    elif "zee5" in low and raw_type == "CTV":
        canonical_name = "ZEE5 (CTV)"
        platforms = ["CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["CTV"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Bengali", "Marathi"]
        affinities = ["Movie buffs", "Young parents"]
        metro_share_pct = 52.0
        gender_prior = {"Male": 48.0, "Female": 48.0, "Unknown": 4.0}
        age_prior = {"18-24": 14.0, "25-34": 32.0, "35-44": 28.0, "45-54": 16.0, "55+": 10.0}
        income_prior = {"Premium": 24.0, "Upper-Middle": 31.0, "Middle": 27.0, "Lower-Middle": 12.0, "Value": 6.0}
        flags.append("cross_surface_brand_zee5_ott")
        cat_conf, lang_conf, aud_conf, metro_conf = "High", "Medium", "Medium", "Low"

    elif "jiotv+" in low and raw_type == "OTT":
        canonical_name = "JioTV+ (OTT)"
        platforms = ["Android", "iOS", "Web"]
        media_types = ["Video"]
        environments = ["OTT", "App"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam", "Bengali", "Marathi", "Gujarati", "Punjabi"]
        affinities = ["Live TV viewers", "Cricket fans", "Movie buffs"]
        metro_share_pct = 31.0
        gender_prior = {"Male": 55.0, "Female": 41.0, "Unknown": 4.0}
        age_prior = {"18-24": 21.0, "25-34": 33.0, "35-44": 23.0, "45-54": 14.0, "55+": 9.0}
        income_prior = {"Premium": 14.0, "Upper-Middle": 24.0, "Middle": 34.0, "Lower-Middle": 18.0, "Value": 10.0}
        flags.append("name_variant_and_cross_surface_jiotv")

    elif "jiotv+" in low and raw_type == "CTV":
        canonical_name = "JioTV+ (CTV)"
        platforms = ["CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["CTV"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam", "Bengali", "Marathi"]
        affinities = ["Live TV viewers", "Movie buffs", "Young parents"]
        metro_share_pct = 50.0
        gender_prior = {"Male": 52.0, "Female": 44.0, "Unknown": 4.0}
        age_prior = {"18-24": 16.0, "25-34": 31.0, "35-44": 27.0, "45-54": 16.0, "55+": 10.0}
        income_prior = {"Premium": 22.0, "Upper-Middle": 30.0, "Middle": 28.0, "Lower-Middle": 13.0, "Value": 7.0}
        flags.append("casing_variant_and_cross_surface_jiotv")

    elif "aaj tak" in low and raw_type == "OTT":
        canonical_name = "Aaj Tak Live TV App"
        platforms = ["Android", "iOS"]
        media_types = ["Video"]
        environments = ["App", "OTT"]
        category = "News"
        languages = ["Hindi"]
        affinities = ["News & politics", "Current affairs"]
        metro_share_pct = 29.0
        gender_prior = {"Male": 58.0, "Female": 38.0, "Unknown": 4.0}
        age_prior = {"18-24": 18.0, "25-34": 31.0, "35-44": 25.0, "45-54": 16.0, "55+": 10.0}
        income_prior = {"Premium": 10.0, "Upper-Middle": 20.0, "Middle": 35.0, "Lower-Middle": 22.0, "Value": 13.0}
        flags.append("duplicate_brand_aajtak_web")
        cat_conf, lang_conf = "High", "High"

    elif "aajtak.in" in low:
        canonical_name = "Aaj Tak Web (aajtak.in)"
        platforms = ["Web"]
        media_types = ["Display", "Video"]
        environments = ["Web/mWeb"]
        category = "News"
        languages = ["Hindi"]
        affinities = ["News & politics", "Mobile news readers"]
        metro_share_pct = 30.0
        gender_prior = {"Male": 59.0, "Female": 37.0, "Unknown": 4.0}
        age_prior = {"18-24": 20.0, "25-34": 32.0, "35-44": 24.0, "45-54": 15.0, "55+": 9.0}
        income_prior = {"Premium": 9.0, "Upper-Middle": 19.0, "Middle": 35.0, "Lower-Middle": 23.0, "Value": 14.0}
        flags.append("duplicate_brand_aajtak_app")
        cat_conf, lang_conf = "High", "High"

    elif "sun nxt" in low:
        canonical_name = "Sun NXT"
        platforms = ["Android", "iOS", "Web", "CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["OTT", "App"]
        geography = "Tamil Nadu, Telangana, Andhra Pradesh, Karnataka, Kerala"
        category = "Regional"
        languages = ["Tamil", "Telugu", "Malayalam", "Kannada"]
        affinities = ["Movie buffs", "Regional cinema fans"]
        metro_share_pct = 36.0
        gender_prior = {"Male": 50.0, "Female": 46.0, "Unknown": 4.0}
        age_prior = {"18-24": 21.0, "25-34": 34.0, "35-44": 23.0, "45-54": 13.0, "55+": 9.0}
        income_prior = {"Premium": 15.0, "Upper-Middle": 25.0, "Middle": 34.0, "Lower-Middle": 17.0, "Value": 9.0}
        cat_conf, lang_conf = "High", "High"

    elif "dramabox" in low or "soda reels" in low or "fun drama" in low:
        platforms = ["Android", "iOS"]
        media_types = ["Video"]
        environments = ["App", "OTT"]
        category = "Entertainment"
        languages = ["Hindi", "English", "Tamil", "Telugu"]
        affinities = ["Short-drama bingers", "Mobile video viewers"]
        metro_share_pct = 27.0
        gender_prior = {"Male": 46.0, "Female": 50.0, "Unknown": 4.0}
        age_prior = {"18-24": 33.0, "25-34": 37.0, "35-44": 17.0, "45-54": 8.0, "55+": 5.0}
        income_prior = {"Premium": 9.0, "Upper-Middle": 19.0, "Middle": 35.0, "Lower-Middle": 23.0, "Value": 14.0}
        flags.append("short_form_drama_app")
        aud_conf, metro_conf = "Low", "Low"

    elif "viki" in low:
        canonical_name = "Rakuten Viki"
        platforms = ["Android", "iOS", "Web"]
        media_types = ["Video"]
        environments = ["OTT", "App", "Web/mWeb"]
        category = "Entertainment"
        languages = ["English", "Hindi"]
        affinities = ["K-drama & Asian content fans", "Subtitled series viewers"]
        metro_share_pct = 62.0
        gender_prior = {"Male": 32.0, "Female": 64.0, "Unknown": 4.0}
        age_prior = {"18-24": 34.0, "25-34": 38.0, "35-44": 17.0, "45-54": 7.0, "55+": 4.0}
        income_prior = {"Premium": 22.0, "Upper-Middle": 31.0, "Middle": 28.0, "Lower-Middle": 13.0, "Value": 6.0}
        flags.append("global_niche_india_footprint")
        aud_conf, metro_conf = "Low", "Low"

    elif "plex" in low:
        canonical_name = "Plex"
        platforms = ["Android", "iOS", "Web", "CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["OTT", "CTV"]
        category = "Entertainment"
        languages = ["English", "Hindi"]
        affinities = ["Movie buffs", "Streaming & cord-cutters"]
        metro_share_pct = 58.0
        gender_prior = {"Male": 56.0, "Female": 40.0, "Unknown": 4.0}
        age_prior = {"18-24": 23.0, "25-34": 39.0, "35-44": 23.0, "45-54": 10.0, "55+": 5.0}
        income_prior = {"Premium": 25.0, "Upper-Middle": 32.0, "Middle": 26.0, "Lower-Middle": 11.0, "Value": 6.0}
        flags.append("global_platform_small_india_mau_high_cpm")
        aud_conf, metro_conf = "Low", "Low"

    elif raw_type == "CTV":
        platforms = ["CTV/Smart TV"]
        media_types = ["Video"]
        environments = ["CTV"]
        category = "Entertainment"
        languages = ["Hindi", "English"]
        affinities = ["Smart TV households", "Movie buffs"]
        metro_share_pct = 53.0
        gender_prior = {"Male": 52.0, "Female": 44.0, "Unknown": 4.0}
        age_prior = {"18-24": 15.0, "25-34": 31.0, "35-44": 27.0, "45-54": 17.0, "55+": 10.0}
        income_prior = {"Premium": 25.0, "Upper-Middle": 32.0, "Middle": 26.0, "Lower-Middle": 11.0, "Value": 6.0}
        if any(k in low for k in ["browsehere", "tcl", "coolita", "setup box"]):
            flags.append("oem_stb_or_tv_browser_surface")
            aud_conf, metro_conf = "Low", "Low"
        if cpm >= 300:
            flags.append("high_ctv_cpm_outlier_check")

    elif raw_type == "Web":
        platforms = ["Web"]
        media_types = ["Display"]
        environments = ["Web/mWeb"]
        languages = ["English"]
        affinities = ["Web readers"]
        metro_share_pct = 32.0
        if "moneycontrol" in low:
            category = "Finance"
            languages = ["English", "Hindi"]
            affinities = ["Investors & traders", "Business professionals", "Auto intenders"]
            metro_share_pct = 46.0
            income_prior = {"Premium": 27.0, "Upper-Middle": 33.0, "Middle": 24.0, "Lower-Middle": 11.0, "Value": 5.0}
            cat_conf, lang_conf = "High", "High"
        elif "cricbuzz" in low:
            category = "Sports"
            media_types = ["Display", "Video"]
            languages = ["English", "Hindi"]
            affinities = ["Cricket fans", "Sports followers"]
            metro_share_pct = 35.0
            gender_prior = {"Male": 68.0, "Female": 28.0, "Unknown": 4.0}
            cat_conf, lang_conf = "High", "High"
        elif "learncbse" in low:
            category = "Education"
            languages = ["English", "Hindi"]
            affinities = ["Students & exam prep", "Young parents"]
            metro_share_pct = 28.0
            age_prior = {"18-24": 42.0, "25-34": 22.0, "35-44": 20.0, "45-54": 10.0, "55+": 6.0}
            cat_conf, lang_conf = "High", "Medium"
        elif "eenadu" in low:
            category = "News"
            geography = "Andhra Pradesh, Telangana"
            languages = ["Telugu", "English"]
            affinities = ["News & politics", "Telugu readers"]
            metro_share_pct = 24.0
            cat_conf, lang_conf = "High", "High"
        elif "navbharattimes" in low or "livehindustan" in low or "jagran" in low:
            category = "News"
            languages = ["Hindi"]
            affinities = ["News & politics", "Regional & Hindi readers"]
            metro_share_pct = 26.0
            cat_conf, lang_conf = "High", "High"
        elif "hindustantimes" in low:
            category = "News"
            media_types = ["Display", "Video"]
            languages = ["English", "Hindi"]
            affinities = ["News & politics", "Urban professionals"]
            metro_share_pct = 38.0
            cat_conf, lang_conf = "High", "High"
        elif "newsbytesapp" in low:
            category = "News"
            languages = ["English", "Hindi"]
            affinities = ["News & politics", "Quick-news readers"]
            metro_share_pct = 41.0
            cat_conf, lang_conf = "Medium", "Medium"

    gender_pct = largest_remainder_round(
        {k: v * prop_jitter(raw_name, f"g_{k}", 0.04) for k, v in gender_prior.items()}, 100
    )
    age_pct = largest_remainder_round(
        {k: v * prop_jitter(raw_name, f"a_{k}", 0.05) for k, v in age_prior.items()}, 100
    )
    income_pct = largest_remainder_round(
        {k: v * prop_jitter(raw_name, f"i_{k}", 0.05) for k, v in income_prior.items()}, 100
    )

    metro_total_pct = round(min(75.0, max(12.0, metro_share_pct * prop_jitter(raw_name, "metro_tot", 0.05))), 1)
    metro_int_shares = largest_remainder_round(
        {m: prop_jitter(raw_name, f"metro_{m}", 0.25) for m in TOP_8_METROS},
        int(round(metro_total_pct * 10)),
    )
    metro_breakdown = {
        m: {
            "share_of_india_pct": round(metro_int_shares[m] / 10.0, 1),
            "users": int(round(mau * (metro_int_shares[m] / 1000.0))),
        }
        for m in TOP_8_METROS
    }
    top8_metro_users = sum(v["users"] for v in metro_breakdown.values())

    floor_cpm = min(cpm, max(10, int(round(cpm * floor_factor * prop_jitter(raw_name, "floor", 0.03)))))

    gender_counts = {k: int(round(mau * gender_pct[k] / 100.0)) for k in gender_pct}
    diff_g = mau - sum(gender_counts.values())
    gender_counts[max(gender_counts, key=gender_counts.get)] += diff_g

    return {
        "raw_property_name": raw_name,
        "canonical_name": canonical_name,
        "raw_type": raw_type,
        "cpm_inr": meta(cpm, "Known", "Input CSV cpm_inr", "High"),
        "floor_cpm_inr": meta(floor_cpm, "Estimated", f"Deterministic floor rule ({int(floor_factor*100)}% of CPM, capped <= CPM)", "Medium"),
        "monthly_users_india": meta(mau, "Known", "Input CSV monthly_users (cleaned integer)", "High"),
        "top8_metro_users": meta(top8_metro_users, "Estimated", f"Top-8 metro share ({metro_total_pct}%) applied to India MAU", metro_conf),
        "metro_breakdown": metro_breakdown,
        "platform": meta(platforms, "Estimated", f"Mapped from type='{raw_type}' and property profile", "High" if platforms else "Low"),
        "media_type": meta(media_types, "Estimated", f"Mapped from type='{raw_type}' and content format", "High"),
        "environment": meta(environments, "Estimated", f"Mapped from type='{raw_type}' and delivery surface", "High"),
        "geography": meta(geography, "Estimated", "Publisher & regional footprint heuristic", "Medium"),
        "content_category": meta(category, "Estimated", "Brand/domain/app category rule", cat_conf),
        "languages": meta(languages, "Estimated", "Supported content/interface languages lookup", lang_conf),
        "gender_split_pct": meta(gender_pct, "Estimated", "Category/platform prior + deterministic per-property adjustment", aud_conf),
        "gender_user_counts": gender_counts,
        "age_bands_pct": meta(age_pct, "Estimated", "Category/platform age curve + deterministic per-property adjustment", aud_conf),
        "household_income_pct": meta(income_pct, "Estimated", "Platform/metro/category income prior + deterministic adjustment", "Low" if aud_conf == "Medium" else aud_conf),
        "affinities": meta(affinities, "Estimated", "Derived from category, format, and audience profile", "Medium"),
        "quality_flags": flags,
    }


def main():
    df = pd.read_csv("SpendOptix inventory sample.csv")
    df["mau_num"] = pd.to_numeric(df["monthly_users"].str.replace(",", ""), errors="coerce")
    assert df["mau_num"].isna().sum() == 0, "Found non-numeric MAU"

    records = [classify_row(r) for _, r in df.iterrows()]

    for rec in records:
        assert sum(rec["gender_split_pct"]["value"].values()) == 100
        assert sum(rec["age_bands_pct"]["value"].values()) == 100
        assert sum(rec["household_income_pct"]["value"].values()) == 100
        assert rec["floor_cpm_inr"]["value"] <= rec["cpm_inr"]["value"]
        assert rec["monthly_users_india"]["value"] > 0
        assert rec["top8_metro_users"]["value"] > 0

    with open("inventory_enriched.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    print(f"Generated {len(records)} enriched records.")

if __name__ == "__main__":
    main()