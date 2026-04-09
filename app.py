from flask import Flask, render_template, request, redirect, jsonify, session, Response
import sqlite3, hashlib, os, base64, json
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = "mindcare_secret_2024_xk9"

# ── DB ───────────────────────────────────────────────────────
def get_db():
    db = sqlite3.connect("database.db")
    db.row_factory = sqlite3.Row
    return db

def hash_pw(p): return hashlib.sha256(p.encode()).hexdigest()

def init_db():
    db = get_db(); c = db.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, username TEXT UNIQUE, password TEXT,
        role TEXT DEFAULT 'patient', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS memories(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, text TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, medicine TEXT, time TEXT);
    CREATE TABLE IF NOT EXISTS game_scores(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, game_type TEXT,
        score INTEGER, max_score INTEGER, duration_seconds INTEGER,
        timed_out INTEGER DEFAULT 0,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS chat_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, role TEXT, message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS people(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_user_id INTEGER,
        name TEXT, relation TEXT, interests TEXT,
        notes TEXT, photo_data TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, title TEXT, description TEXT,
        event_date TEXT, event_time TEXT, event_type TEXT DEFAULT 'general',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, title TEXT, body TEXT, color TEXT DEFAULT '#fffbe6',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS visitors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        relation TEXT,
        notes TEXT,
        face_encoding TEXT,
        photo_data TEXT,
        registered_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    """)
    try:
        c.execute("INSERT INTO users(name,username,password,role) VALUES(?,?,?,?)",
            ("Demo Patient","patient",hash_pw("patient123"),"patient"))
        c.execute("INSERT INTO users(name,username,password,role) VALUES(?,?,?,?)",
            ("Dr. Caregiver","caregiver",hash_pw("care123"),"caregiver"))
    except: pass
    db.commit()

init_db()

def login_required(f):
    @wraps(f)
    def dec(*a,**k):
        if 'user_id' not in session: return redirect('/login')
        return f(*a,**k)
    return dec

# ════════════════════════════════════════════════════════════
# AUTH
# ════════════════════════════════════════════════════════════
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u,p = request.form.get("username",""), request.form.get("password","")
        db=get_db()
        row=db.execute("SELECT id,name,role FROM users WHERE username=? AND password=?",(u,hash_pw(p))).fetchone()
        if row:
            session.update(user_id=row["id"],user_name=row["name"],user_role=row["role"])
            return redirect("/caregiver" if row["role"]=="caregiver" else "/")
        return render_template("login.html", error="Invalid username or password")
    return render_template("login.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        db=get_db()
        try:
            db.execute("INSERT INTO users(name,username,password,role) VALUES(?,?,?,?)",
                (request.form.get("name"),request.form.get("username"),
                 hash_pw(request.form.get("password","")),request.form.get("role","patient")))
            db.commit(); return redirect("/login?registered=1")
        except: return render_template("register.html", error="Username already taken")
    return render_template("register.html")

@app.route("/logout")
def logout(): session.clear(); return redirect("/login")

# ════════════════════════════════════════════════════════════
# PATIENT HOME
# ════════════════════════════════════════════════════════════
@app.route("/")
@login_required
def index():
    db=get_db(); uid=session["user_id"]
    people=db.execute(
        "SELECT id,name,relation,interests,notes,CASE WHEN photo_data!='' AND photo_data IS NOT NULL THEN 1 ELSE 0 END as has_photo FROM people WHERE patient_user_id=? ORDER BY id DESC",
        (uid,)).fetchall()
    today=date.today().isoformat()
    events=db.execute(
        "SELECT * FROM events WHERE user_id=? AND event_date>=? ORDER BY event_date,event_time LIMIT 8",
        (uid,today)).fetchall()
    notes=db.execute("SELECT * FROM notes WHERE user_id=? ORDER BY id DESC LIMIT 6",(uid,)).fetchall()
    reminders=db.execute("SELECT * FROM reminders WHERE user_id=?",(uid,)).fetchall()
    return render_template("index.html", user_name=session["user_name"],
        people=people, events=events, notes=notes, reminders=reminders)

# ════════════════════════════════════════════════════════════
# PHOTOS (safe serving)
# ════════════════════════════════════════════════════════════
def serve_photo_field(data):
    if not data: return Response(status=404)
    if data.startswith("data:"):
        header,b64=data.split(",",1)
        mime=header.split(":")[1].split(";")[0]
        import base64 as b64m
        return Response(b64m.b64decode(b64), mimetype=mime)
    return Response(status=404)

@app.route("/person_photo/<int:pid>")
@login_required
def person_photo(pid):
    row=get_db().execute("SELECT photo_data FROM people WHERE id=?",(pid,)).fetchone()
    return serve_photo_field(row["photo_data"] if row else None)

@app.route("/visitor_photo/<int:vid>")
@login_required
def visitor_photo(vid):
    row=get_db().execute("SELECT photo_data FROM visitors WHERE id=?",(vid,)).fetchone()
    return serve_photo_field(row["photo_data"] if row else None)

@app.route("/get_person/<int:pid>")
@login_required
def get_person(pid):
    row=get_db().execute("SELECT id,name,relation,interests,notes,photo_data FROM people WHERE id=?",(pid,)).fetchone()
    if not row: return jsonify({"error":"Not found"}),404
    return jsonify({"id":row["id"],"name":row["name"],"relation":row["relation"],
        "interests":row["interests"],"notes":row["notes"],"photo":row["photo_data"] or ""})

# ════════════════════════════════════════════════════════════
# MEMORY / REMINDERS / NOTES / EVENTS
# ════════════════════════════════════════════════════════════
@app.route("/add_memory", methods=["POST"])
@login_required
def add_memory():
    db=get_db(); db.execute("INSERT INTO memories(user_id,text) VALUES(?,?)",(session["user_id"],request.form["memory"])); db.commit(); return redirect("/")

@app.route("/add_reminder", methods=["POST"])
@login_required
def add_reminder():
    db=get_db()
    db.execute("INSERT INTO reminders(user_id,medicine,time) VALUES(?,?,?)",(session["user_id"],request.form["medicine"],request.form["time"]))
    db.commit(); return redirect("/")

@app.route("/add_reminder_api", methods=["POST"])
@login_required
def add_reminder_api():
    d=request.json; db=get_db()
    db.execute("INSERT INTO reminders(user_id,medicine,time) VALUES(?,?,?)",(session["user_id"],d["medicine"],d["time"]))
    db.commit(); return jsonify({"ok":True,"message":f"Reminder set: {d['medicine']} at {d['time']}"})

@app.route("/delete_reminder/<int:rid>", methods=["POST"])
@login_required
def delete_reminder(rid):
    db=get_db(); db.execute("DELETE FROM reminders WHERE id=? AND user_id=?",(rid,session["user_id"])); db.commit(); return jsonify({"ok":True})

@app.route("/add_note", methods=["POST"])
@login_required
def add_note():
    d=request.json; db=get_db()
    db.execute("INSERT INTO notes(user_id,title,body,color) VALUES(?,?,?,?)",(session["user_id"],d.get("title",""),d.get("body",""),d.get("color","#fffbe6")))
    db.commit(); return jsonify({"ok":True})

@app.route("/delete_note/<int:nid>", methods=["POST"])
@login_required
def delete_note(nid):
    db=get_db(); db.execute("DELETE FROM notes WHERE id=? AND user_id=?",(nid,session["user_id"])); db.commit(); return jsonify({"ok":True})

@app.route("/add_event", methods=["POST"])
@login_required
def add_event():
    d=request.json; db=get_db()
    db.execute("INSERT INTO events(user_id,title,description,event_date,event_time,event_type) VALUES(?,?,?,?,?,?)",
        (session["user_id"],d["title"],d.get("description",""),d["date"],d.get("time",""),d.get("type","general")))
    db.commit(); return jsonify({"ok":True})

@app.route("/get_events")
@login_required
def get_events():
    rows=get_db().execute("SELECT * FROM events WHERE user_id=? ORDER BY event_date,event_time",(session["user_id"],)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/delete_event/<int:eid>", methods=["POST"])
@login_required
def delete_event(eid):
    db=get_db(); db.execute("DELETE FROM events WHERE id=? AND user_id=?",(eid,session["user_id"])); db.commit(); return jsonify({"ok":True})

@app.route("/get_upcoming_notifications")
@login_required
def get_upcoming_notifications():
    today=date.today().isoformat()
    rows=get_db().execute("SELECT * FROM events WHERE user_id=? AND event_date=? ORDER BY event_time",(session["user_id"],today)).fetchall()
    return jsonify([dict(r) for r in rows])

# ════════════════════════════════════════════════════════════
# GAMES
# ════════════════════════════════════════════════════════════
@app.route("/visitor")
@login_required
def visitor_page(): return render_template("visitor.html", user_name=session.get("user_name", "Guest"))

@app.route("/games")
@login_required
def games(): return render_template("games.html",user_name=session["user_name"])

@app.route("/save_score", methods=["POST"])
@login_required
def save_score():
    d=request.json; db=get_db()
    db.execute("INSERT INTO game_scores(user_id,game_type,score,max_score,duration_seconds,timed_out) VALUES(?,?,?,?,?,?)",
        (session["user_id"],d["game_type"],d["score"],d["max_score"],d.get("duration",0),int(d.get("timed_out",False))))
    db.commit(); return jsonify({"ok":True})

# ════════════════════════════════════════════════════════════
# PEOPLE / MEMORY BOARD
# ════════════════════════════════════════════════════════════
@app.route("/caregiver/add_person", methods=["POST"])
@login_required
def add_person():
    photo=request.files.get("photo"); photo_data=""
    if photo and photo.filename:
        raw=photo.read(); ext=photo.filename.rsplit(".",1)[-1].lower()
        mime={"jpg":"jpeg","jpeg":"jpeg","png":"png","gif":"gif","webp":"webp"}.get(ext,"jpeg")
        photo_data=f"data:image/{mime};base64,"+base64.b64encode(raw).decode()
    db=get_db()
    patient_id=request.form.get("patient_user_id")
    if not patient_id:
        row=db.execute("SELECT id FROM users WHERE role='patient' ORDER BY id LIMIT 1").fetchone()
        patient_id=row["id"] if row else 1
    db.execute("INSERT INTO people(patient_user_id,name,relation,interests,notes,photo_data) VALUES(?,?,?,?,?,?)",
        (patient_id,request.form.get("name",""),request.form.get("relation",""),
         request.form.get("interests",""),request.form.get("notes",""),photo_data))
    db.commit(); return redirect("/caregiver")

@app.route("/caregiver/delete_person/<int:pid>", methods=["POST"])
@login_required
def delete_person(pid):
    get_db().execute("DELETE FROM people WHERE id=?",(pid,)); get_db().commit()
    db=get_db(); db.execute("DELETE FROM people WHERE id=?",(pid,)); db.commit()
    return jsonify({"ok":True})

# ════════════════════════════════════════════════════════════
# VISITORS / FACE RECOGNITION
# ════════════════════════════════════════════════════════════

def _face_enc_from_b64(img_b64):
    """Extract face encoding from base64 image. Returns list or None."""
    try:
        import face_recognition, numpy as np
        from PIL import Image
        import io
        if img_b64.startswith("data:"):
            img_b64 = img_b64.split(",",1)[1]
        raw = base64.b64decode(img_b64)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        arr = np.array(img)
        locs = face_recognition.face_locations(arr)
        if not locs:
            return None, "No face detected in image"
        encs = face_recognition.face_encodings(arr, locs)
        return encs[0].tolist(), None
    except ImportError:
        return None, "face_recognition library not installed"
    except Exception as e:
        return None, str(e)

@app.route("/visitor/register", methods=["POST"])
@login_required
def register_visitor():
    """Caregiver registers a visitor with a photo capture."""
    data = request.json
    name = data.get("name","").strip()
    relation = data.get("relation","").strip()
    notes = data.get("notes","").strip()
    photo_b64 = data.get("photo","")  # base64 data URL

    if not name:
        return jsonify({"ok":False,"error":"Name is required"})
    if not photo_b64:
        return jsonify({"ok":False,"error":"Photo is required"})

    encoding, err = _face_enc_from_b64(photo_b64)
    if err and "not installed" not in err:
        # Still save without encoding if face not detected clearly
        pass

    db=get_db()
    db.execute("INSERT INTO visitors(name,relation,notes,face_encoding,photo_data,registered_by) VALUES(?,?,?,?,?,?)",
        (name, relation, notes,
         json.dumps(encoding) if encoding else None,
         photo_b64,
         session["user_id"]))
    db.commit()
    msg = f"Visitor '{name}' registered successfully."
    if err and "not installed" not in err:
        msg += f" Note: {err} — face recognition may not work."
    return jsonify({"ok":True,"message":msg})

@app.route("/visitor/recognize", methods=["POST"])
@login_required
def recognize_visitor():
    """Match a captured frame against registered visitors."""
    data = request.json
    photo_b64 = data.get("photo","")
    if not photo_b64:
        return jsonify({"ok":False,"error":"No photo provided"})

    try:
        import face_recognition, numpy as np
        from PIL import Image
        import io

        if photo_b64.startswith("data:"):
            photo_b64 = photo_b64.split(",",1)[1]
        raw = base64.b64decode(photo_b64)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        arr = np.array(img)

        locs = face_recognition.face_locations(arr)
        if not locs:
            return jsonify({"ok":True,"found":False,"message":"No face detected. Please look at the camera."})

        unknown_enc = face_recognition.face_encodings(arr, locs)[0]

        db=get_db()
        visitors=db.execute("SELECT id,name,relation,notes,face_encoding FROM visitors WHERE face_encoding IS NOT NULL").fetchall()

        best_match = None
        best_dist = 0.55  # threshold

        for v in visitors:
            try:
                known_enc = np.array(json.loads(v["face_encoding"]))
                dist = face_recognition.face_distance([known_enc], unknown_enc)[0]
                if dist < best_dist:
                    best_dist = dist
                    best_match = v
            except: continue

        if best_match:
            return jsonify({
                "ok":True,"found":True,
                "id":best_match["id"],
                "name":best_match["name"],
                "relation":best_match["relation"] or "Visitor",
                "notes":best_match["notes"] or "",
                "confidence": round((1-best_dist)*100)
            })
        else:
            return jsonify({"ok":True,"found":False,"message":"Face not recognised. They may not be registered yet."})

    except ImportError:
        return jsonify({"ok":False,"error":"face_recognition not installed","install":"pip install face-recognition"})
    except Exception as e:
        return jsonify({"ok":False,"error":str(e)})

@app.route("/visitor/list")
@login_required
def list_visitors():
    rows=get_db().execute("SELECT id,name,relation,notes,CASE WHEN photo_data IS NOT NULL AND photo_data!='' THEN 1 ELSE 0 END as has_photo,created_at FROM visitors ORDER BY id DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/visitor/delete/<int:vid>", methods=["POST"])
@login_required
def delete_visitor(vid):
    db=get_db(); db.execute("DELETE FROM visitors WHERE id=?",(vid,)); db.commit()
    return jsonify({"ok":True})

# ════════════════════════════════════════════════════════════
# CAREGIVER DASHBOARD
# ════════════════════════════════════════════════════════════
@app.route("/caregiver")
@login_required
def caregiver():
    db=get_db()
    memories=db.execute("SELECT * FROM memories ORDER BY id DESC LIMIT 30").fetchall()
    reminders=db.execute("SELECT * FROM reminders").fetchall()
    game_stats=db.execute("""
        SELECT game_type,
            ROUND(AVG(CAST(score AS FLOAT)/NULLIF(max_score,0)*100),1) as avg_pct,
            COUNT(*) as sessions, MAX(played_at) as last_played,
            SUM(timed_out) as timeouts
        FROM game_scores GROUP BY game_type ORDER BY last_played DESC""").fetchall()
    recent_scores=db.execute("""
        SELECT game_type,score,max_score,duration_seconds,timed_out,played_at
        FROM game_scores ORDER BY played_at DESC LIMIT 20""").fetchall()
    people=db.execute(
        "SELECT id,name,relation,interests,notes,CASE WHEN photo_data!='' AND photo_data IS NOT NULL THEN 1 ELSE 0 END as has_photo FROM people ORDER BY id DESC").fetchall()
    visitors=db.execute(
        "SELECT id,name,relation,notes,CASE WHEN photo_data IS NOT NULL AND photo_data!='' THEN 1 ELSE 0 END as has_photo,CASE WHEN face_encoding IS NOT NULL THEN 1 ELSE 0 END as has_face,created_at FROM visitors ORDER BY id DESC").fetchall()
    events=db.execute("SELECT * FROM events ORDER BY event_date,event_time").fetchall()
    patients=db.execute("SELECT id,name FROM users WHERE role='patient'").fetchall()
    analysis=generate_medical_analysis(game_stats)
    return render_template("caregiver.html",user_name=session["user_name"],
        memories=memories,reminders=reminders,game_stats=game_stats,
        recent_scores=recent_scores,people=people,visitors=visitors,
        events=events,patients=patients,analysis=analysis)

def generate_medical_analysis(game_stats):
    if not game_stats: return None
    scores={r["game_type"]:r["avg_pct"] for r in game_stats if r["avg_pct"] is not None}
    if not scores: return None
    overall=round(sum(scores.values())/len(scores),1)
    if overall>=75: level,color,note="Stable","#18a058","Cognitive performance is within a healthy range. Continue regular exercises and social engagement."
    elif overall>=50: level,color,note="Mild Decline","#d97706","Some areas show mild decline. Recommend increasing game frequency and structured daily routines."
    elif overall>=30: level,color,note="Moderate Concern","#ea580c","Multiple cognitive domains show notable decline. Consider clinical evaluation and occupational therapy."
    else: level,color,note="Significant Decline","#dc2626","Significant decline across all domains. Urgent clinical review and specialist referral is strongly advised."
    weakest=min(scores,key=scores.get); strongest=max(scores,key=scores.get)
    return dict(overall=overall,level=level,color=color,note=note,weakest=weakest,strongest=strongest,scores=scores)

# ════════════════════════════════════════════════════════════
# AI CHAT — with tool use (add reminder, add event, list reminders)
# ════════════════════════════════════════════════════════════
@app.route("/chat", methods=["POST"])
@login_required
def chat():
    try:
        import anthropic as ac
    except ImportError:
        return jsonify({"reply":"Please run: pip install anthropic"})

    d=request.json; msg=d.get("message","")
    uid=session["user_id"]; uname=session["user_name"]
    db=get_db()

    # History
    hist=list(reversed(db.execute(
        "SELECT role,message FROM chat_history WHERE user_id=? ORDER BY id DESC LIMIT 14",(uid,)).fetchall()))
    messages=[{"role":r["role"],"content":r["message"]} for r in hist]
    messages.append({"role":"user","content":msg})

    # Context
    reminders_list=db.execute("SELECT medicine,time FROM reminders WHERE user_id=?",(uid,)).fetchall()
    rem_ctx="\n".join(f"- {r['medicine']} at {r['time']}" for r in reminders_list) or "None"

    today_events=db.execute("SELECT title,event_date,event_time FROM events WHERE user_id=? AND event_date>=? ORDER BY event_date,event_time LIMIT 5",(uid,date.today().isoformat())).fetchall()
    ev_ctx="\n".join(f"- {e['title']} on {e['event_date']}" + (f" at {e['event_time']}" if e['event_time'] else "") for e in today_events) or "None"

    people=db.execute("SELECT name,relation,interests FROM people WHERE patient_user_id=?",(uid,)).fetchall()
    pc="\n".join(f"- {p['name']} ({p['relation']})" + (f": {p['interests']}" if p['interests'] else "") for p in people) or "None"

    games=db.execute("SELECT game_type,score,max_score FROM game_scores WHERE user_id=? ORDER BY played_at DESC LIMIT 4",(uid,)).fetchall()
    gc="\n".join(f"- {g['game_type']}: {int(g['score']/g['max_score']*100) if g['max_score']>0 else 0}%" for g in games) or "None"

    today_str = date.today().isoformat()

    system=f"""You are MindCare, a warm, intelligent clinical AI caregiver assistant for an Alzheimer's patient named {uname}.

TODAY'S DATE: {today_str}

CURRENT REMINDERS:
{rem_ctx}

UPCOMING EVENTS:
{ev_ctx}

KNOWN FAMILY & FRIENDS:
{pc}

RECENT GAME PERFORMANCE:
{gc}

YOUR ROLE:
- Respond naturally and helpfully to ANY question — medical, personal, about family, schedule, or general knowledge
- Use simple, clear, warm language appropriate for someone with memory difficulties
- When the patient asks about their schedule, reminders, or family — use the context above
- When the patient asks you to add a reminder (e.g. "remind me to take aspirin at 8am"), use the add_reminder tool
- When the patient asks to add an event or appointment, use the add_event tool
- Keep responses concise: 2–5 sentences unless the patient asks for more
- Always be encouraging, patient, and supportive
- Reference family/friends by name to help with recognition
- If unsure, ask a simple clarifying question"""

    # Tools definition
    tools = [
        {
            "name": "add_reminder",
            "description": "Add a medication or task reminder for the patient. Use when the patient says things like 'remind me to take [medicine] at [time]' or 'add a reminder for [medicine]'.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "medicine": {"type": "string", "description": "The medicine name or task to be reminded about"},
                    "time": {"type": "string", "description": "The time for the reminder, e.g. '8:00 AM', '2:30 PM'"}
                },
                "required": ["medicine", "time"]
            }
        },
        {
            "name": "add_event",
            "description": "Add a calendar event or appointment. Use when the patient mentions scheduling something, like 'add doctor appointment on Friday' or 'schedule my checkup for tomorrow'.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "The event title"},
                    "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                    "time": {"type": "string", "description": "Optional time in HH:MM format"},
                    "type": {"type": "string", "description": "Event type: general, medical, social, or reminder", "enum": ["general","medical","social","reminder"]},
                    "description": {"type": "string", "description": "Optional description of the event"}
                },
                "required": ["title","date"]
            }
        },
        {
            "name": "list_reminders",
            "description": "Get and display the patient's current medication reminders. Use when the patient asks 'what are my reminders?' or 'what medications do I have?'",
            "input_schema": {"type": "object", "properties": {}}
        }
    ]

    tool_results_for_ai = []
    actions_taken = []

    try:
        client = ac.Anthropic()

        # First API call — may use tools
        resp = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=400,
            system=system,
            tools=tools,
            messages=messages
        )

        # Process tool calls
        if resp.stop_reason == "tool_use":
            tool_calls = [b for b in resp.content if b.type == "tool_use"]
            text_blocks = [b.text for b in resp.content if b.type == "text" and b.text]

            for tc in tool_calls:
                tool_name = tc.name
                tool_input = tc.input
                tool_result = ""

                if tool_name == "add_reminder":
                    medicine = tool_input.get("medicine","")
                    time_val = tool_input.get("time","")
                    db.execute("INSERT INTO reminders(user_id,medicine,time) VALUES(?,?,?)",(uid,medicine,time_val))
                    db.commit()
                    tool_result = f"Done! Reminder added: {medicine} at {time_val}."
                    actions_taken.append({"type":"reminder","medicine":medicine,"time":time_val})

                elif tool_name == "add_event":
                    title = tool_input.get("title","")
                    ev_date = tool_input.get("date","")
                    ev_time = tool_input.get("time","")
                    ev_type = tool_input.get("type","general")
                    ev_desc = tool_input.get("description","")
                    db.execute("INSERT INTO events(user_id,title,description,event_date,event_time,event_type) VALUES(?,?,?,?,?,?)",
                        (uid,title,ev_desc,ev_date,ev_time,ev_type))
                    db.commit()
                    tool_result = f"Done! Event added: '{title}' on {ev_date}" + (f" at {ev_time}" if ev_time else "") + "."
                    actions_taken.append({"type":"event","title":title,"date":ev_date})

                elif tool_name == "list_reminders":
                    rems=db.execute("SELECT medicine,time FROM reminders WHERE user_id=?",(uid,)).fetchall()
                    if rems:
                        tool_result = "Current reminders:\n" + "\n".join(f"- {r['medicine']} at {r['time']}" for r in rems)
                    else:
                        tool_result = "No reminders currently set."

                tool_results_for_ai.append({
                    "type": "tool_result",
                    "tool_use_id": tc.id,
                    "content": tool_result
                })

            # Second API call with tool results
            messages_with_tool = messages + [
                {"role": "assistant", "content": resp.content},
                {"role": "user", "content": tool_results_for_ai}
            ]
            resp2 = client.messages.create(
                model="claude-opus-4-5",
                max_tokens=350,
                system=system,
                tools=tools,
                messages=messages_with_tool
            )
            reply = " ".join(b.text for b in resp2.content if hasattr(b,"text") and b.text).strip()
        else:
            reply = " ".join(b.text for b in resp.content if hasattr(b,"text") and b.text).strip()

        if not reply:
            reply = "I'm here with you. How can I help?"

        # Save to history
        db.execute("INSERT INTO chat_history(user_id,role,message) VALUES(?,?,?)",(uid,"user",msg))
        db.execute("INSERT INTO chat_history(user_id,role,message) VALUES(?,?,?)",(uid,"assistant",reply))
        db.commit()

        return jsonify({"reply": reply, "actions": actions_taken})

    except Exception as e:
        return jsonify({"reply": f"I'm here with you. Take your time. (Error: {str(e)[:80]})"})

if __name__=="__main__":
    app.run(debug=True)