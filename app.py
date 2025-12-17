import sys
import os
import json
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from data_config import DEFAULT_INPUTS
from historical_data import HISTORICAL_EVENTS
from agents import get_llm


# FORCE UTF-8 ENCODING to fix "UnicodeEncodeError" on some terminals/loggers
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    # Some environments may not support reconfigure(); safe to ignore.
    pass


def _extract_json_from_text(text: str) -> dict:
    """
    Best-effort extraction of a JSON object from an LLM response.
    Handles raw JSON or ```json fenced blocks.
    """
    if not text:
        return {}
    s = text.strip()
    if s.startswith("```"):
        # Strip leading fence and optional language
        s = s.split("\n", 1)[-1]
        if s.endswith("```"):
            s = s[: -len("```")]
        s = s.strip()
    try:
        return json.loads(s)
    except Exception:
        # Try to find the first {...} block
        start = s.find("{")
        end = s.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(s[start : end + 1])
            except Exception:
                return {}
    return {}


def _sanitize_for_llm(prompt: str) -> str:
    """
    Some client stacks can incorrectly try to encode prompts as ASCII.
    To avoid UnicodeEncodeError, convert any non-ASCII chars into \\uXXXX escapes.
    """
    if not isinstance(prompt, str):
        prompt = str(prompt)
    return prompt.encode("ascii", "backslashreplace").decode("ascii")


# Ensure .env is loaded for the Streamlit process (so `export` isn't required).
# Note: In some IDE setups, the AI tooling can't read `.env` due to ignore rules,
# but the running Python process can still load it from disk.
load_dotenv(dotenv_path=str(Path(__file__).with_name(".env")), override=True)
load_dotenv(override=True)

ASSETS_DIR = Path(__file__).with_name("assets")
INPUT_CARD_IMAGES = {
    # keyname -> filename inside ./assets
    "social_signals": "social_listening_analytics",
    "media_spend": "digital_media_spend_analytics",
    "trade_spend": "trade_spend_analytics",
    "digital_shelf": "digital_shelf_analytics",
    "hard_signals": "hard_demand_signals",
}


def _resolve_asset_image(keyname: str) -> Optional[Path]:
    base = INPUT_CARD_IMAGES.get(keyname)
    if not base:
        return None
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = ASSETS_DIR / f"{base}{ext}"
        if p.exists():
            return p
    return None


def gemini_social_map(current_alert: dict, sku: dict, geo: dict) -> dict:
    """
    Use Gemini to infer archetype + map to category and relevant HUL brands.
    Returns a dict with keys: archetype, mapped_category, relevant_brands.
    """
    llm = get_llm()
    prompt = f"""
You are the 'Social & Semantic Analyst' for a demand-sensing prototype.

Given the CURRENT ALERT JSON, infer:
- archetype (choose one): VIRAL_ROUTINE, VIRAL_PRODUCT_DISCOVERY, ENV_CRISIS, BRAND_CRISIS, CAMPAIGN_SUCCESS, COMPETITOR_FAIL, INGREDIENT_TREND, UNKNOWN
- mapped_category (use the alert's mapped_category if present, else infer one)
- relevant_brands: a short list of relevant HUL B&W / Personal Care brands for this category.

Return ONLY valid JSON with exactly these keys:
{{"archetype": "...", "mapped_category": "...", "relevant_brands": ["..."]}}

SKU CONTEXT: {json.dumps(sku, ensure_ascii=True)}
GEO CONTEXT: {json.dumps(geo, ensure_ascii=True)}
CURRENT ALERT: {json.dumps(current_alert, ensure_ascii=True)}
"""
    resp = llm.invoke(_sanitize_for_llm(prompt))
    return _extract_json_from_text(getattr(resp, "content", str(resp)))


def gemini_historical_lookup(current_alert: dict, mapped_category: str) -> dict:
    """
    Use Gemini to pick the best historical analogy from the full HISTORICAL_EVENTS list.
    Returns: event_name, uplift_pct, lag_hours, affected_hul_brands (or default message).
    """
    llm = get_llm()
    prompt = f"""
You are doing historical analogy matching for demand sensing.

Given:
1) a CURRENT ALERT (with trigger_topic, velocity_multiplier, sentiment_score, keywords, etc.)
2) a list of HISTORICAL_EVENTS

Select the single BEST matching historical event.
Matching is based on: archetype similarity, keyword overlap, and category similarity.

Return ONLY valid JSON with exactly these keys:
{{
  "event_name": "..." | null,
  "uplift_pct": number | null,
  "lag_hours": number | null,
  "affected_hul_brands": ["..."],
  "message": "..."  // use "No direct historical analogy found" if no good match
}}

CURRENT MAPPED CATEGORY: {mapped_category}
CURRENT ALERT: {json.dumps(current_alert, ensure_ascii=True)}
HISTORICAL_EVENTS: {json.dumps(HISTORICAL_EVENTS, ensure_ascii=True)}
"""
    resp = llm.invoke(_sanitize_for_llm(prompt))
    out = _extract_json_from_text(getattr(resp, "content", str(resp)))
    if not out:
        return {
            "event_name": None,
            "uplift_pct": None,
            "lag_hours": None,
            "affected_hul_brands": [],
            "message": "No direct historical analogy found",
        }
    if "message" not in out:
        out["message"] = "OK" if out.get("event_name") else "No direct historical analogy found"
    if "affected_hul_brands" not in out or out["affected_hul_brands"] is None:
        out["affected_hul_brands"] = []
    return out


def pick_current_alert_for_sku(inputs: dict) -> tuple[dict | None, str]:
    """
    Pick the most SKU-relevant alert instead of the highest-velocity alert overall.
    This avoids nonsensical outputs (e.g., fairness cream controversy driving sunscreen forecast).
    """
    sku = inputs.get("sku", {}) or {}
    sku_query = str(sku.get("query") or "").lower()
    sku_category = str(sku.get("category") or "").lower()

    desired_mapped = None
    if "sun" in sku_category or "spf" in sku_query or "sunscreen" in sku_query:
        desired_mapped = "SUN_CARE"

    social_alerts = (inputs.get("social_signals", {}) or {}).get("social_alerts", []) or []
    if not isinstance(social_alerts, list) or not social_alerts:
        return None, "No alerts available"

    sku_terms = {t for t in ["spf", "spf 50", "sunscreen", "sunburn", "uv"] if t in sku_query} or set()

    best = None
    best_score = -1e9
    for a in social_alerts:
        if not isinstance(a, dict):
            continue
        try:
            v = float(a.get("velocity_multiplier") or 0)
        except Exception:
            v = 0.0

        mapped = str(a.get("mapped_category") or "").strip()
        keywords = [str(k).lower() for k in (a.get("top_keywords") or [])]
        trigger = str(a.get("trigger_topic") or "").lower()

        overlap = 0
        for term in sku_terms:
            if any(term in kw for kw in keywords) or term in trigger:
                overlap += 1

        score = v + (5.0 * overlap)
        if desired_mapped and mapped == desired_mapped:
            score += 10.0

        if score > best_score:
            best_score = score
            best = a

    if not best:
        return None, "No suitable alert"

    mapped = str(best.get("mapped_category") or "").strip()
    if desired_mapped and mapped == desired_mapped:
        return best, f"Picked SKU-relevant alert (mapped_category={desired_mapped})"
    if sku_terms:
        return best, "Picked best alert by velocity + SKU keyword overlap"
    return best, "Picked best alert by velocity (no SKU keyword match available)"


def _safe_json_loads_maybe(value):
    """Best-effort: if a string looks like JSON, parse it; otherwise return as-is."""
    if not isinstance(value, str):
        return value
    s = value.strip()
    if not s:
        return value
    if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
        try:
            return json.loads(s)
        except Exception:
            return value
    return value


def _dict_to_kv_df(d):
    rows = []
    for k, v in (d or {}).items():
        if isinstance(v, (dict, list)):
            v_out = json.dumps(v, ensure_ascii=False)
        else:
            v_out = v
        rows.append({"key": k, "value": v_out})
    return pd.DataFrame(rows)


def _kv_df_to_dict(df):
    out = {}
    if df is None or df.empty:
        return out
    for _, row in df.iterrows():
        k = row.get("key")
        if k is None or str(k).strip() == "":
            continue
        v = row.get("value")
        out[str(k)] = _safe_json_loads_maybe(v)
    return out


def render_json_editor(value, *, editor_key: str):
    """
    Render a Streamlit data_editor for a JSON-like object and return the updated value.

    - dict -> key/value table (nested values stored as JSON strings)
    - list[dict] -> DataFrame editor
    - other -> single-cell editor
    """
    if isinstance(value, dict):
        df = _dict_to_kv_df(value)
        edited = st.data_editor(
            df,
            key=editor_key,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
        )
        return _kv_df_to_dict(edited)

    if isinstance(value, list) and (len(value) == 0 or isinstance(value[0], dict)):
        df = pd.DataFrame(value)
        edited = st.data_editor(
            df,
            key=editor_key,
            num_rows="dynamic",
            use_container_width=True,
        )
        # Convert NaNs to None for nicer JSON semantics.
        return json.loads(edited.to_json(orient="records"))

    df = pd.DataFrame([{"value": value}])
    edited = st.data_editor(df, key=editor_key, num_rows="fixed", hide_index=True)
    return edited.iloc[0]["value"]


def compute_social_features(inputs: dict) -> dict:
    social = inputs.get("social_signals", {}) or {}
    alerts = social.get("social_alerts")

    # New schema: list of alert dicts
    if isinstance(alerts, list):
        velocity = []
        sentiment = []
        neg = 0
        pos = 0
        keywords = {}
        categories = {}
        alert_types = {}

        for a in alerts:
            try:
                vm = float(a.get("velocity_multiplier") or 0)
                velocity.append(vm)
            except Exception:
                pass
            try:
                ss = float(a.get("sentiment_score") or 0)
                sentiment.append(ss)
                if ss < 0:
                    neg += 1
                elif ss > 0:
                    pos += 1
            except Exception:
                pass

            for kw in (a.get("top_keywords") or []):
                k = str(kw).strip().lower()
                if not k:
                    continue
                keywords[k] = keywords.get(k, 0) + 1

            cat = str(a.get("mapped_category") or "").strip()
            if cat:
                categories[cat] = categories.get(cat, 0) + 1

            t = str(a.get("alert_type") or "").strip()
            if t:
                alert_types[t] = alert_types.get(t, 0) + 1

        n = max(len(alerts), 1)
        avg_velocity = sum(velocity) / len(velocity) if velocity else 0.0
        max_velocity = max(velocity) if velocity else 0.0
        avg_sent = sum(sentiment) / len(sentiment) if sentiment else 0.0

        top_keywords = sorted(keywords.items(), key=lambda x: (-x[1], x[0]))[:8]
        top_categories = sorted(categories.items(), key=lambda x: (-x[1], x[0]))[:6]

        return {
            "alerts_count": int(len(alerts)),
            "social_velocity_avg": round(avg_velocity, 3),
            "social_velocity_max": round(max_velocity, 3),
            "net_sentiment_score": round(avg_sent, 3),
            "negative_alert_share": round(neg / n, 4),
            "positive_alert_share": round(pos / n, 4),
            "top_keywords": [k for k, _ in top_keywords],
            "top_mapped_categories": [c for c, _ in top_categories],
            "alert_type_mix": alert_types,
        }

    # Legacy schema (kept for backward compatibility if you paste it back later)
    summary = social.get("summary_metrics", {}) or {}
    sent = social.get("sentiment_analysis", {}) or {}
    mentions = social.get("sample_mentions", []) or []
    influencers = (social.get("influencer_data", {}) or {}).get("top_authors", []) or []

    total_volume = float(summary.get("total_volume") or 0)
    total_reach = float(summary.get("total_reach") or 0)
    total_eng = float(summary.get("total_engagement") or 0)
    velocity_index = float(summary.get("velocity_index") or 0)
    net_sent = float(summary.get("net_sentiment_score") or 0)

    positive = float(sent.get("positive") or 0)
    negative = float(sent.get("negative") or 0)
    neutral = float(sent.get("neutral") or 0)
    sent_total = max(positive + negative + neutral, 1.0)

    purchase_intent = 0
    complaints = 0
    oos_risk = 0
    for m in mentions:
        intent = str(m.get("intent_label") or "").upper()
        text = str(m.get("text") or "").lower()
        if "PURCHASE" in intent:
            purchase_intent += 1
        if "COMPLAINT" in intent:
            complaints += 1
        if "out of stock" in text or "oos" in text:
            oos_risk += 1

    influencer_reach = 0.0
    for a in influencers:
        try:
            influencer_reach += float(a.get("reach") or 0)
        except Exception:
            pass

    engagement_rate = (total_eng / total_reach) if total_reach else 0.0

    return {
        "social_velocity_index": round(velocity_index, 3),
        "net_sentiment_score": round(net_sent, 3),
        "sentiment_negative_share": round(negative / sent_total, 4),
        "engagement_rate": round(engagement_rate, 6),
        "purchase_intent_rate": round(purchase_intent / max(len(mentions), 1), 4),
        "complaint_rate": round(complaints / max(len(mentions), 1), 4),
        "oos_risk_mention_rate": round(oos_risk / max(len(mentions), 1), 4),
        "influencer_reach_total": int(influencer_reach),
        "social_volume_total": int(total_volume),
    }


def compute_deterministic_features(inputs: dict) -> dict:
    trade = inputs.get("trade_spend", {}) or {}
    media = inputs.get("media_spend", {}) or {}
    shelf = inputs.get("digital_shelf", {}) or {}
    hard = inputs.get("hard_signals", {}) or {}

    # Trade: ROAS velocity index = mean(current_roas / target_roas_goal) over campaigns where available.
    trade_campaigns = trade.get("active_campaigns", []) or []
    roas_ratios = []
    for c in trade_campaigns:
        rt = (c.get("real_time_metrics", {}) or {})
        attrs = (c.get("ad_attributes", {}) or {})
        current = rt.get("current_roas")
        target = attrs.get("target_roas_goal")
        if current is None or target in (None, 0, 0.0):
            continue
        try:
            roas_ratios.append(float(current) / float(target))
        except Exception:
            continue
    roas_velocity = sum(roas_ratios) / len(roas_ratios) if roas_ratios else 0.0

    # Media: Traffic lift index (mock) = overall CTR / benchmark CTR (1.0%).
    media_campaigns = media.get("active_campaigns", []) or []
    total_impr = 0.0
    total_clicks = 0.0
    for c in media_campaigns:
        rt = (c.get("real_time_metrics", {}) or {})
        try:
            total_impr += float(rt.get("impressions") or 0)
            total_clicks += float(rt.get("clicks") or 0)
        except Exception:
            pass
    overall_ctr_pct = (100.0 * total_clicks / total_impr) if total_impr else 0.0
    traffic_lift_index = (overall_ctr_pct / 1.0) if overall_ctr_pct else 0.0

    # Shelf: Visibility score (0-100-ish) from rank + share-of-shelf + above-the-fold + banner.
    svm = shelf.get("shelf_visibility_metrics", {}) or {}
    organic_rank = svm.get("organic_rank")
    sponsored_rank = svm.get("sponsored_rank")
    share_page_1 = float(svm.get("share_of_shelf_page_1") or 0)
    above_fold = bool(svm.get("is_visible_above_fold")) if "is_visible_above_fold" in svm else False
    banner_active = bool((svm.get("banner_presence", {}) or {}).get("is_active"))

    rank_penalty = 0.0
    try:
        if organic_rank is not None:
            rank_penalty += max(0.0, (float(organic_rank) - 1.0) * 6.0)
        if sponsored_rank is not None:
            rank_penalty += max(0.0, (float(sponsored_rank) - 1.0) * 3.0)
    except Exception:
        pass

    visibility_score = 50.0 + (share_page_1 * 200.0)
    visibility_score += 10.0 if above_fold else 0.0
    visibility_score += 7.0 if banner_active else 0.0
    visibility_score -= rank_penalty
    visibility_score = max(0.0, min(100.0, visibility_score))

    # Hard signals: POS acceleration factor = last window vs previous window.
    pos_stream = hard.get("pos_velocity_stream", {}) or {}
    history = pos_stream.get("history_window", []) or []
    pos_accel = 0.0
    if len(history) >= 2:
        try:
            last_qty = float(history[-1].get("qty_sold") or 0)
            prev_qty = float(history[-2].get("qty_sold") or 0)
            pos_accel = ((last_qty / prev_qty) - 1.0) if prev_qty else 0.0
        except Exception:
            pos_accel = 0.0

    # Plan variance: Day N+1 gap (orders vs plan) from planning horizon.
    planning = hard.get("planning_horizon_n_plus_10", {}) or {}
    buckets = planning.get("daily_buckets", []) or []
    day_n1_gap = None
    day_n1_plan = None
    for b in buckets:
        if str(b.get("day_index")) == "N+1":
            day_n1_gap = b.get("gap_orders_vs_plan")
            day_n1_plan = b.get("consensus_demand_plan")
            break

    return {
        "trade_roas_velocity_index": round(float(roas_velocity), 4),
        "media_overall_ctr_pct": round(float(overall_ctr_pct), 3),
        "media_traffic_lift_index": round(float(traffic_lift_index), 3),
        "shelf_visibility_score": round(float(visibility_score), 2),
        "hard_pos_acceleration_factor": round(float(pos_accel), 4),
        "plan_variance_day_n_plus_1": day_n1_gap,
        "plan_day_n_plus_1": day_n1_plan,
    }


def compute_supply_policy(inputs: dict, social_feats: dict, det_feats: dict) -> dict:
    """
    Mock orchestrator: combine demand signal (plan + POS spike) vs effective supply (on-hand - safety stock).
    """
    hard = inputs.get("hard_signals", {}) or {}
    inv = hard.get("inventory_status", {}) or {}
    planning = hard.get("planning_horizon_n_plus_10", {}) or {}
    buckets = planning.get("daily_buckets", []) or []

    on_hand = float(inv.get("current_stock_on_hand_units") or 0)
    safety = float(inv.get("safety_stock_norm_units") or 0)
    effective_supply = max(0.0, on_hand - safety)

    plan_n1 = None
    for b in buckets:
        if str(b.get("day_index")) == "N+1":
            plan_n1 = float(b.get("consensus_demand_plan") or 0)
            break

    # Demand projection: take the higher of (plan) or (POS-implied daily run rate) and apply a small social lift.
    pos_stream = hard.get("pos_velocity_stream", {}) or {}
    history = pos_stream.get("history_window", []) or []
    pos_daily_rate = 0.0
    if history:
        try:
            # 3-hour windows => ~8 windows per day
            pos_daily_rate = float(history[-1].get("qty_sold") or 0) * 8.0
        except Exception:
            pos_daily_rate = 0.0

    base_demand = max(plan_n1 or 0.0, pos_daily_rate)
    velocity_signal = (
        social_feats.get("social_velocity_index")
        or social_feats.get("social_velocity_avg")
        or social_feats.get("social_velocity_max")
        or 0
    )
    social_lift = 1.0 + min(0.25, max(0.0, float(velocity_signal) / 10.0))
    projected_demand = base_demand * social_lift

    projected_fill_rate = min(1.0, (effective_supply / projected_demand)) if projected_demand else 1.0

    action = "MAINTAIN"
    if projected_fill_rate < 0.85:
        action = "TRIGGER STO"

    return {
        "projected_demand_units": int(round(projected_demand)),
        "effective_supply_units": int(round(effective_supply)),
        "projected_fill_rate_day_n_plus_1": round(projected_fill_rate * 100.0, 1),
        "action": action,
        "rationale": {
            "plan_day_n_plus_1": plan_n1,
            "pos_implied_daily_rate": round(pos_daily_rate, 1),
            "social_lift_multiplier": round(social_lift, 3),
        },
    }

def main():
    st.set_page_config(page_title="HUL Hybrid Demand Sensing", layout="wide")

    if "inputs" not in st.session_state:
        # Deep copy via JSON to avoid accidental mutation of DEFAULT_INPUTS.
        st.session_state["inputs"] = json.loads(json.dumps(DEFAULT_INPUTS))

    inputs = st.session_state["inputs"]

    st.markdown(
        """
<style>
  .arch-card {
    border-radius: 12px;
    padding: 14px 14px 10px 14px;
    margin: 6px 0 14px 0;
    border: 1px solid rgba(0,0,0,0.08);
    box-shadow: 0 1px 6px rgba(0,0,0,0.05);
  }
  .input-card { background: #ffffff; border-top: 6px solid #ff7a00; }
  .agent-card { background: #eaf3ff; border-top: 6px solid #1f77ff; }
  .script-card { background: #eaffef; border-top: 6px solid #16a34a; }
  .orchestrator-card {
    background: #ffffff;
    border: 3px double #0b2a6f;
  }
  .card-title {
    font-weight: 800;
    font-size: 1.05rem;
    margin-bottom: 10px;
    color: #0b1220;
  }
  .big-arrow {
    text-align: center;
    font-size: 52px;
    line-height: 52px;
    margin: 6px 0 14px 0;
  }
</style>
""",
        unsafe_allow_html=True,
    )

    st.title("Social-First Demand Sensing")
    st.caption("Neuro-Symbolic Architecture: Agents (Context) + Scripts (Math)")

    st.divider()

    # -------------------------
    # Section 1: Input Layer
    # -------------------------
    st.subheader("Section 1: The Input Layer (Data Sources)")

    cols = st.columns(5)
    input_cards = [
        ("Social Signals", "social_signals"),
        ("Media Spend", "media_spend"),
        ("Trade Spend", "trade_spend"),
        ("Digital Shelf", "digital_shelf"),
        ("Hard Signals", "hard_signals"),
    ]

    for col, (label, keyname) in zip(cols, input_cards):
        with col:
            st.markdown(
                '<div class="arch-card input-card">',
                unsafe_allow_html=True,
            )
            img_path = _resolve_asset_image(keyname)
            if img_path is not None:
                st.image(str(img_path), use_container_width=True)
            with st.expander("View/Edit JSON", expanded=False):
                st.json(inputs.get(keyname, {}))
                st.caption("Edit the structure below (nested dict/list values can be pasted as JSON strings).")
                inputs[keyname] = render_json_editor(inputs.get(keyname, {}), editor_key=f"editor_{keyname}")
            st.markdown("</div>", unsafe_allow_html=True)

    st.divider()

    # -------------------------
    # Section 2: Processing Layer
    # -------------------------
    st.subheader("Section 2: The Processing Layer")

    col_left, col_right = st.columns([2, 3], gap="large")  # ~40/60 split

    with col_left:
        st.markdown('<div class="big-arrow">⬇️</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="arch-card agent-card"><div class="card-title">Agent 1: Social & Semantic Analyst</div>',
            unsafe_allow_html=True,
        )

        key_detected = bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"))
        if key_detected:
            st.caption("Gemini API Key detected: ✅")
        else:
            st.warning(
                "Gemini API Key detected: ❌ (this is why Gemini mapping fails). "
                "If `.env` is protected by globalignore, set the key as an environment variable "
                "in the terminal that runs Streamlit, then restart Streamlit."
            )

        if st.button("Test Gemini Connection", use_container_width=True, key="btn_test_gemini"):
            try:
                llm = get_llm()
                resp = llm.invoke(_sanitize_for_llm("Reply with exactly: OK"))
                st.success(f"Gemini response: {getattr(resp, 'content', str(resp))}")
            except Exception as e:
                st.error("Gemini connection test failed (full error below):")
                st.exception(e)

        # --- Alert Selector (lets you simulate different scenarios) ---
        social_alerts_all = (inputs.get("social_signals", {}) or {}).get("social_alerts", []) or []
        if not isinstance(social_alerts_all, list):
            social_alerts_all = []

        default_alert, default_reason = pick_current_alert_for_sku(inputs)
        default_id = (default_alert or {}).get("alert_id")

        alert_by_id = {}
        alert_ids = []
        for a in social_alerts_all:
            if not isinstance(a, dict):
                continue
            aid = str(a.get("alert_id") or "").strip()
            if not aid:
                continue
            alert_by_id[aid] = a
            alert_ids.append(aid)

        def _alert_label(aid: str) -> str:
            a = alert_by_id.get(aid, {}) or {}
            topic = str(a.get("trigger_topic") or "N/A")
            cat = str(a.get("mapped_category") or "UNKNOWN")
            try:
                v = float(a.get("velocity_multiplier") or 0)
            except Exception:
                v = 0.0
            return f"{aid} | {topic} | {cat} | v={v:g}x"

        if alert_ids:
            if "agent1_selected_alert_id" not in st.session_state:
                st.session_state["agent1_selected_alert_id"] = default_id if default_id in alert_by_id else alert_ids[0]

            selected_alert_id = st.selectbox(
                "Select alert to simulate",
                options=alert_ids,
                index=alert_ids.index(st.session_state["agent1_selected_alert_id"])
                if st.session_state["agent1_selected_alert_id"] in alert_ids
                else 0,
                format_func=_alert_label,
                key="agent1_selected_alert_id",
            )

            # If user changes the selected alert, reset downstream steps.
            prev_id = st.session_state.get("agent1_selected_alert_id_prev")
            if prev_id != selected_alert_id:
                st.session_state["agent1_selected_alert_id_prev"] = selected_alert_id
                st.session_state["agent1_step1_done"] = False
                st.session_state["agent1_step2_done"] = False
                st.session_state["agent1_step3_done"] = False
                st.session_state.pop("agent1_mapped", None)
                st.session_state.pop("agent1_historical", None)
                st.session_state.pop("agent1_projection", None)

            current_alert = alert_by_id.get(selected_alert_id)
            alert_pick_reason = "Manual selection (you can switch alerts above)"
            if default_id and selected_alert_id == default_id:
                alert_pick_reason = f"Default selection: {default_reason}"
        else:
            current_alert = default_alert
            alert_pick_reason = default_reason

        # --- 1) Display the current alert ---

        trigger_topic = str((current_alert or {}).get("trigger_topic") or "N/A")
        try:
            velocity_multiplier = float((current_alert or {}).get("velocity_multiplier") or 0)
        except Exception:
            velocity_multiplier = 0.0

        st.info(f"🚨 **Current Alert:** {trigger_topic} (Velocity: {velocity_multiplier}x)")
        st.caption(alert_pick_reason)

        # --- 2) Step 1: Analyze & Map ---
        if st.button("Step 1: Analyze Context & Map Products", use_container_width=True, key="btn_agent1_step1"):
            st.session_state["agent1_step1_done"] = True

            # Gemini-only: analyze + map. If key missing, show error (no heuristic fallback).
            try:
                gem_out = gemini_social_map(
                    current_alert or {},
                    sku=inputs.get("sku", {}) or {},
                    geo=inputs.get("geo", {}) or {},
                )
                mapped_category = str(
                    gem_out.get("mapped_category") or (current_alert or {}).get("mapped_category") or "UNKNOWN"
                ).strip()
                relevant_brands = gem_out.get("relevant_brands") or []
                archetype = str(gem_out.get("archetype") or "UNKNOWN")
                st.session_state["agent1_mapped"] = {
                    "archetype": archetype,
                    "mapped_category": mapped_category,
                    "relevant_brands": relevant_brands,
                    "source": "gemini",
                }
            except Exception as e:
                st.session_state["agent1_mapped"] = {"error": str(e), "source": "gemini"}
                st.error("Gemini mapping failed. Full error below (this is the actual reason):")
                st.exception(e)
                st.stop()

            # Reset downstream steps when mapping changes
            st.session_state["agent1_step2_done"] = False
            st.session_state["agent1_step3_done"] = False
            st.session_state.pop("agent1_historical", None)
            st.session_state.pop("agent1_projection", None)

        if st.session_state.get("agent1_step1_done"):
            mapped = st.session_state.get("agent1_mapped", {}) or {}
            st.success(f"Mapped to Category: {mapped.get('mapped_category', 'UNKNOWN')}")
            st.success(f"Relevant Brands: {mapped.get('relevant_brands', [])}")

        # --- 3) Step 2: Historical Lookup ---
        if st.button("Step 2: Search Historical Database", use_container_width=True, key="btn_agent1_step2"):
            st.session_state["agent1_step2_done"] = True
            mapped = st.session_state.get("agent1_mapped", {}) or {}
            mapped_category = str(mapped.get("mapped_category") or (current_alert or {}).get("mapped_category") or "UNKNOWN")

            # Gemini-only: scan full list in-prompt (no RAG). If key missing, show error.
            try:
                st.session_state["agent1_historical"] = gemini_historical_lookup(current_alert or {}, mapped_category=mapped_category)
            except Exception as e:
                st.session_state["agent1_historical"] = {"error": str(e)}
                st.error("Gemini historical lookup failed. Please ensure `.env` is saved and contains GOOGLE_API_KEY, then restart Streamlit.")
                st.stop()

            # If history changes, clear previous projection so the UI doesn't show stale Step 3 values.
            st.session_state["agent1_step3_done"] = False
            st.session_state.pop("agent1_projection", None)

        if st.session_state.get("agent1_step2_done"):
            hist = st.session_state.get("agent1_historical", {}) or {}
            st.json(
                {
                    "Found Analogy": hist.get("event_name"),
                    "Historical Uplift": hist.get("uplift_pct"),
                    "Lag Time (Hours)": hist.get("lag_hours"),
                    "Affected HUL Brands": hist.get("affected_hul_brands", []),
                }
            )

        # --- 4) Step 3: Demand Projection ---
        if st.button("Step 3: Generate Demand Projection", use_container_width=True, key="btn_agent1_step3"):
            st.session_state["agent1_step3_done"] = True

            hist = st.session_state.get("agent1_historical", {}) or {}
            mapped = st.session_state.get("agent1_mapped", {}) or {}
            mapped_category = str(mapped.get("mapped_category") or (current_alert or {}).get("mapped_category") or "UNKNOWN")

            # Require Step 2 (historical lookup) before projection to keep reasoning consistent.
            if not hist or hist.get("event_name") is None:
                st.warning("Run Step 2 first to fetch the best historical analogy, then generate projection.")
                st.stop()

            uplift_pct = hist.get("uplift_pct")
            has_hist = bool(hist.get("event_name"))

            try:
                uplift_pct = float(uplift_pct) if uplift_pct is not None else 0.0
            except Exception:
                uplift_pct = 0.0

            # Simple projection: scale historical uplift by current velocity (normalized around 10x)
            projection = uplift_pct * (max(0.5, min(2.0, velocity_multiplier / 10.0)))
            projection = max(-100.0, min(300.0, projection))

            confidence = "High (Historical Match)" if has_hist else "Low (No Match)"

            # Preferred output: Brand → predicted uplift → reasoning
            brands = hist.get("affected_hul_brands") or mapped.get("relevant_brands") or []
            reasoning = (
                f"Matched '{hist.get('event_name')}' (historical uplift {hist.get('uplift_pct')}%, lag {hist.get('lag_hours')}h). "
                f"Scaled by current velocity {velocity_multiplier}x for SKU '{(inputs.get('sku', {}) or {}).get('product_name')}'."
            )
            per_brand = [
                {"brand": b, "predicted_uplift_pct": round(projection, 1), "historical_reasoning": reasoning}
                for b in brands
            ]

            st.session_state["agent1_projection"] = {
                "projected_demand_uplift_pct": projection,
                "confidence": confidence,
                "per_brand_projection": per_brand,
            }

        if st.session_state.get("agent1_step3_done"):
            proj = st.session_state.get("agent1_projection", {}) or {}
            c1, c2 = st.columns(2)
            with c1:
                st.metric("Projected Demand Uplift", f"{proj.get('projected_demand_uplift_pct', 0):+.1f}%")
            with c2:
                st.metric("Confidence Score", str(proj.get("confidence", "Low")))

            if proj.get("per_brand_projection"):
                st.subheader("Brand-level Projection")
                st.dataframe(pd.DataFrame(proj["per_brand_projection"]), use_container_width=True)

        # Keep a consistent feature object for downstream sections
        social_feats = compute_social_features(inputs)

        st.markdown("</div>", unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="big-arrow">⬇️</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="arch-card script-card"><div class="card-title">Python Script for Feature Extraction</div>',
            unsafe_allow_html=True,
        )

        if st.button("▶️ Run Deterministic Calculations", use_container_width=True, key="btn_det_calc"):
            st.session_state["show_det_feats"] = True

        det_feats = compute_deterministic_features(inputs)
        if st.session_state.get("show_det_feats"):
            df = pd.DataFrame([det_feats])
            st.dataframe(df, use_container_width=True)
            st.caption("Derived from `trade_spend`, `media_spend`, `digital_shelf`, and `hard_signals`.")

        st.markdown("</div>", unsafe_allow_html=True)

    st.divider()

    # -------------------------
    # Section 3: Orchestrator Layer
    # -------------------------
    st.subheader("Section 3: The Orchestrator Layer")

    st.markdown(
        '<div class="arch-card orchestrator-card"><div class="card-title">Agent 2: Supply Orchestrator</div>',
        unsafe_allow_html=True,
    )

    if st.button("View Aggregated Feature Vector", use_container_width=True, key="btn_feature_vector"):
        st.session_state["show_feature_vector"] = True

    if st.session_state.get("show_feature_vector"):
        combined = {"social_features": social_feats, "commercial_features": det_feats}
        st.json(combined)

    if st.button("Generate Supply Policy", use_container_width=True, key="btn_supply_policy"):
        st.session_state["show_supply_policy"] = True

    if st.session_state.get("show_supply_policy"):
        policy = compute_supply_policy(inputs, social_feats=social_feats, det_feats=det_feats)
        st.markdown(
            f"""
<div style="border-radius: 12px; padding: 14px; border: 1px solid rgba(0,0,0,0.10); background: #ffffff;">
  <div style="font-weight: 900; font-size: 1.05rem; margin-bottom: 6px;">Recommendation</div>
  <div><b>Projected Demand:</b> {policy["projected_demand_units"]} units</div>
  <div><b>Effective Supply (On-hand - Safety Stock):</b> {policy["effective_supply_units"]} units</div>
  <div><b>Projected Fill Rate (Day N+1):</b> {policy["projected_fill_rate_day_n_plus_1"]}%</div>
  <div><b>Action:</b> {policy["action"]}</div>
  <hr style="margin:10px 0; border:none; border-top:1px solid rgba(0,0,0,0.08);" />
  <div style="color: rgba(0,0,0,0.65); font-size: 0.9rem;"><b>Rationale</b>: {json.dumps(policy["rationale"], ensure_ascii=False)}</div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()


