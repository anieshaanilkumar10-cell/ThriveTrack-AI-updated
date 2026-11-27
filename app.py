import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, datetime, timedelta

from database import (
    init_db, save_checkin, get_latest_checkin, get_checkin_history,
    get_tasks, add_task, update_task, delete_task,
    get_habits, save_habits, get_habit_history, get_weekly_summary
)
from recommendations import (
    build_wellness_feedback, build_daily_plan, get_quick_action,
    get_habit_suggestions, get_support_message
)

st.set_page_config(page_title="ThriveTrack AI", page_icon="🌿", layout="wide")
init_db()

# ---------- Visual design ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:linear-gradient(135deg,#f4faf6 0%,#f4f6fc 58%,#faf6ff 100%);}
.block-container {padding-top:1.5rem;max-width:1400px;}
h1,h2,h3 {font-family:'Manrope',sans-serif;color:#19382f;}
.hero {background:linear-gradient(115deg,#173f36,#347966);padding:28px 32px;border-radius:22px;color:white;margin-bottom:18px;}
.hero h1 {color:white;font-size:2.15rem;margin:0;}
.hero p {color:#e0f1e9;margin:.45rem 0 0 0;font-size:1rem;}
.tile {background:white;border:1px solid #e5eee8;border-radius:17px;padding:17px 19px;box-shadow:0 5px 22px rgba(30,70,55,.045);height:100%;}
.tile-label {font-size:.82rem;color:#6c7c74;}
.tile-value {font-family:'Manrope';font-size:1.75rem;color:#245b4a;font-weight:800;}
.soft {background:#f0f7f2;border:1px solid #e1eee5;border-radius:14px;padding:15px 17px;}
div.stButton > button {border-radius:12px;font-weight:600;}
[data-testid="stSidebar"] {background:#edf5ef;}
</style>
""", unsafe_allow_html=True)

def tile(label, value, note=""):
    st.markdown(
        f'<div class="tile"><div class="tile-label">{label}</div>'
        f'<div class="tile-value">{value}</div><div class="tile-label">{note}</div></div>',
        unsafe_allow_html=True
    )

# ---------- Navigation ----------
st.sidebar.markdown("# 🌿 ThriveTrack")
st.sidebar.caption("A practical student wellness companion")
page = st.sidebar.radio(
    "YOUR SPACE",
    ["Home", "Daily Check-in", "Smart Day Planner", "Mind Reset Studio",
     "Healthy Habits", "Thrive AI", "My Reflections & Support"]
)
st.sidebar.divider()
st.sidebar.caption("Small steps count. This app offers general wellbeing support, not diagnosis.")

# ---------- HOME ----------
if page == "Home":
    st.markdown("""
    <div class="hero">
      <h1>Your day, with a little more balance. 🌱</h1>
      <p>Check in with yourself, make a realistic plan and take the next useful step.</p>
    </div>
    """, unsafe_allow_html=True)

    today = date.today().isoformat()
    latest = get_latest_checkin()
    tasks = get_tasks()
    due_today = [t for t in tasks if t["due_date"] == today and not t["done"]]
    habit_log = get_habits(today)
    habit_count = sum(habit_log.values()) if habit_log else 0

    c1, c2, c3 = st.columns(3)
    with c1: tile("Tasks due today", len(due_today), "Open tasks")
    with c2: tile("Habits checked today", f"{habit_count}/4", "Small actions matter")
    with c3: tile("Today's check-in", "Complete" if latest and latest["entry_date"] == today else "Not yet", "A moment for yourself")

    st.markdown("### Your next helpful step")
    if latest and latest["entry_date"] == today:
        tips = build_wellness_feedback(latest)
        st.markdown(f'<div class="soft"><b>{tips[0][0]}</b><br>{tips[0][1]}</div>', unsafe_allow_html=True)
    else:
        st.info("Start with a short daily check-in. ThriveTrack can then suggest a manageable next step.")
    left, right = st.columns(2)
    with left:
        st.markdown("#### 📅 Make today manageable")
        st.write("Add deadlines, sort tasks by priority and create a realistic plan with breaks.")
        if st.button("Open Smart Day Planner", use_container_width=True):
            st.session_state["go_to"] = "Smart Day Planner"
            st.rerun()
    with right:
        st.markdown("#### 🧘 Take a reset")
        st.write("Try a breathing pause, a short focus sprint or a guided reflection prompt.")
        if st.button("Open Mind Reset Studio", use_container_width=True):
            st.session_state["go_to"] = "Mind Reset Studio"
            st.rerun()
    st.markdown("### A gentle reminder")
    st.success("You do not have to complete everything today. Choose one useful next step, then reassess.")

# Allow quick navigation from home buttons
if "go_to" in st.session_state:
    page = st.session_state.pop("go_to")

# ---------- DAILY CHECK-IN ----------
if page == "Daily Check-in":
    st.markdown("## 💚 Daily wellness check-in")
    st.write("Record how today feels. Your answers are used to provide practical suggestions, not a diagnosis.")
    previous = get_latest_checkin()
    with st.form("checkin_form"):
        col1, col2 = st.columns(2)
        with col1:
            mood = st.slider("Mood today (1 = very low, 10 = very good)", 1, 10, 6)
            stress = st.slider("Stress today (1 = low, 10 = very high)", 1, 10, 5)
            sleep = st.slider("Sleep last night (hours)", 0.0, 12.0, 7.0, 0.5)
            energy = st.select_slider("Current energy", options=["Low", "Medium", "High"], value="Medium")
        with col2:
            workload = st.slider("How heavy does today's workload feel?", 1, 10, 5)
            activity = st.slider("Movement / exercise today (minutes)", 0, 180, 20, 5)
            screen = st.slider("Non-study screen time (hours)", 0.0, 12.0, 3.0, 0.5)
            breaks = st.slider("Study breaks taken", 0, 12, 3)
        note = st.text_area("Optional note about your day", placeholder="Exam coming up, slept late, feeling motivated...")
        submitted = st.form_submit_button("Save check-in and get suggestions", type="primary", use_container_width=True)

    if submitted:
        data = {
            "mood": mood, "stress": stress, "sleep": sleep, "energy": energy,
            "workload": workload, "activity": activity, "screen": screen,
            "breaks": breaks, "note": note.strip()
        }
        save_checkin(data)
        st.success("Your check-in has been saved.")
        st.rerun()

    latest = get_latest_checkin()
    if latest and latest["entry_date"] == date.today().isoformat():
        st.markdown("### Suggestions based on today's answers")
        for title, body in build_wellness_feedback(latest):
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(body)
        st.caption("Suggestions are general wellbeing information and are not medical advice.")

# ---------- SMART PLANNER ----------
elif page == "Smart Day Planner":
    st.markdown("## 📅 Smart day planner")
    st.write("Add real tasks and let ThriveTrack help you organize them around your available time and energy.")
    with st.form("task_form", clear_on_submit=True):
        c1, c2 = st.columns([2, 1])
        title = c1.text_input("Task or commitment", placeholder="e.g. Finish DBMS assignment")
        due = c2.date_input("Due date", value=date.today())
        c3, c4, c5 = st.columns(3)
        priority = c3.selectbox("Priority", ["High", "Medium", "Low"])
        category = c4.selectbox("Category", ["Study", "Personal", "Health", "Other"])
        duration = c5.number_input("Estimated minutes", min_value=5, max_value=600, value=45, step=5)
        add = st.form_submit_button("＋ Add task", use_container_width=True)
    if add:
        if title.strip():
            add_task(title.strip(), due.isoformat(), priority, category, int(duration))
            st.success("Task added to your planner.")
            st.rerun()
        else:
            st.warning("Please enter a task name.")

    st.markdown("### Build a realistic plan")
    latest = get_latest_checkin()
    c1, c2 = st.columns(2)
    with c1:
        available = st.selectbox("Time available for focused work", [30, 60, 90, 120, 180, 240], index=2, format_func=lambda x: f"{x} minutes")
    with c2:
        energy = st.selectbox("Your energy right now", ["Low", "Medium", "High"], index=1)
    all_tasks = get_tasks()
    open_tasks = [t for t in all_tasks if not t["done"]]
    if st.button("Create my suggested plan", type="primary"):
        plan = build_daily_plan(open_tasks, available, energy)
        st.session_state["suggested_plan"] = plan
    if "suggested_plan" in st.session_state:
        st.markdown("#### Your suggested focus order")
        for item in st.session_state["suggested_plan"]:
            st.markdown(f"- **{item['title']}** — {item['minutes']} min · {item['reason']}")
        if not st.session_state["suggested_plan"]:
            st.info("No open tasks yet. Add a task above to create a plan.")
        st.caption("This is a suggested order, not a rigid timetable. Adjust it to suit your day.")

    st.markdown("### Your task list")
    if not all_tasks:
        st.info("Your task list is empty. Add your first task above.")
    else:
        for task in all_tasks:
            cols = st.columns([0.12, 2.3, .8, .8, .55])
            changed = cols[0].checkbox("Complete", value=bool(task["done"]), key=f"task_{task['id']}", label_visibility="collapsed")
            cols[1].markdown(f"**{task['title']}**  \n<small>{task['category']} · {task['due_date']} · {task['duration']} min</small>", unsafe_allow_html=True)
            cols[2].write(task["priority"])
            cols[3].write("Done" if changed else "Open")
            if cols[4].button("✕", key=f"delete_{task['id']}"):
                delete_task(task["id"])
                st.rerun()
            if changed != bool(task["done"]):
                update_task(task["id"], done=int(changed))
                st.rerun()

# ---------- MIND RESET ----------
elif page == "Mind Reset Studio":
    st.markdown("## 🧘 Mind Reset Studio")
    st.write("Short, simple activities for moments when you need to pause or refocus.")
    tab1, tab2, tab3 = st.tabs(["Breathing pause", "Focus sprint", "Clear your mind"])
    with tab1:
        st.markdown("### A gentle 4–4–6 breathing pattern")
        st.markdown("""
        <div class="soft" style="text-align:center">
          <div style="font-size:3rem">🌬️</div>
          <h2>Inhale 4 · Hold 4 · Exhale 6</h2>
          <p>Repeat for up to five comfortable rounds. Do not force your breath.</p>
        </div>
        """, unsafe_allow_html=True)
        st.caption("Stop if you feel dizzy or uncomfortable. You can simply breathe normally instead.")
    with tab2:
        st.markdown("### A 20-minute focus sprint")
        focus = st.text_input("What is the one task you want to focus on?", placeholder="Revise one topic...")
        st.info("1. Put away distractions. 2. Work on only this task for 20 minutes. 3. Take a 5-minute break.")
        if st.button("Set my focus intention"):
            if focus.strip():
                st.session_state["focus_task"] = focus.strip()
        if st.session_state.get("focus_task"):
            st.success(f"Your focus intention: {st.session_state['focus_task']}")
            st.caption("Use your device timer for the 20-minute interval.")
    with tab3:
        prompts = [
            "What is one thing I can let go of for today?",
            "What is the smallest useful next step?",
            "What went better than I expected?",
            "What would I say to a friend in my situation?"
        ]
        prompt = st.selectbox("Choose a reflection prompt", prompts)
        reflection = st.text_area("Write privately in this session", placeholder="Take a moment to reflect...")
        st.caption("This reflection is not saved to the database.")

# ---------- HABITS ----------
elif page == "Healthy Habits":
    st.markdown("## 🌱 Healthy habits")
    st.write("Choose small actions that support your day. There is no penalty for missing a day.")
    today = date.today().isoformat()
    current = get_habits(today)
    habit_labels = {
        "water": "💧 I drank water regularly",
        "movement": "🚶 I took a movement or stretch break",
        "screen_break": "👀 I rested my eyes away from a screen",
        "wind_down": "🌙 I made time for a calming wind-down"
    }
    with st.form("habit_form"):
        water = st.slider("Glasses of water (your own target may differ)", 0, 12, int(current.get("water", 0)))
        movement = st.checkbox(habit_labels["movement"], bool(current.get("movement", 0)))
        screen_break = st.checkbox(habit_labels["screen_break"], bool(current.get("screen_break", 0)))
        wind_down = st.checkbox(habit_labels["wind_down"], bool(current.get("wind_down", 0)))
        save = st.form_submit_button("Save today's habits", type="primary", use_container_width=True)
    if save:
        save_habits(today, {"water": water, "movement": movement, "screen_break": screen_break, "wind_down": wind_down})
        st.success("Today's habits have been saved.")
        st.rerun()
    st.markdown("### A small idea to try")
    for idea in get_habit_suggestions(current):
        st.write(f"• {idea}")

# ---------- THRIVE AI ----------
elif page == "Thrive AI":
    st.markdown("## 🤖 Thrive AI — your next-step companion")
    st.write("Describe a challenge and get a practical plan based on your situation. This version uses transparent local recommendation logic; it does not send your text to an external AI service.")
    with st.form("thrive_ai_form"):
        situation = st.text_area("What's happening today?", placeholder="I have an exam tomorrow, two assignments and I feel tired...")
        energy = st.selectbox("Energy level", ["Low", "Medium", "High"])
        time_available = st.selectbox("Time you can use right now", [15, 30, 45, 60, 90], format_func=lambda x: f"{x} minutes")
        ask = st.form_submit_button("Help me choose my next step", type="primary")
    if ask:
        actions = get_quick_action(situation, energy, time_available)
        st.markdown("### Your suggested next steps")
        for i, action in enumerate(actions, 1):
            st.markdown(f"**{i}. {action}**")
        st.caption("Use your judgement and adapt the suggestions. If you feel persistently distressed, reach out to a trusted person or qualified professional.")

# ---------- REFLECTIONS & SUPPORT ----------
elif page == "My Reflections & Support":
    st.markdown("## 💚 My reflections & support")
    st.write("Use your recent entries to notice patterns and decide whether you would benefit from extra support.")
    summary = get_weekly_summary()
    if not summary:
        st.info("Complete a few daily check-ins to see a short reflection here.")
    else:
        a, b, c = st.columns(3)
        with a: tile("Check-ins in last 7 days", summary["count"], "Your recorded entries")
        with b: tile("Average sleep", f'{summary["sleep"]:.1f} hrs', "Across recent entries")
        with c: tile("Average stress", f'{summary["stress"]:.1f}/10', "Across recent entries")
        st.markdown("### Recent patterns")
        if summary["sleep"] < 7:
            st.info("Your recent entries average less than 7 hours of sleep. Consider whether you can protect a more regular rest window.")
        if summary["stress"] >= 7:
            st.info("Your recent stress ratings are high on average. Consider reducing non-essential commitments and talking with someone you trust.")
        if summary["activity"] < 20:
            st.info("Your recent movement average is low. A short, comfortable walk or stretch break may be a manageable starting point.")
        if summary["count"] >= 2:
            hist = get_checkin_history(days=7)
            df = pd.DataFrame(hist)
            df["entry_date"] = pd.to_datetime(df["entry_date"])
            fig = px.line(df, x="entry_date", y=["stress", "sleep", "mood"], markers=True,
                          title="Recent check-in patterns")
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)
    st.markdown("### When to reach out")
    st.write(get_support_message())
    st.warning("ThriveTrack is not a medical or mental-health diagnostic tool. If you are in immediate danger, contact local emergency services or a trusted person who can help now.")

st.divider()
st.caption("ThriveTrack AI · Student wellness and daily-life support prototype · Not a medical device or substitute for professional care.")
