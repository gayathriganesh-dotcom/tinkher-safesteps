# app/chatbot.py
def simulate_infrastructure_change(model_bundle, segment_row, change_type, change_value):
    """
    Simulate adding CCTVs, lights etc. and show updated safety score.
    change_type: 'cctv_count' | 'streetlight_count' | 'past_crime_count'
    """
    from app.safety_engine import score_segment
    
    
    original_score = score_segment(model_bundle, segment_row)
    
    modified_row = segment_row.copy()
    modified_row[change_type] = change_value
    new_score = score_segment(model_bundle, modified_row)
    
    improvement = (new_score - original_score) * 100
    
    return {
        "original_score":  f"{original_score*100:.1f}%",
        "new_score":       f"{new_score*100:.1f}%",
        "improvement":     f"+{improvement:.1f}%" if improvement > 0 else f"{improvement:.1f}%",
        "recommendation": "Segment becomes SAFE ✅" if new_score >= 0.50 and original_score < 0.50 else
                          "Still unsafe, add more infrastructure ⚠️" if new_score < 0.50 else
                          "Already safe ✅"
    }

# Example chatbot queries to handle:
CHATBOT_INTENTS = {
    "add cctv":        ("cctv_count",              "How many cameras to add?"),
    "add lights":      ("streetlight_count",        "How many streetlights to add?"),
    "reduce crime":    ("past_crime_count",         "Set crime count to?"),
    "add business":    ("open_business_count",      "How many businesses?"),
    "improve transport": ("distance_to_transport",  "New distance to transport (metres)?"),
}