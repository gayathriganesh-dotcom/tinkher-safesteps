# dashboard/visualizations.py
import folium
from folium.plugins import HeatMap
import pandas as pd

def create_safety_heatmap(segments_df):
    """Crime heatmap for Bangalore segments."""
    m = folium.Map(location=[12.97, 77.59], zoom_start=12, tiles="CartoDB dark_matter")
    
    # Crime heatmap
    crime_data = segments_df[["start_lat", "start_lng", "past_crime_count"]].values.tolist()
    HeatMap(crime_data, name="Crime Density", radius=15, blur=10,
            gradient={"0.4":"blue","0.65":"lime","1":"red"}).add_to(m)
    
    # Safety markers
    for _, row in segments_df.iterrows():
        color = "green" if row["safety_label"] == 1 else "red"
        folium.CircleMarker(
            location=[row["start_lat"], row["start_lng"]],
            radius=5, color=color, fill=True, fill_opacity=0.7,
            popup=folium.Popup(
                f"<b>Segment {row['segment_id']}</b><br>"
                f"Area: {row['area_name']}<br>"
                f"Safety: {'SAFE ✅' if row['safety_label']==1 else 'UNSAFE ⚠️'}<br>"
                f"Crime: {row['past_crime_count']} | Lights: {row['streetlight_count']}<br>"
                f"CCTV: {row['cctv_count']} | Businesses: {row['open_business_count']}<br>"
                f"Transport: {row['distance_to_transport']}m",
                max_width=200
            )
        ).add_to(m)
    
    folium.LayerControl().add_to(m)
    m.save("dashboard/bangalore_safety_map.html")
    return m

def draw_route_on_map(segments_df, route_segments, safety_score):
    """Draw a specific route with color-coded segments."""
    m = folium.Map(location=[12.97, 77.59], zoom_start=12)
    color = "green" if safety_score >= 0.50 else "red"
    
    for _, row in segments_df[segments_df["segment_id"].isin(route_segments)].iterrows():
        folium.PolyLine(
            locations=[[row["start_lat"], row["start_lng"]], [row["end_lat"], row["end_lng"]]],
            color=color, weight=5, opacity=0.8,
            tooltip=f"Seg {row['segment_id']} | {'SAFE' if row['safety_label']==1 else 'UNSAFE'}"
        ).add_to(m)
    
    return m