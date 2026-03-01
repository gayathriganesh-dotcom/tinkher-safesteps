# app/app.py
import streamlit as st
import pandas as pd
import pickle
import sys
import os

sys.path.append(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from safety_engine import recommend_route
from auth import authenticate, get_emergency_contact, update_emergency_contact
from emergency import send_emergency_alert, check_voice_trigger
from explainability import explain_route

st.set_page_config(page_title="SafeSteps", page_icon="🛡️", layout="wide")

@st.cache_data
def load_data():
    base = os.path.join(os.path.dirname(__file__), '..', 'data')
    return {
        "segments": pd.read_csv(os.path.join(base, "road_segment_safety.csv")),
        "routes":   pd.read_csv(os.path.join(base, "routes.csv")),
    }

@st.cache_resource
def load_model():
    model_path = os.path.join(os.path.dirname(__file__), '..', 'model', 'safety_model.pkl')
    with open(model_path, "rb") as f:
        return pickle.load(f)

# ══════════════════════════════════════════════════════════
# LOGIN PAGE
# ══════════════════════════════════════════════════════════
if "user" not in st.session_state:
    st.markdown("<h1 style='text-align:center; color:#1E88E5;'>🛡️ SafeSteps</h1>", unsafe_allow_html=True)
    st.markdown("<h4 style='text-align:center; color:gray;'>AI-Powered Pedestrian Safety · Bangalore</h4>", unsafe_allow_html=True)
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.subheader("🔐 Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login", type="primary", use_container_width=True):
            user = authenticate(username, password)
            if user:
                st.session_state.user = user
                st.session_state.setup_done = False
                st.rerun()
            else:
                st.error("Invalid credentials")
                st.info("Demo: **test_user** / **Test@1234**")

# ══════════════════════════════════════════════════════════
# EMERGENCY CONTACT SETUP (once after login)
# ══════════════════════════════════════════════════════════
elif not st.session_state.get("setup_done", True):
    user = st.session_state.user
    st.markdown(f"## 👋 Welcome, {user['full_name']}!")
    st.markdown("### 📋 Register Your Emergency Contact")
    st.info("This person will receive an automatic email alert if you travel on an unsafe route.")
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        e_name  = st.text_input("Emergency Contact Name",  value=str(user.get("emergency_name", "")))
        e_email = st.text_input("Emergency Contact Email", value=str(user.get("emergency_email", "")))
        e_phone = st.text_input("Phone (with country code e.g. +91 98450 12345)", value=str(user.get("emergency_phone", "+91")))
    with col2:
        st.markdown("#### 💡 Who should I add?")
        st.markdown("- A parent, spouse, or close friend\n- Someone who can respond quickly\n- Make sure the email is valid — alerts go here")
    st.markdown("---")
    if st.button("✅ Save & Continue to App", type="primary"):
        if e_name and e_email and e_phone:
            update_emergency_contact(user["user_id"], e_name, e_email, e_phone)
            st.session_state.user["emergency_name"]  = e_name
            st.session_state.user["emergency_email"] = e_email
            st.session_state.user["emergency_phone"] = e_phone
            st.session_state.setup_done = True
            st.rerun()
        else:
            st.error("Please fill all fields.")
    if st.button("Skip for now"):
        st.session_state.setup_done = True
        st.rerun()

# ══════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════
else:
    data         = load_data()
    model_bundle = load_model()
    user         = st.session_state.user
    contact      = get_emergency_contact(user["user_id"])

    st.sidebar.markdown(f"### 👤 {user['full_name']}")
    st.sidebar.markdown(f"🆘 **{contact['name']}**")
    st.sidebar.markdown(f"📧 {contact['email']}")
    st.sidebar.markdown("---")
    page = st.sidebar.radio("Navigate", [
        "🗺️ Plan Route", "📊 Safety Dashboard", "🤖 AI Chatbot", "🚨 Emergency", "⚙️ Settings"
    ])
    st.sidebar.markdown("---")
    if st.sidebar.button("Logout"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

    # ── PLAN ROUTE ─────────────────────────────────────────
    if page == "🗺️ Plan Route":
        st.title("🗺️ Route Safety Planner")
        st.markdown("---")
        LOCATIONS = ["MG Road","Koramangala","Indiranagar","Whitefield","Jayanagar",
                     "HSR Layout","Marathahalli","Hebbal","Yeshwanthpur","Electronic City"]
        col1, col2, col3 = st.columns(3)
        with col1: origin      = st.selectbox("📍 Start (Point A)", LOCATIONS)
        with col2: destination = st.selectbox("🏁 Destination (Point B)", [l for l in LOCATIONS if l != origin])
        with col3: time_of_day = st.radio("🕐 Time", ["Day", "Night"])

        if st.button("🔍 Find Safest Route", type="primary"):
            with st.spinner("Analysing routes with AI..."):
                results = recommend_route(data["routes"], data["segments"], origin, destination, time_of_day)

            if not results:
                st.warning(f"No routes found for {origin} → {destination}.")
                st.info("Try: MG Road↔HSR Layout, Koramangala↔Hebbal, Indiranagar↔Electronic City, Whitefield↔Jayanagar, Jayanagar↔Hebbal, MG Road↔Electronic City, Koramangala↔Marathahalli, Indiranagar↔Hebbal, HSR Layout↔Yeshwanthpur")
            else:
                best = results[0]
                st.markdown("---")
                if best["is_safe"]:
                    st.success(f"✅ Recommended: Route {best['route_number']} — Safety: {best['safety_pct']}")
                else:
                    st.error("⚠️ ALL routes on this path are UNSAFE right now!")

                st.subheader(f"📋 Available Routes: {origin} → {destination}")
                for i, r in enumerate(results):
                    badge  = "⭐ BEST" if i == 0 else ""
                    status = "✅ SAFE" if r["is_safe"] else "⚠️ UNSAFE"
                    with st.expander(f"Route {r['route_number']} {badge}  |  {r['safety_pct']}  |  {status}", expanded=(i==0)):
                        stops = r["waypoints"].split(" → ")
                        st.markdown("**🗺️ Stops along this route:**")
                        for j, stop in enumerate(stops):
                            if j == 0:
                                st.markdown(f"🟢 **{stop}** *(Start)*")
                            elif j == len(stops)-1:
                                st.markdown(f"🏁 **{stop}** *(Destination)*")
                            else:
                                st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;↓  📍 {stop}", unsafe_allow_html=True)
                        col_a, col_b, col_c = st.columns(3)
                        col_a.metric("Safety Score", r["safety_pct"])
                        col_b.metric("Total Stops", len(stops))
                        col_c.metric("Segments", r["segment_count"])

                # XAI
                st.markdown("---")
                st.subheader("🧠 Explainable AI — Why this score?")
                summary = explain_route(model_bundle, data["segments"], best["segment_ids"], time_of_day)
                c1,c2,c3,c4,c5 = st.columns(5)
                c1.metric("🔪 Crime",      f"{summary['avg_crime']:.1f}",      delta="High" if summary['avg_crime']>5 else "Low", delta_color="inverse")
                c2.metric("💡 Lights",     f"{summary['avg_lights']:.1f}",     delta="Good" if summary['avg_lights']>10 else "Poor")
                c3.metric("📷 CCTV",       f"{summary['avg_cctv']:.1f}",       delta="Good" if summary['avg_cctv']>4 else "Low")
                c4.metric("🏪 Businesses", f"{summary['avg_businesses']:.1f}", delta="Active" if summary['avg_businesses']>4 else "Few")
                c5.metric("🚌 Transport",  f"{summary['avg_transport']:.0f}m", delta="Near" if summary['avg_transport']<300 else "Far")

                imp_df = pd.DataFrame({
                    "Factor": [f.replace("_"," ").title() for f in model_bundle["features"]],
                    "Importance %": [round(x*100,1) for x in model_bundle["model"].feature_importances_]
                }).sort_values("Importance %", ascending=False)
                st.bar_chart(imp_df.set_index("Factor"))

                # Emergency
                if not best["is_safe"]:
                    st.markdown("---")
                    st.error("🚨 Route is HIGH RISK — emergency alert will be triggered if you proceed")
                    if st.button("🚨 Proceed Anyway — Notify Emergency Contact"):
                        success, msg = send_emergency_alert(
                            user["full_name"], contact["email"], contact["name"],
                            13.00, 77.60, best["waypoints"], origin, destination
                        )
                        if success:
                            st.warning(f"🔔 Alert sent to **{contact['name']}** at **{contact['email']}**")
                        else:
                            st.error(msg)
                            st.info("Fix: Open emergency.py and update SENDER_EMAIL and SENDER_PASSWORD")

    # ── DASHBOARD ──────────────────────────────────────────
    elif page == "📊 Safety Dashboard":
        st.title("📊 Bangalore Safety Dashboard")
        st.markdown("---")
        seg = data["segments"]
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total Segments", len(seg))
        c2.metric("Safe ✅", int(seg["safety_label"].sum()))
        c3.metric("Unsafe ⚠️", int(len(seg)-seg["safety_label"].sum()))
        c4.metric("Safety Rate", f"{seg['safety_label'].mean()*100:.1f}%")
        st.markdown("---")
        c1,c2 = st.columns(2)
        with c1:
            st.subheader("🔪 Crime Distribution"); st.bar_chart(seg["past_crime_count"].value_counts().sort_index())
        with c2:
            st.subheader("💡 Streetlight Distribution"); st.bar_chart(seg["streetlight_count"].value_counts().sort_index())
        c1,c2 = st.columns(2)
        with c1:
            st.subheader("📷 CCTV Distribution"); st.bar_chart(seg["cctv_count"].value_counts().sort_index())
        with c2:
            st.subheader("🏙️ Safety by Area"); st.bar_chart(seg.groupby("area_name")["safety_label"].mean().sort_values(ascending=False))
        st.markdown("---")
        st.subheader("📋 Segment Data"); st.dataframe(seg, use_container_width=True)

    # ── AI CHATBOT ─────────────────────────────────────────
    elif page == "🤖 AI Chatbot":
        st.title("🤖 Infrastructure Simulation")
        st.markdown("Simulate infrastructure improvements and instantly see the updated safety score.")
        st.markdown("---")
        seg = data["segments"]
        c1,c2 = st.columns(2)
        with c1:
            seg_id  = st.number_input("Segment ID", min_value=1, max_value=200, value=10)
            segment = seg[seg["segment_id"]==seg_id].iloc[0]
            st.markdown(f"**Area:** {segment['area_name']}")
            st.dataframe(pd.DataFrame({
                "Factor":  ["Crime","Streetlights","CCTV","Businesses","Transport Dist"],
                "Value":   [segment["past_crime_count"], segment["streetlight_count"],
                            segment["cctv_count"], segment["open_business_count"],
                            f"{segment['distance_to_transport']}m"],
                "Status":  ["⚠️" if segment["past_crime_count"]>5 else "✅",
                            "✅" if segment["streetlight_count"]>10 else "⚠️",
                            "✅" if segment["cctv_count"]>4 else "⚠️",
                            "✅" if segment["open_business_count"]>4 else "⚠️",
                            "✅" if segment["distance_to_transport"]<300 else "⚠️"]
            }), hide_index=True, use_container_width=True)
        with c2:
            col_map = {
                "📷 CCTV Cameras":       "cctv_count",
                "💡 Streetlights":       "streetlight_count",
                "🏪 Open Businesses":    "open_business_count",
                "🔪 Crime Count":        "past_crime_count",
                "🚌 Transport Distance": "distance_to_transport",
            }
            choice     = st.selectbox("What to improve?", list(col_map.keys()))
            change_col = col_map[choice]
            new_val    = st.number_input("New value", min_value=0, max_value=1000, value=int(segment[change_col]))
            sim_time   = st.radio("Time", ["Day","Night"])
            if st.button("🔄 Recalculate", type="primary"):
                from safety_engine import score_segment
                orig = segment.copy(); orig["time_of_day"] = sim_time
                mod  = segment.copy(); mod[change_col] = new_val; mod["time_of_day"] = sim_time
                o_score = score_segment(model_bundle, orig)
                n_score = score_segment(model_bundle, mod)
                diff    = (n_score - o_score)*100
                st.markdown("---")
                ca,cb = st.columns(2)
                ca.metric("Before", f"{o_score*100:.1f}%")
                cb.metric("After",  f"{n_score*100:.1f}%", delta=f"{diff:+.1f}%")
                if n_score>=0.50 and o_score<0.50:
                    st.success("🎉 Segment becomes SAFE with this change!")
                elif n_score<0.50:
                    st.warning("⚠️ Still unsafe — try a higher value.")
                else:
                    st.success("✅ Already safe — improvement confirmed.")

    # ── EMERGENCY ──────────────────────────────────────────
    elif page == "🚨 Emergency":
        st.title("🚨 Emergency Panel")
        st.markdown("---")
        c1,c2 = st.columns(2)
        with c1:
            st.subheader("📋 Emergency Contact")
            st.markdown(f"👤 **{contact['name']}**")
            st.markdown(f"📧 {contact['email']}")
            st.markdown(f"📱 {contact['phone']}")
        with c2:
            st.subheader("🔊 Voice Trigger")
            word = st.text_input("Type trigger word:")
            if word:
                if check_voice_trigger(word):
                    st.error(f"🔴 '{word}' detected — alert will fire!")
                else:
                    st.success("No trigger detected")
            st.caption("Triggers: help, danger, emergency, bachao, police, attack")
        st.markdown("---")
        st.error("🔴 SOS Button — Only use in real emergency!")
        lat = st.number_input("Latitude",  value=12.9716, format="%.4f")
        lng = st.number_input("Longitude", value=77.5946, format="%.4f")
        if st.button("🚨 SEND SOS ALERT", type="primary", use_container_width=True):
            success, msg = send_emergency_alert(
                user["full_name"], contact["email"], contact["name"],
                lat, lng, "Manual SOS", "Current Location", "Safe Location"
            )
            if success:
                st.success(f"✅ SOS sent to {contact['name']} at {contact['email']}!")
                st.balloons()
            else:
                st.error(msg)
                st.warning("Update SENDER_EMAIL and SENDER_PASSWORD in app/emergency.py")

    # ── SETTINGS ───────────────────────────────────────────
    elif page == "⚙️ Settings":
        st.title("⚙️ Update Emergency Contact")
        st.markdown("---")
        c1,c2 = st.columns(2)
        with c1:
            n = st.text_input("Name",  value=contact["name"])
            e = st.text_input("Email", value=contact["email"])
            p = st.text_input("Phone", value=contact["phone"])
            if st.button("💾 Save", type="primary"):
                if n and e and p:
                    update_emergency_contact(user["user_id"], n, e, p)
                    st.session_state.user["emergency_name"]  = n
                    st.session_state.user["emergency_email"] = e
                    st.session_state.user["emergency_phone"] = p
                    st.success("✅ Saved!")
                    st.rerun()
                else:
                    st.error("Fill all fields.")
        with c2:
            st.info("This person gets an email alert whenever you:\n- Travel on an unsafe route and proceed\n- Press the SOS button\n- Use a voice trigger word")