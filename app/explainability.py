# app/explainability.py
import pandas as pd

def explain_segment(model_bundle, segment_row):
    """Returns human-readable explanation for why a segment is safe/unsafe."""
    model = model_bundle["model"]
    features = model_bundle["features"]
    importances = dict(zip(features, model.feature_importances_))
    
    row = segment_row
    reasons_unsafe = []
    reasons_safe   = []
    
    checks = {
        "past_crime_count":      (row["past_crime_count"] < 2,    f"{row['past_crime_count']} crimes reported (low ✅)" if row['past_crime_count']<2 else f"{row['past_crime_count']} crimes reported (HIGH ⚠️)"),
        "streetlight_count":     (row["streetlight_count"] > 14,  f"{row['streetlight_count']} streetlights (well-lit ✅)" if row['streetlight_count']>14 else f"Only {row['streetlight_count']} streetlights (poorly lit ⚠️)"),
        "cctv_count":            (row["cctv_count"] > 4,          f"{row['cctv_count']} CCTV cameras (monitored ✅)" if row['cctv_count']>4 else f"Only {row['cctv_count']} cameras (low surveillance ⚠️)"),
        "open_business_count":   (row["open_business_count"] > 4, f"{row['open_business_count']} 24/7 businesses (active ✅)" if row['open_business_count']>4 else f"Only {row['open_business_count']} open businesses ⚠️"),
        "distance_to_transport": (row["distance_to_transport"] < 300, f"{row['distance_to_transport']}m to transport (accessible ✅)" if row['distance_to_transport']<300 else f"{row['distance_to_transport']}m to nearest stop (far ⚠️)"),
    }
    
    explanation = []
    for feature, (is_good, msg) in checks.items():
        weight = importances.get(feature, 0)
        explanation.append({
            "factor": feature.replace("_", " ").title(),
            "status": "Safe" if is_good else "Risk",
            "detail": msg,
            "importance": f"{weight*100:.1f}%"
        })
    
    explanation.sort(key=lambda x: -float(x["importance"].strip("%")))
    return explanation

def explain_route(model_bundle, segments_df, segment_ids, time_of_day="Night"):
    """Aggregate explanation across all segments in a route."""
    segments = segments_df[segments_df["segment_id"].isin(segment_ids)]
    
    summary = {
        "avg_crime":      segments["past_crime_count"].mean(),
        "avg_lights":     segments["streetlight_count"].mean(),
        "avg_cctv":       segments["cctv_count"].mean(),
        "avg_businesses": segments["open_business_count"].mean(),
        "avg_transport":  segments["distance_to_transport"].mean(),
        "time_of_day":    time_of_day,
        "total_segments": len(segments),
    }
    return summary