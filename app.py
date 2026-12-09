import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "nutrition_tracker.db"

# Approximate nutrition values per standard serving. Values vary by recipe,
# brand, cooking method and portion size; this is an educational demo database.
FOODS = {
    "Idli (2 pieces)": {"serving": "2 pieces", "calories": 130, "protein": 4.0, "carbs": 28.0, "fat": 0.6, "fiber": 1.5},
    "Sambar (1 cup)": {"serving": "1 cup", "calories": 120, "protein": 5.0, "carbs": 18.0, "fat": 3.0, "fiber": 4.0},
    "Plain dosa (1 medium)": {"serving": "1 medium", "calories": 168, "protein": 4.0, "carbs": 28.0, "fat": 4.5, "fiber": 1.5},
    "Masala dosa (1 medium)": {"serving": "1 medium", "calories": 280, "protein": 6.0, "carbs": 42.0, "fat": 9.0, "fiber": 3.0},
    "Cooked rice (1 cup)": {"serving": "1 cup", "calories": 205, "protein": 4.3, "carbs": 45.0, "fat": 0.4, "fiber": 0.6},
    "Chapati (2 medium)": {"serving": "2 pieces", "calories": 220, "protein": 7.0, "carbs": 36.0, "fat": 6.0, "fiber": 6.0},
    "Dal (1 cup)": {"serving": "1 cup", "calories": 190, "protein": 12.0, "carbs": 27.0, "fat": 4.0, "fiber": 8.0},
    "Paneer (100 g)": {"serving": "100 g", "calories": 265, "protein": 18.0, "carbs": 4.0, "fat": 20.0, "fiber": 0.0},
    "Tofu (100 g)": {"serving": "100 g", "calories": 145, "protein": 16.0, "carbs": 3.0, "fat": 9.0, "fiber": 1.0},
    "Curd (1 cup)": {"serving": "1 cup", "calories": 150, "protein": 8.0, "carbs": 11.0, "fat": 8.0, "fiber": 0.0},
    "Milk (1 cup)": {"serving": "1 cup", "calories": 122, "protein": 8.0, "carbs": 12.0, "fat": 5.0, "fiber": 0.0},
    "Boiled egg (1)": {"serving": "1 egg", "calories": 78, "protein": 6.3, "carbs": 0.6, "fat": 5.3, "fiber": 0.0},
    "Apple (1 medium)": {"serving": "1 medium", "calories": 95, "protein": 0.5, "carbs": 25.0, "fat": 0.3, "fiber": 4.4},
    "Banana (1 medium)": {"serving": "1 medium", "calories": 105, "protein": 1.3, "carbs": 27.0, "fat": 0.4, "fiber": 3.1},
    "Almonds (15 g)": {"serving": "15 g", "calories": 87, "protein": 3.2, "carbs": 3.2, "fat": 7.5, "fiber": 1.9},
    "Peanuts (30 g)": {"serving": "30 g", "calories": 170, "protein": 7.0, "carbs": 6.0, "fat": 14.0, "fiber": 2.5},
    "Oats (40 g dry)": {"serving": "40 g", "calories": 152, "protein": 5.3, "carbs": 27.0, "fat": 2.7, "fiber": 4.0},
    "Chickpeas (1 cup cooked)": {"serving": "1 cup", "calories": 269, "protein": 14.5, "carbs": 45.0, "fat": 4.2, "fiber": 12.5},
    "Mixed vegetables (1 cup)": {"serving": "1 cup", "calories": 90, "protein": 3.0, "carbs": 18.0, "fat": 1.0, "fiber": 5.0},
    "Spinach (1 cup cooked)": {"serving": "1 cup", "calories": 41, "protein": 5.3, "carbs": 7.0, "fat": 0.5, "fiber": 4.3},
    "Orange (1 medium)": {"serving": "1 medium", "calories": 62, "protein": 1.2, "carbs": 15.4, "fat": 0.2, "fiber": 3.1},
    "Sprouts (1 cup)": {"serving": "1 cup", "calories": 100, "protein": 7.0, "carbs": 18.0, "fat": 1.0, "fiber": 6.0},
}

# Illustrative demo targets only, not individual medical or dietary prescriptions.
DEFAULT_TARGETS = {"Calories": 2000, "Protein": 60, "Carbs": 250, "Fat": 65, "Fiber": 25}
NUTRIENTS = ["calories", "protein", "carbs", "fat", "fiber"]
LABELS = {"calories": "Calories (kcal)", "protein": "Protein (g)", "carbs": "Carbs (g)", "fat": "Fat (g)", "fiber": "Fiber (g)"}

# Simple transparent recommendation knowledge base.
ALTERNATIVES = {
    "protein": ["Dal (1 cup)", "Tofu (100 g)", "Chickpeas (1 cup cooked)", "Curd (1 cup)", "Sprouts (1 cup)"],
    "fiber": ["Apple (1 medium)", "Oats (40 g dry)", "Chickpeas (1 cup cooked)", "Mixed vegetables (1 cup)", "Spinach (1 cup cooked)"],
    "carbs": ["Oats (40 g dry)", "Cooked rice (1 cup)", "Chapati (2 medium)", "Banana (1 medium)"],
    "fat": ["Almonds (15 g)", "Peanuts (30 g)", "Tofu (100 g)"],
    "calories": ["Banana (1 medium)", "Oats (40 g dry)", "Chickpeas (1 cup cooked)", "Mixed vegetables (1 cup)"],
}

def connect_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS food_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            meal TEXT NOT NULL,
            food TEXT NOT NULL,
            servings REAL NOT NULL,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL,
            fiber REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn

def add_entry(conn, log_date, meal, food, servings, values):
    conn.execute(
        """INSERT INTO food_log
        (log_date, meal, food, servings, calories, protein, carbs, fat, fiber, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (log_date.isoformat(), meal, food, servings,
         values["calories"] * servings, values["protein"] * servings,
         values["carbs"] * servings, values["fat"] * servings,
         values["fiber"] * servings, datetime.now().isoformat(timespec="seconds"))
    )
    conn.commit()

def get_logs(conn, selected_date):
    return pd.read_sql_query(
        "SELECT id, log_date, meal, food, servings, calories, protein, carbs, fat, fiber FROM food_log WHERE log_date = ? ORDER BY id DESC",
        conn, params=(selected_date.isoformat(),)
    )

def delete_entry(conn, entry_id):
    conn.execute("DELETE FROM food_log WHERE id = ?", (int(entry_id),))
    conn.commit()

def totals_for(df):
    if df.empty:
        return {n: 0.0 for n in NUTRIENTS}
    return {n: float(df[n].sum()) for n in NUTRIENTS}

def recommendation_agent(totals, targets, dietary_preference):
    """A small decision-making agent: identifies the largest relative shortfall,
    selects suitable foods from its tool/knowledge list, and explains the next action."""
    gaps = {}
    for n in ["protein", "fiber", "calories"]:
        target = targets[n]
        gaps[n] = max(0.0, (target - totals[n]) / target) if target else 0.0
    priority = max(gaps, key=gaps.get)
    if gaps[priority] <= 0.05:
        return {
            "priority": "No major shortfall detected",
            "foods": ["Mixed vegetables (1 cup)", "Orange (1 medium)", "Curd (1 cup)"],
            "message": "Your tracked intake is close to the example targets for the nutrients checked. Choose varied foods and continue tracking."
        }

    choices = ALTERNATIVES[priority]
    if dietary_preference == "Vegetarian":
        choices = [f for f in choices if f not in ["Boiled egg (1)"]]
    # Avoid recommending a food already logged heavily; prefer variety.
    already = set()
    if priority == "protein" and totals["protein"] > targets["protein"] * 0.8:
        already.update(["Dal (1 cup)"])
    foods = [f for f in choices if f not in already][:3]
    messages = {
        "protein": "Protein is the largest relative gap against your example target. Consider adding one protein-containing option.",
        "fiber": "Fiber is the largest relative gap against your example target. Consider adding fruit, vegetables, oats or legumes.",
        "calories": "Your logged energy is below the example daily target. If you are hungry, consider a balanced snack or meal."
    }
    return {"priority": priority.title(), "foods": foods, "message": messages[priority]}

def ask_gemini_for_tip(totals, targets):
    """Optional AI explanation. The app still works without an API key."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        prompt = (
            "You are a cautious food education assistant. Give a brief, non-medical daily food insight "
            "based only on these approximate logged totals and illustrative targets. Do not diagnose "
            "deficiencies or prescribe diets. Mention that values depend on portion and recipe. "
            f"Totals: {totals}. Example targets: {targets}. Keep it under 80 words."
        )
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return getattr(response, "text", None)
    except Exception as exc:
        return f"AI tip is temporarily unavailable ({type(exc).__name__}). The built-in recommendation agent is still working."

st.set_page_config(page_title="NutriWise | Food Nutrition Analyzer", page_icon="🥗", layout="wide")

st.markdown("""
<style>
    .main {background-color: #fbfcfa;}
    .hero {padding: 1.25rem 1.5rem; border-radius: 18px; background: linear-gradient(120deg,#e8f7ee,#eff6ff); margin-bottom: 1rem;}
    .hero h1 {margin:0; color:#174b35;}
    .hero p {margin:.35rem 0 0 0; color:#426454;}
    div[data-testid="stMetric"] {background:#ffffff; border:1px solid #e6eee8; padding:14px; border-radius:14px;}
    .small-note {font-size: .85rem; color: #68756d;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🥗 NutriWise — AI Food Nutrition Analyzer</h1>
  <p>Track meals, understand approximate nutrition, and get food suggestions based on your daily intake.</p>
</div>
""", unsafe_allow_html=True)

conn = connect_db()

with st.sidebar:
    st.header("⚙️ Your settings")
    selected_date = st.date_input("Tracking date", value=date.today())
    preference = st.selectbox("Food preference", ["Vegetarian", "Includes eggs", "No preference"])
    st.caption("Daily targets below are editable demo values, not medical recommendations.")
    with st.expander("Edit example daily targets"):
        targets = {
            "calories": st.number_input("Calories (kcal)", min_value=500, max_value=5000, value=DEFAULT_TARGETS["Calories"], step=50),
            "protein": st.number_input("Protein (g)", min_value=10, max_value=250, value=DEFAULT_TARGETS["Protein"], step=5),
            "carbs": st.number_input("Carbohydrates (g)", min_value=20, max_value=600, value=DEFAULT_TARGETS["Carbs"], step=10),
            "fat": st.number_input("Fat (g)", min_value=10, max_value=200, value=DEFAULT_TARGETS["Fat"], step=5),
            "fiber": st.number_input("Fiber (g)", min_value=5, max_value=80, value=DEFAULT_TARGETS["Fiber"], step=1),
        }
    if "targets" not in st.session_state:
        st.session_state.targets = targets
    st.session_state.targets = targets
    st.divider()
    st.caption("NutriWise is an educational prototype. It does not provide medical advice.")

targets = st.session_state.targets
tab_add, tab_dash, tab_agent, tab_history = st.tabs(["➕ Log food", "📊 Daily dashboard", "🤖 AI food agent", "🗓️ Tracking history"])

with tab_add:
    st.subheader("Add food to your daily log")
    left, right = st.columns([1.15, 0.85])
    with left:
        food_name = st.selectbox("Choose a food", list(FOODS.keys()))
        meal = st.selectbox("Meal", ["Breakfast", "Lunch", "Dinner", "Snack"])
        servings = st.number_input("Number of servings", min_value=0.25, max_value=10.0, value=1.0, step=0.25)
        nutrition = FOODS[food_name]
        st.info(f"One serving = {nutrition['serving']}")
        preview = pd.DataFrame([
            {"Nutrient": "Calories", "Amount": f"{nutrition['calories'] * servings:.1f} kcal"},
            {"Nutrient": "Protein", "Amount": f"{nutrition['protein'] * servings:.1f} g"},
            {"Nutrient": "Carbohydrates", "Amount": f"{nutrition['carbs'] * servings:.1f} g"},
            {"Nutrient": "Fat", "Amount": f"{nutrition['fat'] * servings:.1f} g"},
            {"Nutrient": "Fiber", "Amount": f"{nutrition['fiber'] * servings:.1f} g"},
        ])
        st.dataframe(preview, hide_index=True, use_container_width=True)
        if st.button("Add food to my day", type="primary", use_container_width=True):
            add_entry(conn, selected_date, meal, food_name, servings, nutrition)
            st.success(f"Added {food_name} to {meal.lower()}!")
            st.rerun()
    with right:
        st.markdown("#### Food database")
        st.write("This starter version includes common foods and Indian meal options.")
        st.write("Select a food to see its approximate nutrition before logging it.")
        st.warning("Values are estimates per serving. Actual nutrition changes with recipe, brand and portion size.")

with tab_dash:
    st.subheader(f"Nutrition dashboard — {selected_date.strftime('%d %b %Y')}")
    day_df = get_logs(conn, selected_date)
    totals = totals_for(day_df)
    metric_cols = st.columns(5)
    metric_info = [
        ("Calories", "calories", "kcal"),
        ("Protein", "protein", "g"),
        ("Carbs", "carbs", "g"),
        ("Fat", "fat", "g"),
        ("Fiber", "fiber", "g"),
    ]
    for col, (label, key, unit) in zip(metric_cols, metric_info):
        col.metric(label, f"{totals[key]:.0f} {unit}", f"{totals[key]/targets[key]*100:.0f}% of target" if targets[key] else None)

    st.markdown("#### Progress toward daily targets")
    progress_rows = []
    for label, key in [("Calories", "calories"), ("Protein", "protein"), ("Carbohydrates", "carbs"), ("Fat", "fat"), ("Fiber", "fiber")]:
        progress_rows.append({"Nutrient": label, "Consumed": totals[key], "Remaining": max(0, targets[key] - totals[key]), "Target": targets[key]})
    progress_df = pd.DataFrame(progress_rows)
    for _, row in progress_df.iterrows():
        pct = min(1.0, row["Consumed"] / row["Target"]) if row["Target"] else 0
        st.write(f"**{row['Nutrient']}** — {row['Consumed']:.1f} / {row['Target']:.1f}")
        st.progress(pct)

    chart_col, log_col = st.columns([1, 1])
    with chart_col:
        st.markdown("#### Intake vs target")
        chart_data = pd.DataFrame({
            "Nutrient": ["Protein", "Carbs", "Fat", "Fiber"],
            "Consumed (g)": [totals["protein"], totals["carbs"], totals["fat"], totals["fiber"]],
            "Target (g)": [targets["protein"], targets["carbs"], targets["fat"], targets["fiber"]]
        }).melt(id_vars="Nutrient", var_name="Type", value_name="Grams")
        fig = px.bar(chart_data, x="Nutrient", y="Grams", color="Type", barmode="group", title="Macronutrients and fiber")
        st.plotly_chart(fig, use_container_width=True)
    with log_col:
        st.markdown("#### Foods logged today")
        if day_df.empty:
            st.info("No foods logged for this date yet. Add a food in the Log food tab.")
        else:
            display_df = day_df[["meal", "food", "servings", "calories", "protein", "carbs", "fat", "fiber"]].copy()
            display_df.columns = ["Meal", "Food", "Servings", "kcal", "Protein (g)", "Carbs (g)", "Fat (g)", "Fiber (g)"]
            st.dataframe(display_df, hide_index=True, use_container_width=True)

with tab_agent:
    st.subheader("Your nutrition decision agent")
    day_df = get_logs(conn, selected_date)
    totals = totals_for(day_df)
    result = recommendation_agent(totals, targets, preference)
    st.markdown("The agent reviews your logged intake, identifies the largest relative gap, and selects food ideas from its recommendation list.")
    st.success(f"Agent's focus: **{result['priority']}**")
    st.write(result["message"])
    st.markdown("#### Food ideas to consider")
    rec_cols = st.columns(3)
    for col, food in zip(rec_cols, result["foods"]):
        info = FOODS[food]
        with col:
            st.markdown(f"**{food}**")
            st.caption(f"{info['calories']} kcal · {info['protein']} g protein · {info['fiber']} g fiber")
            if st.button(f"Add {food}", key=f"rec_{food}_{selected_date}", use_container_width=True):
                add_entry(conn, selected_date, "Snack", food, 1.0, info)
                st.success(f"Added {food} to your log.")
                st.rerun()
    st.divider()
    st.markdown("#### AI-generated daily insight (optional)")
    if st.button("Generate AI insight", use_container_width=False):
        with st.spinner("Preparing your insight..."):
            tip = ask_gemini_for_tip(totals, targets)
        if tip:
            st.info(tip)
        else:
            st.info("Add a GEMINI_API_KEY to your environment to enable Gemini-generated insights. The built-in decision agent works without an API key.")

with tab_history:
    st.subheader("Your nutrition tracking history")
    history = pd.read_sql_query(
        "SELECT log_date, SUM(calories) AS calories, SUM(protein) AS protein, SUM(carbs) AS carbs, SUM(fat) AS fat, SUM(fiber) AS fiber FROM food_log GROUP BY log_date ORDER BY log_date DESC LIMIT 30",
        conn
    )
    if history.empty:
        st.info("Your saved daily history will appear here after you log food.")
    else:
        st.dataframe(history, hide_index=True, use_container_width=True)
        fig = px.line(history.sort_values("log_date"), x="log_date", y=["calories", "protein", "fiber"], markers=True,
                      title="Daily nutrition trend")
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.markdown('<p class="small-note">Nutrition values are approximate and intended for educational demonstration only. Targets are generic examples, not personalised dietary advice. Consult a qualified dietitian for individual nutrition needs.</p>', unsafe_allow_html=True)
