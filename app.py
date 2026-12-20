"""My Goal Manager - Streamlit MVP
Features: daily tasks, goals, reminders, progress tracking, time planner, Groq AI coach.
Run: streamlit run app.py
"""
import json
import os
import uuid
from datetime import date, timedelta

import pandas as pd
import streamlit as st

DATA_FILE = "goal_manager_data.json"
# Tried in order. If one is retired by Groq, the next is used automatically.
# Set GROQ_MODEL (env var or Streamlit secret) to force a specific model.
MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3.6-27b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
]
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

st.set_page_config(page_title="My Goal Manager", page_icon="🎯", layout="wide")


# ---------- Storage ----------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"tasks": [], "goals": []}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.data, f, indent=2)


if "data" not in st.session_state:
    st.session_state.data = load_data()
data = st.session_state.data


# ---------- Groq ----------
def get_api_key():
    key = st.session_state.get("groq_key") or os.getenv("GROQ_API_KEY")
    if not key:
        try:
            key = st.secrets["GROQ_API_KEY"]
        except Exception:
            key = None
    return key


def get_models():
    forced = os.getenv("GROQ_MODEL")
    if not forced:
        try:
            forced = st.secrets["GROQ_MODEL"]
        except Exception:
            forced = None
    return [forced] + MODELS if forced else MODELS


def extract_json(text):
    """Return the first JSON object found in text (handles code fences / extra words)."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON found")
    return json.loads(text[start : end + 1])


def ask_groq(prompt, json_mode=False):
    key = get_api_key()
    if not key:
        st.error("Add your Groq API key in the sidebar first.")
        return None
    try:
        from groq import Groq
    except ImportError:
        st.error("The 'groq' package is missing. Check requirements.txt.")
        return None

    client = Groq(api_key=key)
    messages = [
        {
            "role": "system",
            "content": "You are a concise, practical productivity coach for students.",
        },
        {"role": "user", "content": prompt},
    ]
    last_error = None
    for model in get_models():
        # First try with JSON mode (if asked), then without it.
        for use_json in ([True, False] if json_mode else [False]):
            kwargs = {"response_format": {"type": "json_object"}} if use_json else {}
            try:
                resp = client.chat.completions.create(
                    model=model, messages=messages, temperature=0.4, **kwargs
                )
                text = resp.choices[0].message.content
                if text:
                    return text
            except Exception as e:
                last_error = e
                msg = str(e).lower()
                if any(w in msg for w in ("401", "invalid api key", "invalid_api_key")):
                    st.error("Groq rejected your API key. Check it in Secrets or the sidebar.")
                    return None
    st.error(f"Groq error (all models failed): {last_error}")
    return None


# ---------- Helpers ----------
def goal_progress(goal_id):
    linked = [t for t in data["tasks"] if t.get("goal_id") == goal_id]
    if not linked:
        return 0.0, 0, 0
    done = sum(1 for t in linked if t["done"])
    return done / len(linked), done, len(linked)


def goal_name(goal_id):
    for g in data["goals"]:
        if g["id"] == goal_id:
            return g["title"]
    return "-"


def add_task(title, due, priority, minutes, goal_id=None):
    data["tasks"].append(
        {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "due": due.isoformat(),
            "priority": priority,
            "minutes": int(minutes),
            "goal_id": goal_id,
            "done": False,
            "done_on": None,
        }
    )


def goal_options():
    return {"No goal": None, **{g["title"]: g["id"] for g in data["goals"]}}


# ---------- Sidebar ----------
st.sidebar.title("🎯 My Goal Manager")
page = st.sidebar.radio(
    "Menu",
    ["Dashboard", "Tasks", "Goals", "Progress", "Time Planner", "AI Coach"],
)
st.sidebar.divider()
st.sidebar.text_input(
    "Groq API key", type="password", key="groq_key", help="Or set GROQ_API_KEY env var"
)

today = date.today()
today_s = today.isoformat()
open_tasks = [t for t in data["tasks"] if not t["done"]]
overdue = [t for t in open_tasks if t["due"] < today_s]
due_today = [t for t in open_tasks if t["due"] == today_s]


# ---------- Pages ----------
if page == "Dashboard":
    st.title("Dashboard")
    if overdue:
        st.error(f"⏰ {len(overdue)} overdue task(s): " + ", ".join(t["title"] for t in overdue))
    if due_today:
        st.warning(f"🔔 {len(due_today)} task(s) due today: " + ", ".join(t["title"] for t in due_today))
    if not overdue and not due_today:
        st.success("Nothing urgent. Nice work!")

    c1, c2, c3, c4 = st.columns(4)
    total = len(data["tasks"])
    done = sum(1 for t in data["tasks"] if t["done"])
    c1.metric("Total tasks", total)
    c2.metric("Completed", done)
    c3.metric("Due today", len(due_today))
    c4.metric("Overdue", len(overdue))

    st.subheader("Goals")
    if not data["goals"]:
        st.info("No goals yet. Add one in the Goals page.")
    for g in data["goals"]:
        pct, d, n = goal_progress(g["id"])
        st.write(f"**{g['title']}** (target {g['target']}) - {d}/{n} tasks")
        st.progress(pct)

elif page == "Tasks":
    st.title("Daily Tasks")
    with st.form("new_task", clear_on_submit=True):
        title = st.text_input("Task title")
        c1, c2, c3, c4 = st.columns(4)
        due = c1.date_input("Due date", today)
        priority = c2.selectbox("Priority", ["High", "Medium", "Low"], index=1)
        minutes = c3.number_input("Minutes", 5, 600, 30, step=5)
        opts = goal_options()
        goal_label = c4.selectbox("Goal", list(opts.keys()))
        if st.form_submit_button("Add task") and title.strip():
            add_task(title.strip(), due, priority, minutes, opts[goal_label])
            save_data()
            st.rerun()

    view = st.radio("Show", ["Open", "Today", "Done", "All"], horizontal=True)
    tasks = data["tasks"]
    if view == "Open":
        tasks = [t for t in tasks if not t["done"]]
    elif view == "Today":
        tasks = [t for t in tasks if t["due"] == today_s]
    elif view == "Done":
        tasks = [t for t in tasks if t["done"]]
    tasks = sorted(tasks, key=lambda t: (t["done"], t["due"], PRIORITY_ORDER[t["priority"]]))

    if not tasks:
        st.info("No tasks here.")
    for t in tasks:
        c1, c2, c3, c4, c5 = st.columns([0.07, 0.43, 0.15, 0.2, 0.15])
        checked = c1.checkbox("done", value=t["done"], key=f"chk_{t['id']}", label_visibility="collapsed")
        if checked != t["done"]:
            t["done"] = checked
            t["done_on"] = today_s if checked else None
            save_data()
            st.rerun()
        label = f"~~{t['title']}~~" if t["done"] else t["title"]
        c2.write(label)
        c3.write(f"{t['priority']} · {t['minutes']}m")
        c4.write(f"📅 {t['due']}  🎯 {goal_name(t.get('goal_id'))}")
        if c5.button("Delete", key=f"del_{t['id']}"):
            data["tasks"] = [x for x in data["tasks"] if x["id"] != t["id"]]
            save_data()
            st.rerun()

elif page == "Goals":
    st.title("Goals")
    with st.form("new_goal", clear_on_submit=True):
        g_title = st.text_input("Goal")
        g_desc = st.text_area("Description (optional)")
        g_target = st.date_input("Target date", today + timedelta(days=30))
        if st.form_submit_button("Add goal") and g_title.strip():
            data["goals"].append(
                {
                    "id": uuid.uuid4().hex[:8],
                    "title": g_title.strip(),
                    "desc": g_desc.strip(),
                    "target": g_target.isoformat(),
                }
            )
            save_data()
            st.rerun()

    for g in data["goals"]:
        pct, d, n = goal_progress(g["id"])
        with st.container(border=True):
            st.subheader(g["title"])
            if g.get("desc"):
                st.caption(g["desc"])
            st.write(f"Target: {g['target']} · {d}/{n} tasks done ({int(pct * 100)}%)")
            st.progress(pct)
            c1, c2 = st.columns(2)
            if c1.button("✨ AI: break into tasks", key=f"ai_{g['id']}"):
                with st.spinner("Asking Groq..."):
                    prompt = (
                        f"Goal: {g['title']}. Details: {g.get('desc', '')}. "
                        f"Target date: {g['target']}. Today: {today_s}. "
                        "Break this goal into 5 to 8 concrete tasks for a student. "
                        'Return JSON only: {"tasks":[{"title":str,"minutes":int,"days_from_now":int,'
                        '"priority":"High|Medium|Low"}]}'
                    )
                    raw = ask_groq(prompt, json_mode=True)
                if raw:
                    try:
                        items = extract_json(raw).get("tasks", [])
                        for it in items:
                            pr = it.get("priority", "Medium")
                            pr = pr if pr in PRIORITY_ORDER else "Medium"
                            add_task(
                                str(it["title"]),
                                today + timedelta(days=int(it.get("days_from_now", 0))),
                                pr,
                                int(it.get("minutes", 30)),
                                g["id"],
                            )
                        save_data()
                        st.success(f"Added {len(items)} tasks.")
                        st.rerun()
                    except (ValueError, KeyError, TypeError):
                        st.error("AI reply could not be parsed. Try again.")
            if c2.button("Delete goal", key=f"delg_{g['id']}"):
                data["goals"] = [x for x in data["goals"] if x["id"] != g["id"]]
                for t in data["tasks"]:
                    if t.get("goal_id") == g["id"]:
                        t["goal_id"] = None
                save_data()
                st.rerun()

elif page == "Progress":
    st.title("Progress Tracking")
    total = len(data["tasks"])
    done = sum(1 for t in data["tasks"] if t["done"])
    st.metric("Overall completion", f"{int(done / total * 100) if total else 0}%")
    st.progress(done / total if total else 0.0)

    days = [(today - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    counts = [sum(1 for t in data["tasks"] if t.get("done_on") == d) for d in days]
    st.subheader("Tasks completed, last 7 days")
    st.bar_chart(pd.DataFrame({"completed": counts}, index=days))

    st.subheader("Goal progress")
    rows = []
    for g in data["goals"]:
        pct, d, n = goal_progress(g["id"])
        rows.append({"Goal": g["title"], "Done": d, "Total": n, "Progress %": int(pct * 100)})
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    else:
        st.info("No goals yet.")

elif page == "Time Planner":
    st.title("Time Planner")
    hours = st.slider("Hours available today", 1, 14, 6)
    plan = sorted(
        [t for t in open_tasks if t["due"] <= today_s],
        key=lambda t: (PRIORITY_ORDER[t["priority"]], t["due"]),
    )
    if not plan:
        st.info("No open tasks due today or overdue.")
    else:
        budget = hours * 60
        used = 0
        rows = []
        for t in plan:
            used += t["minutes"]
            rows.append(
                {
                    "Task": t["title"],
                    "Priority": t["priority"],
                    "Minutes": t["minutes"],
                    "Cumulative": used,
                    "Fits": "Yes" if used <= budget else "No",
                }
            )
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.write(f"Planned {used} min of {budget} min available.")
        st.progress(min(used / budget, 1.0))
        if used > budget:
            st.warning("Over capacity. Move low-priority tasks to another day.")
        if st.button("✨ AI: build my schedule"):
            lines = "\n".join(f"- {t['title']} ({t['priority']}, {t['minutes']} min)" for t in plan)
            with st.spinner("Asking Groq..."):
                out = ask_groq(
                    f"I have {hours} hours today. Make a time-blocked schedule with short breaks "
                    f"for these tasks:\n{lines}\nKeep it brief."
                )
            if out:
                st.markdown(out)

elif page == "AI Coach":
    st.title("AI Coach")
    ctx_goals = "; ".join(g["title"] for g in data["goals"]) or "none"
    ctx_tasks = "; ".join(f"{t['title']} (due {t['due']})" for t in open_tasks[:15]) or "none"
    q = st.text_area("Ask for advice", "How can I stay on track this week?")
    if st.button("Ask coach") and q.strip():
        with st.spinner("Thinking..."):
            out = ask_groq(
                f"My goals: {ctx_goals}. My open tasks: {ctx_tasks}. Today: {today_s}.\n"
                f"Question: {q}\nGive practical advice in under 150 words."
            )
        if out:
            st.markdown(out)
