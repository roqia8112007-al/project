# -*- coding: utf-8 -*-
"""Study Planner - تطبيق مخطط الدراسة"""
import sqlite3
import os
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)
app.secret_key = "study-planner-secret-key-2026"


# ============ قاعدة البيانات ============
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL DEFAULT (DATE('now'))
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            minutes INTEGER NOT NULL,
            study_date TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (DATETIME('now')),
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            daily_minutes INTEGER NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


# ============ دوال مساعدة قابلة لإعادة الاستخدام ============
def get_subjects():
    conn = get_db()
    subjects = conn.execute("SELECT * FROM subjects ORDER BY name ASC").fetchall()
    conn.close()
    return subjects


def get_subject_by_id(subject_id):
    conn = get_db()
    subject = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
    conn.close()
    return subject


def get_all_sessions():
    conn = get_db()
    sessions = conn.execute(
        """SELECT s.id, s.minutes, s.study_date, s.created_at,
                  sub.name AS subject_name
           FROM sessions s
           JOIN subjects sub ON sub.id = s.subject_id
           ORDER BY s.created_at DESC, s.id DESC"""
    ).fetchall()
    conn.close()
    return sessions


def get_total_minutes():
    conn = get_db()
    total = conn.execute("SELECT COALESCE(SUM(minutes), 0) AS t FROM sessions").fetchone()["t"]
    conn.close()
    return total


def get_session_count():
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()["c"]
    conn.close()
    return count


def get_minutes_per_subject():
    conn = get_db()
    rows = conn.execute(
        """SELECT sub.name, COALESCE(SUM(s.minutes), 0) AS minutes
           FROM subjects sub
           LEFT JOIN sessions s ON s.subject_id = sub.id
           GROUP BY sub.id
           ORDER BY minutes DESC, sub.name ASC"""
    ).fetchall()
    conn.close()
    return rows


def get_minutes_on(date_str):
    conn = get_db()
    total = conn.execute(
        "SELECT COALESCE(SUM(minutes), 0) AS t FROM sessions WHERE study_date = ?",
        (date_str,),
    ).fetchone()["t"]
    conn.close()
    return total


def get_daily_goal_minutes():
    conn = get_db()
    row = conn.execute("SELECT daily_minutes FROM goals ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    if row is None:
        return None
    return row["daily_minutes"]


def get_last_seven_days_minutes():
    """يُرجع قائمة بمدة الدراسة لآخر 7 أيام (الأقدم أولاً)."""
    today = date.today()
    result = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        result.append(
            {
                "date": day.strftime("%Y-%m-%d"),
                "label": day.strftime("%m/%d"),
                "weekday": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"][day.weekday()],
                "minutes": get_minutes_on(day.strftime("%Y-%m-%d")),
            }
        )
    return result


def format_hours_minutes(total_minutes):
    """يحوّل الدقائق إلى نص مثل: 3 ساعات و 45 دقيقة."""
    total_minutes = int(total_minutes)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours > 0 and minutes > 0:
        return f"{hours} ساعة و {minutes} دقيقة"
    elif hours > 0:
        return f"{hours} ساعة"
    else:
        return f"{minutes} دقيقة"


def format_hours_decimal(total_minutes):
    return round(total_minutes / 60.0, 2)


def validate_minutes(hours, minutes):
    """يتحقق من صحة المدة المدخلة. يُرجع (صالح، إجمالي الدقائق، رسالة الخطأ)."""
    try:
        h = int(hours) if str(hours).strip() != "" else 0
        m = int(minutes) if str(minutes).strip() != "" else 0
    except (ValueError, TypeError):
        return False, 0, "الرجاء إدخال أرقام صحيحة."
    if h < 0 or m < 0:
        return False, 0, "لا يمكن أن تكون المدة بالسالب."
    if h == 0 and m == 0:
        return False, 0, "الرجاء إدخال مدة دراسة أكبر من صفر."
    if h > 24 or m > 59:
        return False, 0, "الساعات بحد أقصى 24 والدقائق من 0 إلى 59."
    return True, h * 60 + m, ""


def get_achievement_data():
    """يحسب نسبة الإنجاز والرسالة التحفيزية والشارات باستخدام if/else."""
    goal = get_daily_goal_minutes()
    today_minutes = get_minutes_on(date.today().strftime("%Y-%m-%d"))

    percent = 0
    message = ""
    badge = ""
    if goal is None:
        message = "لم تقم بتحديد هدف يومي بعد. حدّد هدفك الآن وابدأ رحلة الإنجاز!"
        percent = 0
    else:
        percent = int((today_minutes / goal) * 100) if goal > 0 else 0
        if percent >= 100:
            message = "ممتاز! لقد حققت هدف اليوم، أحسنت!"
        elif percent >= 75:
            message = "أنت على بعد خطوات قليلة من هدفك، واصل التقدم!"
        elif percent >= 50:
            message = "عمل رائع! تجاوزت منتصف الطريق، استمر."
        elif percent >= 25:
            message = "بداية جيدة، أكمل ما تبقى لتحقق هدفك."
        elif percent > 0:
            message = "كل دقيقة دراسة تقرّبك من هدفك، ابدأ جلسة جديدة الآن!"
        else:
            message = "لم تسجل أي دراسة اليوم. ابدأ الآن ولا تؤجل!"

    total_minutes = get_total_minutes()
    session_count = get_session_count()

    # الشارات تُمنح حسب الإنجاز الكلي
    badges = []
    if session_count >= 1:
        badges.append({"icon": "🌱", "name": "البداية", "desc": "أكملت أول جلسة دراسة"})
    if session_count >= 10:
        badges.append({"icon": "🔥", "name": "الثبات", "desc": "أكملت 10 جلسات دراسة"})
    if session_count >= 25:
        badges.append({"icon": "⚡", "name": "النشاط", "desc": "أكملت 25 جلسة دراسة"})
    if total_minutes >= 60:
        badges.append({"icon": "⏰", "name": "ساعة كاملة", "desc": "درست أكثر من ساعة إجمالاً"})
    if total_minutes >= 600:
        badges.append({"icon": "🏅", "name": "عشر ساعات", "desc": "درست أكثر من 10 ساعات إجمالاً"})
    if total_minutes >= 3000:
        badges.append({"icon": "👑", "name": "خمسون ساعة", "desc": "درست أكثر من 50 ساعة إجمالاً"})
    if percent >= 100 and goal is not None:
        badges.append({"icon": "🎯", "name": "هدف اليوم", "desc": "حققت هدفك اليومي"})

    return {
        "goal_minutes": goal,
        "today_minutes": today_minutes,
        "percent": percent,
        "message": message,
        "badges": badges,
        "total_minutes": total_minutes,
        "session_count": session_count,
    }


# ============ المسارات ============
@app.route("/")
def index():
    subjects = get_subjects()
    total_minutes = get_total_minutes()
    sessions_count = get_session_count()
    goal = get_daily_goal_minutes()
    return render_template(
        "index.html",
        subjects=subjects,
        subjects_count=len(subjects),
        total_minutes=total_minutes,
        total_text=format_hours_minutes(total_minutes),
        sessions_count=sessions_count,
        goal=goal,
        goal_text=format_hours_minutes(goal) if goal is not None else None,
        today_minutes=get_minutes_on(date.today().strftime("%Y-%m-%d")),
    )


@app.route("/subjects", methods=["GET", "POST"])
def subjects():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("الرجاء إدخال اسم المادة.", "error")
        elif len(name) > 60:
            flash("اسم المادة طويل جداً (بحد أقصى 60 حرفاً).", "error")
        else:
            conn = get_db()
            try:
                conn.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
                conn.commit()
                flash(f"تمت إضافة المادة '{name}' بنجاح.", "success")
            except sqlite3.IntegrityError:
                flash("هذه المادة مضافة بالفعل.", "error")
            finally:
                conn.close()
        return redirect(url_for("subjects"))
    return render_template("subjects.html", subjects=get_subjects())


@app.route("/subjects/delete/<int:subject_id>", methods=["POST"])
def delete_subject(subject_id):
    subject = get_subject_by_id(subject_id)
    if subject is None:
        flash("المادة غير موجودة.", "error")
    else:
        conn = get_db()
        conn.execute("DELETE FROM sessions WHERE subject_id = ?", (subject_id,))
        conn.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
        conn.commit()
        conn.close()
        flash(f"تم حذف المادة '{subject['name']}' وجميع جلساتها.", "success")
    return redirect(url_for("subjects"))


@app.route("/study", methods=["GET", "POST"])
def study():
    subjects = get_subjects()
    saved = None
    if request.method == "POST":
        subject_id = request.form.get("subject_id", "")
        planned_hours = request.form.get("hours", "0")
        planned_minutes = request.form.get("minutes", "0")
        actual_minutes_str = request.form.get("actual_minutes", "")

        if not subject_id:
            flash("الرجاء اختيار المادة.", "error")
        else:
            subject = get_subject_by_id(subject_id)
            if subject is None:
                flash("المادة غير موجودة.", "error")
            else:
                ok, planned_total, err = validate_minutes(planned_hours, planned_minutes)
                if not ok:
                    flash(err, "error")
                else:
                    try:
                        actual = int(actual_minutes_str) if actual_minutes_str.strip() != "" else planned_total
                    except ValueError:
                        actual = planned_total
                    if actual < 0:
                        actual = 0
                    if actual > 24 * 60:
                        actual = 24 * 60
                    conn = get_db()
                    conn.execute(
                        "INSERT INTO sessions (subject_id, minutes, study_date) VALUES (?, ?, ?)",
                        (subject_id, actual, date.today().strftime("%Y-%m-%d")),
                    )
                    conn.commit()
                    conn.close()
                    saved = {
                        "subject": subject["name"],
                        "minutes": actual,
                        "text": format_hours_minutes(actual),
                    }
                    flash(f"تم حفظ جلسة الدراسة ({format_hours_minutes(actual)}) بنجاح.", "success")
                    return redirect(url_for("study"))
    return render_template("study.html", subjects=subjects, saved=saved)


@app.route("/statistics")
def statistics():
    sessions = get_all_sessions()
    total_minutes = get_total_minutes()
    per_subject = get_minutes_per_subject()
    max_minutes = max([r["minutes"] for r in per_subject], default=0)
    week = get_last_seven_days_minutes()
    week_max = max([d["minutes"] for d in week], default=0)
    return render_template(
        "statistics.html",
        sessions=sessions,
        sessions_count=len(sessions),
        total_minutes=total_minutes,
        total_text=format_hours_minutes(total_minutes),
        total_hours=format_hours_decimal(total_minutes),
        per_subject=per_subject,
        max_minutes=max_minutes,
        week=week,
        week_max=week_max,
        avg_text=format_hours_minutes(total_minutes // len(sessions)) if len(sessions) > 0 else "0 دقيقة",
    )


@app.route("/achievements", methods=["GET", "POST"])
def achievements():
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "reset":
            conn = get_db()
            conn.execute("DELETE FROM goals")
            conn.commit()
            conn.close()
            flash("تم حذف الهدف اليومي.", "success")
        else:
            goal_minutes_str = request.form.get("goal_minutes", "").strip()
            try:
                goal_minutes = int(goal_minutes_str)
            except ValueError:
                goal_minutes = -1
            if goal_minutes <= 0:
                flash("الرجاء إدخال عدد دقائق صحيح أكبر من صفر.", "error")
            elif goal_minutes > 24 * 60:
                flash("الحد الأقصى للهدف اليومي هو 1440 دقيقة (24 ساعة).", "error")
            else:
                conn = get_db()
                conn.execute("DELETE FROM goals")
                conn.execute("INSERT INTO goals (daily_minutes) VALUES (?)", (goal_minutes,))
                conn.commit()
                conn.close()
                flash(f"تم تعيين الهدف اليومي: {format_hours_minutes(goal_minutes)}.", "success")
        return redirect(url_for("achievements"))
    data = get_achievement_data()
    week = get_last_seven_days_minutes()
    return render_template("achievements.html", data=data, week=week)


# مسار صغير (JSON) يُستخدم لعرض الإحصائيات الحية أثناء جلسة الدراسة
@app.route("/api/summary")
def api_summary():
    return jsonify(
        {
            "total_minutes": get_total_minutes(),
            "sessions_count": get_session_count(),
            "today_minutes": get_minutes_on(date.today().strftime("%Y-%m-%d")),
        }
    )


@app.errorhandler(404)
def not_found(error):
    return render_template("index.html", error_404=True), 404


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
