"""
historical_data.py

This file acts as a Mock Vector Database / Feature Store.
It contains historical case studies of Social Signals -> Demand Impact.
MAPPED TO: Unilever B&W and Personal Care Portfolio.
"""

HISTORICAL_EVENTS = [
    # --- CATEGORY: VIRAL INGREDIENTS & ROUTINES ---
    {
        "id": "EVT_001",
        "event_name": "Rosemary Oil Boom 2023",
        "archetype": "INGREDIENT_TREND",
        "description": "Viral TikTok trend claiming Rosemary Oil regrows hair better than Minoxidil.",
        "location": "Global",
        "keywords": ["rosemary", "hair growth", "natural", "diy"],
        "signal_metrics": {"velocity": 12.5, "sentiment": 0.9, "platform": "TikTok"},
        "sc_impact": {"category": "Hair Oil", "uplift_pct": 45, "lag_hours": 72, "duration_days": 21},
        "affected_hul_brands": ["Indulekha", "Love Beauty & Planet", "Clinic Plus"],
    },
    {
        "id": "EVT_002",
        "event_name": "Rice Water Fermentation",
        "archetype": "INGREDIENT_TREND",
        "description": "Traditional Asian hair hack goes viral. Users looking for fermented rice water products.",
        "location": "India_South",
        "keywords": ["rice water", "fermented", "shiny hair", "k-beauty"],
        "signal_metrics": {"velocity": 8.0, "sentiment": 0.85, "platform": "Instagram"},
        "sc_impact": {"category": "Shampoo", "uplift_pct": 30, "lag_hours": 48, "duration_days": 14},
        "affected_hul_brands": ["Dove", "Sunsilk", "TRESemmé"],
    },
    {
        "id": "EVT_003",
        "event_name": "Slugging Skincare",
        "archetype": "VIRAL_ROUTINE",
        "description": "Trend of covering face in Petroleum Jelly overnight for moisture.",
        "location": "Global",
        "keywords": ["slugging", "vaseline", "petroleum jelly", "dry skin"],
        "signal_metrics": {"velocity": 15.0, "sentiment": 0.8, "platform": "TikTok"},
        "sc_impact": {"category": "Skin Jelly", "uplift_pct": 200, "lag_hours": 24, "duration_days": 10},
        "affected_hul_brands": ["Vaseline"],
    },
    {
        "id": "EVT_004",
        "event_name": "Glycolic Acid Deodorant Hack",
        "archetype": "OFF_LABEL_USE",
        "description": "Influencers using Glycolic Acid toner as deodorant for whitening/odor.",
        "location": "USA/India",
        "keywords": ["glycolic", "underarms", "odor", "hack"],
        "signal_metrics": {"velocity": 9.5, "sentiment": 0.7, "platform": "TikTok"},
        "sc_impact": {"category": "Face Toner", "uplift_pct": 80, "lag_hours": 48, "duration_days": 30},
        "affected_hul_brands": ["Minimalist", "POND'S", "Dermalogica"],
    },
    {
        "id": "EVT_005",
        "event_name": "Double Cleansing Wave",
        "archetype": "VIRAL_ROUTINE",
        "description": "Shift towards using Oil Cleanser followed by Water Cleanser.",
        "location": "Metro_India",
        "keywords": ["double cleanse", "oil cleanser", "makeup removal", "acne"],
        "signal_metrics": {"velocity": 5.0, "sentiment": 0.9, "platform": "Instagram"},
        "sc_impact": {"category": "Face Wash", "uplift_pct": 25, "lag_hours": 96, "duration_days": 60},
        "affected_hul_brands": ["Simple", "POND'S", "Lakmé"],
    },
    {
        "id": "EVT_006",
        "event_name": "Niacinamide 10% Hype",
        "archetype": "INGREDIENT_TREND",
        "description": "The 'Holy Grail' for pores. Massive educational content push.",
        "location": "India_National",
        "keywords": ["niacinamide", "pores", "texture", "serum"],
        "signal_metrics": {"velocity": 6.5, "sentiment": 0.95, "platform": "YouTube"},
        "sc_impact": {"category": "Face Serum", "uplift_pct": 40, "lag_hours": 120, "duration_days": 90},
        "affected_hul_brands": ["Minimalist", "POND'S", "Simple", "OLLY"],
    },
    {
        "id": "EVT_007",
        "event_name": "Salicylic Body Wash for Backne",
        "archetype": "PROBLEM_SOLUTION",
        "description": "Summer trend addressing back acne using face ingredients on body.",
        "location": "India_North",
        "keywords": ["backne", "body acne", "salicylic", "sweat"],
        "signal_metrics": {"velocity": 7.0, "sentiment": 0.8, "platform": "Instagram"},
        "sc_impact": {"category": "Body Wash", "uplift_pct": 55, "lag_hours": 36, "duration_days": 45},
        "affected_hul_brands": ["Dove", "Lux", "Minimalist", "Rexona"],
    },
    {
        "id": "EVT_008",
        "event_name": "Retinol Sandwich Method",
        "archetype": "VIRAL_ROUTINE",
        "description": "Technique to reduce irritation by layering moisturizer under retinol.",
        "location": "Global",
        "keywords": ["retinol", "sandwich", "peeling", "sensitive"],
        "signal_metrics": {"velocity": 4.0, "sentiment": 0.85, "platform": "TikTok"},
        "sc_impact": {"category": "Moisturizer", "uplift_pct": 15, "lag_hours": 72, "duration_days": 30},
        "affected_hul_brands": ["POND'S", "Minimalist", "Dermalogica", "Olay"],
    },
    {
        "id": "EVT_009",
        "event_name": "Hyaluronic Acid on Damp Skin",
        "archetype": "EDUCATIONAL_VIRAL",
        "description": "Dermatologists correcting how people use HA serums.",
        "location": "India_National",
        "keywords": ["damp skin", "dry out", "ha serum", "hydration"],
        "signal_metrics": {"velocity": 5.5, "sentiment": 0.75, "platform": "Instagram"},
        "sc_impact": {"category": "Face Serum", "uplift_pct": 20, "lag_hours": 48, "duration_days": 14},
        "affected_hul_brands": ["POND'S", "Simple", "Lakmé", "Minimalist"],
    },
    {
        "id": "EVT_010",
        "event_name": "Glazed Donut Skin",
        "archetype": "AESTHETIC_TREND",
        "description": "Hailey Bieber inspired trend for ultra-shiny, dewy skin.",
        "location": "Global",
        "keywords": ["glazed", "donut", "hailey", "dewy"],
        "signal_metrics": {"velocity": 18.0, "sentiment": 0.95, "platform": "TikTok"},
        "sc_impact": {"category": "Face Oil/Gel", "uplift_pct": 120, "lag_hours": 12, "duration_days": 20},
        "affected_hul_brands": ["POND'S", "Lakmé", "Vaseline"],
    },
    # --- CATEGORY: ENVIRONMENTAL TRIGGERS ---
    {
        "id": "EVT_011",
        "event_name": "Delhi Smog Crisis Nov 2023",
        "archetype": "ENV_CRISIS",
        "description": "AQI crossed 500. Panic buying of anti-pollution products.",
        "location": "Delhi_NCR",
        "keywords": ["smog", "pollution", "aqi", "charcoal"],
        "signal_metrics": {"velocity": 20.0, "sentiment": -0.6, "platform": "Twitter"},
        "sc_impact": {"category": "Face Wash", "uplift_pct": 80, "lag_hours": 4, "duration_days": 10},
        "affected_hul_brands": ["POND'S", "Lakmé", "Simple", "Lifebuoy"],
    },
    {
        "id": "EVT_012",
        "event_name": "Bangalore Water Crisis 2024",
        "archetype": "ENV_CRISIS",
        "description": "Severe water shortage. Shift to waterless products.",
        "location": "Bangalore",
        "keywords": ["no water", "tanker", "dry shampoo", "sanitizer"],
        "signal_metrics": {"velocity": 15.0, "sentiment": -0.8, "platform": "Twitter/News"},
        "sc_impact": {"category": "Dry Shampoo", "uplift_pct": 300, "lag_hours": 24, "duration_days": 60},
        "affected_hul_brands": ["Dove", "TRESemmé", "Lifebuoy", "Love Beauty & Planet"],
    },
    {
        "id": "EVT_013",
        "event_name": "Mumbai Monsoon Humidity",
        "archetype": "SEASONAL_SPIKE",
        "description": "90% Humidity triggering massive frizz complaints.",
        "location": "Mumbai",
        "keywords": ["frizz", "humidity", "monsoon", "poofy hair"],
        "signal_metrics": {"velocity": 6.0, "sentiment": -0.4, "platform": "Instagram"},
        "sc_impact": {"category": "Hair Serum", "uplift_pct": 40, "lag_hours": 12, "duration_days": 90},
        "affected_hul_brands": ["TRESemmé", "Dove", "Sunsilk", "Livon"],
    },
    {
        "id": "EVT_014",
        "event_name": "Heatwave May 2024",
        "archetype": "ENV_CRISIS",
        "description": "Temps hit 45C across North India. Sunburn alerts.",
        "location": "North_India",
        "keywords": ["heatwave", "sunburn", "spf 50", "cooling"],
        "signal_metrics": {"velocity": 12.0, "sentiment": -0.5, "platform": "News/Twitter"},
        "sc_impact": {"category": "Sunscreen", "uplift_pct": 150, "lag_hours": 6, "duration_days": 30},
        "affected_hul_brands": ["Lakmé", "POND'S", "Vaseline", "Minimalist"],
    },
    {
        "id": "EVT_015",
        "event_name": "Winter Dry Spell Jan",
        "archetype": "SEASONAL_SPIKE",
        "description": "Sudden drop in temp causing cracked heels/skin.",
        "location": "North_India",
        "keywords": ["cracked heels", "dry skin", "body butter", "winter"],
        "signal_metrics": {"velocity": 5.0, "sentiment": 0.5, "platform": "Search"},
        "sc_impact": {"category": "Body Lotion", "uplift_pct": 60, "lag_hours": 24, "duration_days": 45},
        "affected_hul_brands": ["Vaseline", "Dove", "POND'S", "Nivea"],
    },
    # --- CATEGORY: BRAND & CELEBRITY MOMENTS ---
    {
        "id": "EVT_020",
        "event_name": "Alia Bhatt Lipstick Hack",
        "archetype": "CELEBRITY_MOMENT",
        "description": "Alia Bhatt reveals her lipstick application technique.",
        "location": "India_National",
        "keywords": ["alia bhatt", "lipstick", "nude shade", "hack"],
        "signal_metrics": {"velocity": 25.0, "sentiment": 0.95, "platform": "Instagram"},
        "sc_impact": {"category": "Lipstick", "uplift_pct": 400, "lag_hours": 2, "duration_days": 5},
        "affected_hul_brands": ["Lakmé", "ELLE 18"],
    },
    {
        "id": "EVT_021",
        "event_name": "Deepika Padukone Brand Launch",
        "archetype": "COMPETITOR_ENTRY",
        "description": "Launch of 82E. Surge in interest for Ashwagandha.",
        "location": "India_National",
        "keywords": ["deepika", "82e", "ashwagandha", "expensive"],
        "signal_metrics": {"velocity": 18.0, "sentiment": 0.6, "platform": "Instagram"},
        "sc_impact": {"category": "Premium Serum", "uplift_pct": 15, "lag_hours": 24, "duration_days": 14},
        "affected_hul_brands": ["Lakmé", "POND'S", "Simple"],
    },
    {
        "id": "EVT_022",
        "event_name": "Shark Tank India Viral Pitch",
        "archetype": "VIRAL_SHOW",
        "description": "A specific curly hair brand appeared on Shark Tank.",
        "location": "India_National",
        "keywords": ["shark tank", "curly hair", "cgm", "fix my curls"],
        "signal_metrics": {"velocity": 30.0, "sentiment": 0.9, "platform": "Twitter/TV"},
        "sc_impact": {"category": "Curly Hair Cream", "uplift_pct": 500, "lag_hours": 1, "duration_days": 7},
        "affected_hul_brands": ["Dove", "TRESemmé", "Sunsilk"],
    },
    # --- CATEGORY: CRISIS & NEGATIVE ---
    {
        "id": "EVT_030",
        "event_name": "Benzene in Dry Shampoo Scare",
        "archetype": "PRODUCT_SAFETY_SCARE",
        "description": "US Report links benzene to aerosol dry shampoos.",
        "location": "Global",
        "keywords": ["cancer", "benzene", "recall", "dry shampoo"],
        "signal_metrics": {"velocity": 22.0, "sentiment": -0.95, "platform": "News/TikTok"},
        "sc_impact": {"category": "Dry Shampoo", "uplift_pct": -90, "lag_hours": 1, "duration_days": 180},
        "affected_hul_brands": ["Dove", "TRESemmé", "Suave"],
    },
    {
        "id": "EVT_031",
        "event_name": "Fairness Cream Backlash",
        "archetype": "BRAND_CRISIS",
        "description": "Social movement against colorism targeting whitening creams.",
        "location": "India_National",
        "keywords": ["colorism", "ban", "shame", "whitening"],
        "signal_metrics": {"velocity": 12.0, "sentiment": -0.8, "platform": "Twitter"},
        "sc_impact": {"category": "Fairness Cream", "uplift_pct": -25, "lag_hours": 24, "duration_days": 365},
        "affected_hul_brands": ["Glow & Lovely", "Glow & Handsome", "POND'S"],
    },
    # --- CATEGORY: COMPETITOR MOVES ---
    {
        "id": "EVT_040",
        "event_name": "The Ordinary India Launch",
        "archetype": "COMPETITOR_ENTRY",
        "description": "Global giant enters India. Massive interest.",
        "location": "India_National",
        "keywords": ["the ordinary", "nykaa", "launch", "finally"],
        "signal_metrics": {"velocity": 25.0, "sentiment": 0.95, "platform": "Instagram"},
        "sc_impact": {"category": "Minimalist Serum", "uplift_pct": -20, "lag_hours": 24, "duration_days": 30},
        "affected_hul_brands": ["Minimalist", "Simple", "POND'S"],
    },
    {
        "id": "EVT_041",
        "event_name": "Neutrogena OOS Crisis",
        "archetype": "COMPETITOR_FAIL",
        "description": "Neutrogena Sunscreen out of stock nationwide due to supply chain.",
        "location": "India_National",
        "keywords": ["neutrogena", "out of stock", "dupe", "alternative"],
        "signal_metrics": {"velocity": 8.0, "sentiment": -0.2, "platform": "Reddit"},
        "sc_impact": {"category": "Sunscreen", "uplift_pct": 40, "lag_hours": 48, "duration_days": 21},
        "affected_hul_brands": ["Lakmé", "POND'S", "Minimalist"],
    },
    # --- CATEGORY: CULTURAL & LIFESTYLE ---
    {
        "id": "EVT_050",
        "event_name": "Wedding Season Peak",
        "archetype": "CULTURAL_EVENT",
        "description": "November/December heavy wedding dates.",
        "location": "North_India",
        "keywords": ["wedding", "glow", "facial kit", "gold"],
        "signal_metrics": {"velocity": 6.0, "sentiment": 0.9, "platform": "Pinterest/Insta"},
        "sc_impact": {"category": "Facial Kit", "uplift_pct": 50, "lag_hours": 168, "duration_days": 60},
        "affected_hul_brands": ["Lakmé", "POND'S", "Glow & Lovely"],
    },
    # --- CATEGORY: "DUPE" CULTURE ---
    {
        "id": "EVT_060",
        "event_name": "Charlotte Tilbury Dupe Discovery",
        "archetype": "VIRAL_PRODUCT_DISCOVERY",
        "description": "Affordable lipstick identified as exact dupe of luxury brand.",
        "location": "Global",
        "keywords": ["dupe", "save money", "charlotte tilbury", "exact match"],
        "signal_metrics": {"velocity": 14.0, "sentiment": 0.98, "platform": "TikTok"},
        "sc_impact": {"category": "Lipstick", "uplift_pct": 300, "lag_hours": 12, "duration_days": 14},
        "affected_hul_brands": ["Lakmé", "ELLE 18"],
    },
]


def search_similar_events(category, velocity, sentiment, keywords):
    """
    Mock Semantic Search Logic.
    Returns the top matching historical event and its impact.
    """
    matches = []

    # Simple rule-based archetype matching
    current_archetype = "UNKNOWN"
    if velocity > 10 and sentiment > 0.8:
        current_archetype = "VIRAL_ROUTINE"
    elif velocity > 10 and sentiment < -0.5:
        current_archetype = "PRODUCT_SAFETY_SCARE"
    elif "pollution" in keywords or "heat" in keywords or "water" in keywords:
        current_archetype = "ENV_CRISIS"
    elif "dupe" in keywords:
        current_archetype = "VIRAL_PRODUCT_DISCOVERY"

    for event in HISTORICAL_EVENTS:
        score = 0
        # Match Archetype
        if event["archetype"] == current_archetype:
            score += 0.5
        # Match Category
        if event["sc_impact"]["category"] in category or category in event["sc_impact"]["category"]:
            score += 0.3
        # Match Keyword Overlap
        if set(keywords) & set(event["keywords"]):
            score += 0.2

        if score > 0.4:
            matches.append((event, score))

    matches.sort(key=lambda x: x[1], reverse=True)
    return matches[:3]


