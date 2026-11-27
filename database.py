import sqlite3
from pathlib import Path
from datetime import date, timedelta

DB_PATH = Path(__file__).with_name("thrivetrack.db")

def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT UNIQUE NOT NULL,
            mood INTEGER NOT NULL,
            stress INTEGER NOT NULL,
            sleep REAL NOT NULL,
            energy TEXT NOT NULL,
            workload INTEGER NOT NULL,
            activity INTEGER NOT NULL,
            screen REAL NOT NULL,
            breaks INTEGER NOT NULL,
            note TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL,
            priority TEXT NOT NULL,
            category TEXT NOT NULL,
            duration INTEGER NOT NULL DEFAULT 30,
            done INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS habits (
            habit_date TEXT PRIMARY KEY,
            water INTEGER NOT NULL DEFAULT 0,
            movement INTEGER NOT NULL DEFAULT 0,
            screen_break INTEGER NOT NULL DEFAULT 0,
            wind_down INTEGER NOT NULL DEFAULT 0
        );
        """)

def save_checkin(data):
    with connect() as con:
        con.execute("""
        INSERT INTO checkins(entry_date,mood,stress,sleep,energy,workload,activity,screen,breaks,note)
        VALUES(?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(entry_date) DO UPDATE SET
        mood=excluded.mood, stress=excluded.stress, sleep=excluded.sleep,
        energy=excluded.energy, workload=excluded.workload, activity=excluded.activity,
        screen=excluded.screen, breaks=excluded.breaks, note=excluded.note
        """, (date.today().isoformat(), data["mood"], data["stress"], data["sleep"],
              data["energy"], data["workload"], data["activity"], data["screen"],
              data["breaks"], data["note"]))

def get_latest_checkin():
    with connect() as con:
        row = con.execute("SELECT * FROM checkins ORDER BY entry_date DESC LIMIT 1").fetchone()
    return dict(row) if row else None

def get_checkin_history(days=None):
    with connect() as con:
        if days:
            start = (date.today() - timedelta(days=days-1)).isoformat()
            rows = con.execute("SELECT * FROM checkins WHERE entry_date>=? ORDER BY entry_date", (start,)).fetchall()
        else:
            rows = con.execute("SELECT * FROM checkins ORDER BY entry_date", ()).fetchall()
    return [dict(r) for r in rows]

def get_tasks():
    with connect() as con:
        rows = con.execute("SELECT * FROM tasks ORDER BY done, due_date, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END").fetchall()
    return [dict(r) for r in rows]

def add_task(title, due_date, priority, category, duration):
    with connect() as con:
        con.execute("INSERT INTO tasks(title,due_date,priority,category,duration) VALUES(?,?,?,?,?)",
                    (title, due_date, priority, category, duration))

def update_task(task_id, **fields):
    allowed = {"done"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return
    clause = ", ".join(f"{k}=?" for k in updates)
    with connect() as con:
        con.execute(f"UPDATE tasks SET {clause} WHERE id=?", (*updates.values(), task_id))

def delete_task(task_id):
    with connect() as con:
        con.execute("DELETE FROM tasks WHERE id=?", (task_id,))

def get_habits(day):
    with connect() as con:
        row = con.execute("SELECT * FROM habits WHERE habit_date=?", (day,)).fetchone()
    return dict(row) if row else {}

def save_habits(day, values):
    with connect() as con:
        con.execute("""
        INSERT INTO habits(habit_date,water,movement,screen_break,wind_down) VALUES(?,?,?,?,?)
        ON CONFLICT(habit_date) DO UPDATE SET water=excluded.water,
        movement=excluded.movement, screen_break=excluded.screen_break, wind_down=excluded.wind_down
        """, (day, values["water"], int(values["movement"]), int(values["screen_break"]), int(values["wind_down"])))

def get_habit_history(days=7):
    start = (date.today() - timedelta(days=days-1)).isoformat()
    with connect() as con:
        rows = con.execute("SELECT * FROM habits WHERE habit_date>=? ORDER BY habit_date", (start,)).fetchall()
    return [dict(r) for r in rows]

def get_weekly_summary():
    rows = get_checkin_history(days=7)
    if not rows:
        return None
    return {
        "count": len(rows),
        "sleep": sum(r["sleep"] for r in rows) / len(rows),
        "stress": sum(r["stress"] for r in rows) / len(rows),
        "activity": sum(r["activity"] for r in rows) / len(rows)
    }
