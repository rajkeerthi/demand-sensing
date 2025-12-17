"""
tools.py

Mock ML logic / heuristics used by the prototype.

This includes:
- Social feature extraction from `social_alerts`
- Simple historical analogy lookup against a mock "feature store"
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from historical_data import HISTORICAL_EVENTS


class FeatureEngine:
    @staticmethod
    def _normalize_keywords(keywords: Any) -> List[str]:
        if not keywords:
            return []
        if isinstance(keywords, str):
            return [keywords.strip().lower()] if keywords.strip() else []
        out = []
        for k in keywords:
            ks = str(k).strip().lower()
            if ks:
                out.append(ks)
        return out

    @staticmethod
    def _infer_archetype_from_alert(current_alert: Dict[str, Any]) -> Optional[str]:
        """
        Map `social_alerts[*].alert_type` into the historical archetype namespace.
        This is intentionally lightweight/heuristic for the prototype.
        """
        alert_type = str(current_alert.get("alert_type") or "").strip().upper()
        trigger = str(current_alert.get("trigger_topic") or "").strip().lower()

        if alert_type in {"MACRO_CONTEXT_SPIKE", "ENV_SPIKE"}:
            return "ENV_CRISIS"
        if alert_type in {"BRAND_RISK", "CAMPAIGN_BACKLASH"}:
            return "BRAND_CRISIS"
        if alert_type in {"VIRAL_PRODUCT_DISCOVERY"}:
            return "VIRAL_PRODUCT_DISCOVERY"
        if alert_type in {"VIRAL_ROUTINE"}:
            return "VIRAL_ROUTINE"
        if alert_type in {"MICRO_TREND"}:
            # Often behaves like ingredient / routine trends; we’ll fall back to keyword overlap too.
            return "INGREDIENT_TREND"
        if alert_type in {"CAMPAIGN_RESONANCE"}:
            return "CAMPAIGN_SUCCESS"
        if alert_type in {"MARKET_OPPORTUNITY"}:
            return "COMPETITOR_FAIL"

        # Keyword-derived fallback
        if any(x in trigger for x in ["heat", "smog", "pollution", "water", "aqi", "humidity", "monsoon"]):
            return "ENV_CRISIS"
        if "dupe" in trigger:
            return "VIRAL_PRODUCT_DISCOVERY"
        return None

    @staticmethod
    def find_historical_analogy(current_alert: Dict[str, Any]) -> Dict[str, Any]:
        """
        Find best matching historical event for the current social alert.

        Matching rules (prototype):
        - Prefer archetype match (from alert_type -> archetype mapping)
        - Otherwise allow any keyword overlap

        Returns a dictionary containing:
        - event_name
        - uplift_pct
        - lag_hours
        - affected_hul_brands
        """
        trigger_topic = str(current_alert.get("trigger_topic") or "").strip()
        try:
            velocity_multiplier = float(current_alert.get("velocity_multiplier") or 0)
        except Exception:
            velocity_multiplier = 0.0

        current_keywords = FeatureEngine._normalize_keywords(current_alert.get("top_keywords") or [])
        inferred_archetype = FeatureEngine._infer_archetype_from_alert(current_alert)

        best_event = None
        best_score = 0.0

        for event in HISTORICAL_EVENTS:
            event_archetype = str(event.get("archetype") or "").strip().upper()
            event_keywords = FeatureEngine._normalize_keywords(event.get("keywords") or [])

            overlap = len(set(current_keywords) & set(event_keywords))
            archetype_match = (
                inferred_archetype is not None and event_archetype == str(inferred_archetype).strip().upper()
            )

            # Must satisfy: archetype matches OR keyword overlap > 0
            if (not archetype_match) and overlap <= 0:
                continue

            # Score: archetype match dominates, then keyword overlap, then a mild velocity proximity hint
            score = 0.0
            if archetype_match:
                score += 1.0
            if current_keywords:
                score += overlap / max(len(set(current_keywords)), 1)
            try:
                hist_vel = float((event.get("signal_metrics") or {}).get("velocity") or 0)
                if hist_vel and velocity_multiplier:
                    score += 0.1 * (1.0 - min(1.0, abs(hist_vel - velocity_multiplier) / max(hist_vel, velocity_multiplier)))
            except Exception:
                pass

            if score > best_score:
                best_score = score
                best_event = event

        if not best_event:
            return {
                "message": "No direct historical analogy found",
                "trigger_topic": trigger_topic,
                "event_name": None,
                "uplift_pct": None,
                "lag_hours": None,
                "affected_hul_brands": [],
            }

        sc_impact = best_event.get("sc_impact", {}) or {}
        return {
            "trigger_topic": trigger_topic,
            "event_name": best_event.get("event_name"),
            "uplift_pct": sc_impact.get("uplift_pct"),
            "lag_hours": sc_impact.get("lag_hours"),
            "affected_hul_brands": best_event.get("affected_hul_brands", []) or [],
        }

    @staticmethod
    def calculate_weighted_social_features(
        social_signals: Dict[str, Any],
        *,
        include_historical: bool = True,
    ) -> Dict[str, Any]:
        """
        Convert `social_signals` into a weighted social feature vector.

        Expected current schema:
        social_signals = {"social_alerts": [ ... ]}
        """
        alerts = social_signals.get("social_alerts") or []
        if not isinstance(alerts, list):
            alerts = []

        velocities = []
        sentiments = []
        keyword_counts: Dict[str, int] = {}
        category_counts: Dict[str, int] = {}

        for a in alerts:
            if not isinstance(a, dict):
                continue
            try:
                velocities.append(float(a.get("velocity_multiplier") or 0))
            except Exception:
                pass
            try:
                sentiments.append(float(a.get("sentiment_score") or 0))
            except Exception:
                pass

            for kw in FeatureEngine._normalize_keywords(a.get("top_keywords") or []):
                keyword_counts[kw] = keyword_counts.get(kw, 0) + 1

            cat = str(a.get("mapped_category") or "").strip()
            if cat:
                category_counts[cat] = category_counts.get(cat, 0) + 1

        avg_velocity = (sum(velocities) / len(velocities)) if velocities else 0.0
        max_velocity = max(velocities) if velocities else 0.0
        avg_sentiment = (sum(sentiments) / len(sentiments)) if sentiments else 0.0

        top_keywords = sorted(keyword_counts.items(), key=lambda x: (-x[1], x[0]))[:10]
        top_categories = sorted(category_counts.items(), key=lambda x: (-x[1], x[0]))[:10]

        out: Dict[str, Any] = {
            "alerts_count": int(len(alerts)),
            "velocity_avg": round(avg_velocity, 3),
            "velocity_max": round(max_velocity, 3),
            "net_sentiment_score": round(avg_sentiment, 3),
            "top_keywords": [k for k, _ in top_keywords],
            "top_mapped_categories": [c for c, _ in top_categories],
        }

        if include_historical:
            # Choose the most "important" alert as the one with max velocity_multiplier
            top_alert = None
            top_v = -1.0
            for a in alerts:
                if not isinstance(a, dict):
                    continue
                try:
                    v = float(a.get("velocity_multiplier") or 0)
                except Exception:
                    v = 0.0
                if v > top_v:
                    top_v = v
                    top_alert = a

            out["historical_analogy"] = (
                FeatureEngine.find_historical_analogy(top_alert) if isinstance(top_alert, dict) else
                {"message": "No direct historical analogy found", "event_name": None, "uplift_pct": None, "lag_hours": None, "affected_hul_brands": []}
            )

        return out


