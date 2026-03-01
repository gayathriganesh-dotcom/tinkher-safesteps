# app/safety_engine.py
import pandas as pd
import pickle
import ast
import os

def load_model():
    model_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'safety_model.pkl')
    with open(model_path, "rb") as f:
        return pickle.load(f)

def score_segment(model_bundle, segment_row):
    model    = model_bundle["model"]
    features = model_bundle["features"]
    le       = model_bundle["le"]

    row = segment_row.copy()
    row["time_encoded"] = le.transform([row["time_of_day"]])[0]

    X    = [[row[f] for f in features]]
    prob = model.predict_proba(X)[0][1]
    return round(prob, 4)

def score_route(model_bundle, segments_df, segment_id_list, time_of_day="Night"):
    segments = segments_df[segments_df["segment_id"].isin(segment_id_list)].copy()
    if segments.empty:
        return 0.0
    segments["time_of_day"] = time_of_day
    scores = [score_segment(model_bundle, row) for _, row in segments.iterrows()]
    return round(sum(scores) / len(scores), 4)

def recommend_route(routes_df, segments_df, origin, destination, time_of_day="Night"):
    model_bundle = load_model()

    candidates = routes_df[
        (routes_df["origin_name"] == origin) &
        (routes_df["dest_name"]   == destination)
    ]

    if candidates.empty:
        return []

    results = []
    for _, route in candidates.iterrows():
        seg_ids      = ast.literal_eval(route["segment_ids"])
        safety_score = score_route(model_bundle, segments_df, seg_ids, time_of_day)
        waypoints    = route.get("waypoints", f"{origin} → {destination}")

        results.append({
            "route_id":      route["route_id"],
            "route_number":  route["route_number"],
            "waypoints":     waypoints,
            "segment_count": route["segment_count"],
            "safety_score":  safety_score,
            "safety_pct":    f"{safety_score * 100:.1f}%",
            "is_safe":       safety_score >= 0.50,
            "segment_ids":   seg_ids,
        })

    results.sort(key=lambda x: -x["safety_score"])
    return results