def build_wellness_feedback(data):
    """Transparent, rule-based suggestions from the user's own check-in."""
    suggestions = []
    if data["sleep"] < 7:
        suggestions.append(("🌙 Protect your rest", "If possible, make room for a regular wind-down and a consistent sleep window tonight."))
    if data["stress"] >= 7:
        suggestions.append(("🫁 Pause and reset", "Try a short breathing pause, then identify one thing that can wait. Consider talking with someone you trust."))
    if data["energy"] == "Low":
        suggestions.append(("🔋 Match the task to your energy", "Start with a small 5–10 minute task, or choose recovery if you need it."))
    if data["workload"] >= 8:
        suggestions.append(("🧩 Make the workload smaller", "Write down the deadlines, choose the nearest essential task and break it into a first step."))
    if data["activity"] < 20:
        suggestions.append(("🚶 Add gentle movement", "A comfortable short walk or stretch break can help break up long periods of sitting."))
    if data["screen"] >= 7:
        suggestions.append(("👀 Give your eyes a break", "Step away from screens briefly and consider a low-screen wind-down before bed."))
    if data["mood"] <= 3:
        suggestions.append(("💚 Find a little support", "Choose one manageable action and consider connecting with someone you trust, especially if low mood continues."))
    if data["breaks"] <= 1 and data["workload"] >= 5:
        suggestions.append(("☕ Schedule a real break", "Try a short break between focused work sessions rather than pushing through continuously."))
    if not suggestions:
        suggestions.append(("✨ Keep what is working", "Your check-in does not highlight a specific strain indicator. Keep your routine flexible and protect time for rest."))
    return suggestions[:5]

def build_daily_plan(tasks, available_minutes, energy):
    """Prioritize open tasks without exceeding the user's available time."""
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    energy_limit = {"Low": 45, "Medium": 90, "High": 180}[energy]
    budget = min(int(available_minutes), energy_limit)
    ordered = sorted(tasks, key=lambda t: (
        priority_order.get(t["priority"], 3),
        t["due_date"],
        t["duration"]
    ))
    plan, used = [], 0
    for task in ordered:
        duration = int(task["duration"])
        if used + duration <= budget:
            reason = "high priority" if task["priority"] == "High" else "earlier deadline" if task["due_date"] else "available time"
            plan.append({"title": task["title"], "minutes": duration, "reason": reason})
            used += duration
    if plan and used < budget:
        plan.append({"title": "Take a proper break", "minutes": min(10, budget-used), "reason": "recovery is part of a balanced plan"})
    return plan

def get_quick_action(situation, energy, minutes):
    text = (situation or "").lower()
    actions = []
    if any(word in text for word in ["exam", "test", "assignment", "deadline", "project", "study"]):
        actions.append("Write down the deadlines and choose the most urgent task.")
        actions.append(f"Work on one clearly defined step for {min(20, int(minutes))} minutes.")
    elif any(word in text for word in ["tired", "exhausted", "sleep", "overwhelmed"]):
        actions.append("Pause and check whether you need rest, food, water, movement or support.")
        actions.append("If you can, postpone one non-urgent task and choose a gentle next step.")
    else:
        actions.append("Name the one thing that would make the next hour easier.")
        actions.append("Choose a small action you can begin without needing everything to be perfect.")
    if energy == "Low":
        actions.append("Keep the plan light: try a 5-minute start or take a recovery break.")
    elif energy == "High":
        actions.append("Use your energy for one important task, then schedule a break before moving on.")
    else:
        actions.append("Aim for one moderate task followed by a short break.")
    actions.append("If the situation feels too heavy to manage alone, reach out to someone you trust.")
    return actions[:4]

def get_habit_suggestions(current):
    ideas = []
    if current.get("water", 0) < 4:
        ideas.append("Keep water nearby and drink regularly according to your needs.")
    if not current.get("movement", 0):
        ideas.append("Try standing, stretching or walking briefly between long study sessions.")
    if not current.get("screen_break", 0):
        ideas.append("Look away from your screen and rest your eyes for a few minutes.")
    if not current.get("wind_down", 0):
        ideas.append("Choose a calming activity before bedtime, such as reading or preparing tomorrow's essentials.")
    return ideas or ["You have checked off today's selected habits. Keep the routine flexible and kind to yourself."]

def get_support_message():
    return (
        "Wellness tools can help with reflection, but they cannot replace human care. "
        "If stress, anxiety or low mood is persistent, affects daily life, or feels difficult to manage, "
        "consider speaking with a trusted friend, family member, college counsellor or qualified professional. "
        "If you or someone else is in immediate danger, contact local emergency services."
    )
