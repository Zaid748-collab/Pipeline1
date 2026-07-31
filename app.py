#hey
"""Harbour Health patient portal demo.

Run with: python app.py
Then open: http://0.0.0.0:8000
Demo sign-in: patient@example.com / demo1234

This project is a product prototype, not a production clinical system.
"""

from __future__ import annotations

import html
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "portal.db"
HOST, PORT = "0.0.0.0", 8000
SESSIONS: dict[str, int] = {}


def db() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def seed_database() -> None:
    with db() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY, email TEXT UNIQUE, password TEXT,
                name TEXT, initials TEXT, dob TEXT, nhs_number TEXT,
                phone TEXT, address TEXT, gp TEXT
            );
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY, patient_id INTEGER, day TEXT, time TEXT,
                clinician TEXT, specialty TEXT, location TEXT, status TEXT
            );
            CREATE TABLE IF NOT EXISTS medications (
                id INTEGER PRIMARY KEY, patient_id INTEGER, name TEXT,
                dosage TEXT, instructions TEXT, repeats_left INTEGER
            );
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY, patient_id INTEGER, title TEXT,
                tested_on TEXT, value TEXT, range_text TEXT, status TEXT
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY, patient_id INTEGER, sender TEXT,
                subject TEXT, body TEXT, sent_at TEXT, unread INTEGER
            );
            """
        )
        if not connection.execute("SELECT 1 FROM patients").fetchone():
            today = date.today()
            connection.execute(
                """INSERT INTO patients VALUES
                (1, 'patient@example.com', 'demo1234', 'Alex Morgan', 'AM',
                '14 March 1987', '943 476 5919', '07700 900123',
                '18 Willow Lane, Bristol, BS6 4QP', 'Dr Priya Shah')"""
            )
            connection.executemany(
                "INSERT INTO appointments VALUES (NULL,?,?,?,?,?,?,?)",
                [
                    (1, str(today + timedelta(days=3)), "10:30", "Dr Priya Shah",
                     "General practice", "Clifton Medical Centre", "Confirmed"),
                    (1, str(today + timedelta(days=18)), "14:15", "Dr Maya Chen",
                     "Cardiology", "Bristol Heart Institute", "Confirmed"),
                ],
            )
            connection.executemany(
                "INSERT INTO medications VALUES (NULL,?,?,?,?,?)",
                [
                    (1, "Atorvastatin", "20 mg", "Take one tablet each evening", 2),
                    (1, "Ramipril", "5 mg", "Take one capsule each morning", 1),
                ],
            )
            connection.executemany(
                "INSERT INTO results VALUES (NULL,?,?,?,?,?,?)",
                [
                    (1, "Full blood count", str(today - timedelta(days=8)),
                     "Within range", "See detailed report", "Normal"),
                    (1, "Total cholesterol", str(today - timedelta(days=8)),
                     "4.2 mmol/L", "Below 5.0 mmol/L", "Normal"),
                    (1, "Vitamin D", str(today - timedelta(days=34)),
                     "42 nmol/L", "50–175 nmol/L", "Review"),
                ],
            )
            connection.executemany(
                "INSERT INTO messages VALUES (NULL,?,?,?,?,?,?)",
                [
                    (1, "Dr Priya Shah", "Your recent blood results",
                     "Your results look reassuring overall. Please continue your current medication.",
                     (datetime.now() - timedelta(days=2)).isoformat(timespec="minutes"), 1),
                    (1, "Reception team", "Appointment confirmed",
                     "Your cardiology appointment has been confirmed. Details are in Appointments.",
                     (datetime.now() - timedelta(days=6)).isoformat(timespec="minutes"), 0),
                ],
            )


def esc(value: object) -> str:
    return html.escape(str(value))


CSS = """
:root{--ink:#18352f;--muted:#637773;--cream:#f4f3ed;--paper:#fffefa;--line:#dfe5df;
--green:#1d6558;--lime:#d9ef9f;--blue:#d9ecf0;--orange:#f3c782;--shadow:0 18px 55px #24443b14}
*{box-sizing:border-box}body{margin:0;background:var(--cream);color:var(--ink);font-family:Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif}
a{text-decoration:none;color:inherit}button,input,textarea,select{font:inherit}
.shell{display:grid;grid-template-columns:240px 1fr;min-height:100vh}.sidebar{padding:30px 20px;background:#183e36;color:#fff;display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.brand{font-family:Georgia,serif;font-size:25px;line-height:1}.brand small{display:block;font:600 10px Inter,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#b9d1c9;margin-top:7px}
.nav{display:grid;gap:6px;margin-top:52px}.nav a{padding:12px 14px;border-radius:12px;color:#c8d9d4;font-size:14px}.nav a:hover,.nav a.active{background:#ffffff14;color:#fff}
.nav span{display:inline-grid;place-items:center;width:26px;margin-right:9px}.sidebar-foot{margin-top:auto;border-top:1px solid #ffffff20;padding-top:20px;font-size:12px;color:#b9d1c9}
.content{padding:36px 4vw 60px;max-width:1400px;width:100%;margin:auto}.topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:36px}
.eyebrow{text-transform:uppercase;letter-spacing:.15em;font-size:11px;font-weight:800;color:var(--green)}h1{font:400 clamp(34px,5vw,58px)/1.02 Georgia,serif;margin:8px 0}h2{font:400 25px Georgia,serif;margin:0 0 18px}
.avatar{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:var(--lime);font-weight:800}.grid{display:grid;grid-template-columns:1.45fr .8fr;gap:22px}.stack{display:grid;gap:22px}.card{background:var(--paper);border:1px solid var(--line);border-radius:22px;padding:24px;box-shadow:var(--shadow)}
.hero{background:var(--green);color:white;min-height:260px;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;position:relative}.hero:after{content:"";position:absolute;width:240px;height:240px;border:45px solid #ffffff12;border-radius:50%;right:-70px;top:-70px}
.hero h2{font-size:34px;max-width:500px;margin:0}.hero p{color:#cbe0da;max-width:540px}.hero-actions,.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.button{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:11px;background:var(--lime);color:var(--ink);padding:11px 16px;font-weight:750;cursor:pointer}.button.secondary{background:transparent;color:inherit;border:1px solid #ffffff45}.button.dark{background:var(--green);color:#fff}.metric{font:400 38px Georgia,serif}.label{font-size:12px;color:var(--muted)}
.list{display:grid}.item{display:grid;grid-template-columns:58px 1fr auto;align-items:center;gap:14px;padding:16px 0;border-top:1px solid var(--line)}.item:first-child{border-top:0}.datebox{text-align:center;background:var(--blue);border-radius:12px;padding:8px 4px}.datebox b{display:block;font-size:20px}.datebox small{text-transform:uppercase;font-size:9px;font-weight:800}.item h3{font-size:15px;margin:0 0 5px}.item p{font-size:12px;color:var(--muted);margin:0}.pill{font-size:11px;font-weight:750;padding:6px 9px;border-radius:99px;background:#e4f1e6;color:#376442}.pill.review{background:#fff0d4;color:#8d5a13}.quick{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.quick a{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:17px;font-size:13px;font-weight:750}.quick b{display:block;font-size:23px;margin-bottom:12px}
.notice{padding:13px 16px;border-radius:12px;background:#e6f3e8;color:#315d3d;font-size:13px;margin-bottom:20px}.empty{padding:36px;text-align:center;color:var(--muted)}
.form{display:grid;gap:14px}.form label{font-size:12px;font-weight:750;color:var(--muted)}.form input,.form textarea,.form select{display:block;width:100%;margin-top:6px;border:1px solid #cbd6cf;border-radius:11px;background:white;padding:11px 12px;color:var(--ink)}.form textarea{min-height:110px;resize:vertical}.split{display:grid;grid-template-columns:1fr 1fr;gap:14px}.page-head{display:flex;justify-content:space-between;align-items:end;margin-bottom:26px}
.login{min-height:100vh;display:grid;grid-template-columns:1.1fr .9fr}.login-art{background:#183e36;color:#fff;padding:7vw;display:flex;flex-direction:column;justify-content:space-between;position:relative;overflow:hidden}.login-art:after{content:"";position:absolute;width:440px;height:440px;border:80px solid #d9ef9f18;border-radius:50%;right:-150px;bottom:-120px}.login-art h1{font-size:64px;max-width:560px}.login-art p{max-width:490px;color:#c3d9d2}.login-panel{display:grid;place-items:center;padding:40px}.login-box{width:min(410px,100%)}.login-box h2{font-size:38px}.demo{background:var(--blue);padding:13px;border-radius:11px;font-size:12px;margin:20px 0}.error{background:#fce4df;color:#8e382d;padding:12px;border-radius:10px;font-size:13px}
.mobile-nav{display:none}
@media(max-width:850px){.shell{display:block}.sidebar{display:none}.content{padding:26px 18px 90px}.grid{grid-template-columns:1fr}.quick{grid-template-columns:1fr}.mobile-nav{position:fixed;display:flex;z-index:5;bottom:0;left:0;right:0;background:#183e36;color:#fff;justify-content:space-around;padding:10px}.mobile-nav a{font-size:11px;text-align:center}.login{grid-template-columns:1fr}.login-art{display:none}.item{grid-template-columns:52px 1fr}.item>.pill{display:none}.split{grid-template-columns:1fr}.page-head{align-items:start;flex-direction:column;gap:12px}}
"""


def layout(patient: sqlite3.Row, active: str, body: str, notice: str = "") -> str:
    links = [
        ("dashboard", "⌂", "Overview"), ("appointments", "◷", "Appointments"),
        ("messages", "✉", "Messages"), ("medications", "✚", "Medications"),
        ("results", "⌁", "Test results"), ("profile", "○", "My details"),
    ]
    nav = "".join(
        f'<a class="{"active" if active == key else ""}" href="/{key}"><span>{icon}</span>{label}</a>'
        for key, icon, label in links
    )
    mobile = "".join(
        f'<a href="/{k}"><b>{i}</b><br>{l}</a>' for k, i, l in links[:5])
    notice_html = f'<div class="notice">{esc(notice)}</div>' if notice else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Harbour Health · {esc(active.title())}</title><style>{CSS}</style></head>
    <body><div class="shell"><aside class="sidebar"><a class="brand" href="/dashboard">
    Harbour Health<small>Patient portal</small></a><nav class="nav">{nav}</nav>
    <div class="sidebar-foot">Need urgent help?<br><b>Call 111</b> or 999 in an emergency.<br><br>
    <a href="/logout">Sign out →</a></div></aside><main class="content">
    <header class="topbar"><div class="eyebrow">Your care, in one place</div>
    <div class="row"><span class="label">{esc(patient["name"])}</span><div class="avatar">{esc(patient["initials"])}</div></div></header>
    {notice_html}{body}</main></div><nav class="mobile-nav">{mobile}</nav></body></html>"""


def login_page(error: str = "") -> str:
    err = f'<div class="error">{esc(error)}</div>' if error else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>Harbour Health</title>
    <style>{CSS}</style></head><body><div class="login"><section class="login-art">
    <a class="brand">Harbour Health<small>Patient portal</small></a>
    <div><div class="eyebrow" style="color:#d9ef9f">Care, made clearer</div>
    <h1>Your health, always within reach.</h1><p>Appointments, results, prescriptions and conversations with your care team—securely organised in one calm place.</p></div>
    <small>Prototype portal · Do not use for real patient data</small></section>
    <section class="login-panel"><div class="login-box"><div class="eyebrow">Welcome back</div>
    <h2>Sign in to your care.</h2><p class="label">Use the demo details below to explore the portal.</p>
    <div class="demo"><b>Demo account</b><br>patient@example.com &nbsp;·&nbsp; demo1234</div>{err}
    <form class="form" method="post" action="/login"><label>Email address<input name="email" type="email" value="patient@example.com" required></label>
    <label>Password<input name="password" type="password" value="demo1234" required></label>
    <button class="button dark" type="submit">Sign in securely</button></form>
    <p class="label" style="margin-top:20px">This is a demo. Authentication and privacy controls are simplified.</p>
    </div></section></div></body></html>"""


def dashboard(patient: sqlite3.Row, connection: sqlite3.Connection) -> str:
    appts = connection.execute(
        "SELECT * FROM appointments WHERE patient_id=? ORDER BY day LIMIT 2", (
            patient["id"],)
    ).fetchall()
    unread = connection.execute(
        "SELECT COUNT(*) n FROM messages WHERE patient_id=? AND unread=1", (
            patient["id"],)
    ).fetchone()["n"]
    meds = connection.execute(
        "SELECT COUNT(*) n FROM medications WHERE patient_id=?", (
            patient["id"],)
    ).fetchone()["n"]
    appt_rows = "".join(appointment_item(a) for a in appts)
    body = f"""<section class="grid"><div class="stack"><article class="card hero">
    <div><div class="eyebrow" style="color:var(--lime)">Good morning, {esc(patient["name"].split()[0])}</div>
    <h2>Everything you need for your next step in care.</h2>
    <p>Your records are up to date. You have {len(appts)} upcoming appointments and {unread} unread message.</p></div>
    <div class="hero-actions"><a class="button" href="/appointments">View appointments</a>
    <a class="button secondary" href="/messages">Message your care team</a></div></article>
    <div class="quick"><a href="/results"><b>⌁</b>View test results</a><a href="/medications"><b>✚</b>Manage medication</a><a href="/appointments"><b>＋</b>Book an appointment</a></div>
    <article class="card"><div class="row" style="justify-content:space-between"><h2>Coming up</h2><a class="label" href="/appointments">View all →</a></div><div class="list">{appt_rows}</div></article>
    </div><aside class="stack"><article class="card"><div class="eyebrow">Health snapshot</div><h2 style="margin-top:8px">You’re all caught up.</h2>
    <p class="label">Your latest results have been reviewed by your GP.</p><hr style="border:0;border-top:1px solid var(--line);margin:20px 0">
    <div class="row" style="justify-content:space-between"><div><div class="metric">{meds}</div><div class="label">Active medications</div></div>
    <div><div class="metric">{unread}</div><div class="label">Unread message</div></div></div></article>
    <article class="card" style="background:var(--orange)"><div class="eyebrow">Wellbeing note</div><h2 style="margin-top:8px">Small steps count.</h2>
    <p style="font-size:13px">A brisk 20-minute walk can support heart health and help you reset.</p></article></aside></section>"""
    return body


def appointment_item(a: sqlite3.Row) -> str:
    d = date.fromisoformat(a["day"])
    return f"""<div class="item"><div class="datebox"><small>{d.strftime("%b")}</small><b>{d.day}</b></div>
    <div><h3>{esc(a["specialty"])} · {esc(a["clinician"])}</h3><p>{esc(a["time"])} · {esc(a["location"])}</p></div>
    <span class="pill">{esc(a["status"])}</span></div>"""


class PortalHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        print(f"[portal] {fmt % args}")

    def send_html(self, content: str, status: int = 200, headers: dict | None = None) -> None:
        payload = content.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self' 'unsafe-inline'")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def redirect(self, path: str, cookie: str | None = None) -> None:
        headers = {"Location": path}
        if cookie:
            headers["Set-Cookie"] = cookie
        self.send_html("", 303, headers)

    def form(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", 0))
        parsed = parse_qs(self.rfile.read(length).decode())
        return {key: values[0].strip() for key, values in parsed.items()}

    def patient(self) -> sqlite3.Row | None:
        jar = cookies.SimpleCookie(self.headers.get("Cookie"))
        token = jar.get("portal_session")
        patient_id = SESSIONS.get(token.value) if token else None
        return db().execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        # Public ALB health-check endpoint. No login/session is required.
        if path == "/health.html":
            self.send_html("healthy", 200)
            return

        if path in ("/", "/login"):
            self.send_html(login_page())
            return
        if path == "/logout":
            jar = cookies.SimpleCookie(self.headers.get("Cookie"))
            if jar.get("portal_session"):
                SESSIONS.pop(jar["portal_session"].value, None)
            self.redirect(
                "/", "portal_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
            return
        patient = self.patient()
        if not patient:
            self.redirect("/")
            return
        notice = parse_qs(urlparse(self.path).query).get("notice", [""])[0]
        with db() as connection:
            if path == "/dashboard":
                content = dashboard(patient, connection)
                self.send_html(layout(patient, "dashboard", content, notice))
            elif path == "/appointments":
                rows = connection.execute(
                    "SELECT * FROM appointments WHERE patient_id=? ORDER BY day", (patient["id"],)).fetchall()
                items = "".join(appointment_item(
                    row) for row in rows) or '<div class="empty">No appointments booked.</div>'
                content = f"""<div class="page-head"><div><div class="eyebrow">Your schedule</div><h1>Appointments</h1></div></div>
                <section class="grid"><article class="card"><h2>Upcoming appointments</h2><div class="list">{items}</div></article>
                <article class="card"><h2>Request an appointment</h2><form class="form" method="post" action="/appointments">
                <label>Type of appointment<select name="specialty"><option>General practice</option><option>Medication review</option><option>Annual health check</option></select></label>
                <label>Preferred date<input type="date" name="day" min="{date.today()}" required></label>
                <label>Preferred time<select name="time"><option>09:00</option><option>11:30</option><option>14:00</option><option>16:30</option></select></label>
                <button class="button dark">Request appointment</button></form></article></section>"""
                self.send_html(
                    layout(patient, "appointments", content, notice))
            elif path == "/messages":
                rows = connection.execute(
                    "SELECT * FROM messages WHERE patient_id=? ORDER BY sent_at DESC", (patient["id"],)).fetchall()
                items = "".join(
                    f'<div class="item" style="grid-template-columns:1fr auto"><div><h3>{esc(r["subject"])}</h3><p>{esc(r["sender"])} · {esc(r["body"])}</p></div><span class="pill">{"New" if r["unread"] else "Read"}</span></div>' for r in rows)
                connection.execute(
                    "UPDATE messages SET unread=0 WHERE patient_id=?", (patient["id"],))
                content = f"""<div class="page-head"><div><div class="eyebrow">Care conversations</div><h1>Messages</h1></div></div>
                <section class="grid"><article class="card"><h2>Inbox</h2><div class="list">{items}</div></article>
                <article class="card"><h2>New message</h2><form class="form" method="post" action="/messages">
                <label>Subject<input name="subject" required placeholder="How can we help?"></label>
                <label>Message<textarea name="body" required placeholder="Please do not use messages for urgent concerns."></textarea></label>
                <button class="button dark">Send message</button></form></article></section>"""
                self.send_html(layout(patient, "messages", content, notice))
            elif path == "/medications":
                rows = connection.execute(
                    "SELECT * FROM medications WHERE patient_id=?", (patient["id"],)).fetchall()
                items = "".join(
                    f'<div class="item" style="grid-template-columns:1fr auto"><div><h3>{esc(r["name"])} · {esc(r["dosage"])}</h3><p>{esc(r["instructions"])} · {r["repeats_left"]} repeats left</p></div><form method="post" action="/repeat"><input type="hidden" name="id" value="{r["id"]}"><button class="button dark">Request repeat</button></form></div>' for r in rows)
                content = f'<div class="page-head"><div><div class="eyebrow">Prescriptions</div><h1>Medications</h1></div></div><article class="card"><h2>Current medication</h2><div class="list">{items}</div></article>'
                self.send_html(layout(patient, "medications", content, notice))
            elif path == "/results":
                rows = connection.execute(
                    "SELECT * FROM results WHERE patient_id=? ORDER BY tested_on DESC", (patient["id"],)).fetchall()
                items = "".join(
                    f'<div class="item" style="grid-template-columns:1fr auto"><div><h3>{esc(r["title"])}</h3><p>{esc(r["value"])} · Reference: {esc(r["range_text"])} · {esc(r["tested_on"])}</p></div><span class="pill {"review" if r["status"] == "Review" else ""}">{esc(r["status"])}</span></div>' for r in rows)
                content = f'<div class="page-head"><div><div class="eyebrow">Clinical records</div><h1>Test results</h1></div></div><article class="card"><h2>Recent results</h2><p class="label">Your clinician will contact you if any action is needed.</p><div class="list">{items}</div></article>'
                self.send_html(layout(patient, "results", content, notice))
            elif path == "/profile":
                content = f"""<div class="page-head"><div><div class="eyebrow">Personal record</div><h1>My details</h1></div></div>
                <section class="grid"><article class="card"><h2>Personal information</h2><form class="form" method="post" action="/profile">
                <div class="split"><label>Full name<input name="name" value="{esc(patient["name"])}" required></label><label>Date of birth<input value="{esc(patient["dob"])}" disabled></label></div>
                <label>Phone number<input name="phone" value="{esc(patient["phone"])}" required></label><label>Address<textarea name="address" required>{esc(patient["address"])}</textarea></label>
                <button class="button dark">Save changes</button></form></article><article class="card"><h2>Care details</h2>
                <p class="label">NHS number</p><p>{esc(patient["nhs_number"])}</p><p class="label">Registered GP</p><p>{esc(patient["gp"])}</p>
                <p class="label">Email</p><p>{esc(patient["email"])}</p></article></section>"""
                self.send_html(layout(patient, "profile", content, notice))
            else:
                self.send_html(layout(
                    patient, "dashboard", '<div class="card"><h1>Page not found</h1></div>'), 404)

    def do_POST(self) -> None:
        path, data = urlparse(self.path).path, self.form()
        if path == "/login":
            patient = db().execute("SELECT * FROM patients WHERE email=? AND password=?",
                                   (data.get("email"), data.get("password"))).fetchone()
            if not patient:
                self.send_html(login_page(
                    "Those details don’t match the demo account."), 401)
                return
            token = secrets.token_urlsafe(32)
            SESSIONS[token] = patient["id"]
            self.redirect(
                "/dashboard", f"portal_session={token}; Path=/; HttpOnly; SameSite=Lax")
            return
        patient = self.patient()
        if not patient:
            self.redirect("/")
            return
        with db() as connection:
            if path == "/appointments":
                connection.execute("INSERT INTO appointments VALUES (NULL,?,?,?,?,?,?,?)",
                                   (patient["id"], data["day"], data["time"], "To be assigned", data["specialty"], "Your registered practice", "Requested"))
                self.redirect(
                    "/appointments?notice=Your+appointment+request+has+been+sent.")
            elif path == "/messages":
                connection.execute("INSERT INTO messages VALUES (NULL,?,?,?,?,?,?)",
                                   (patient["id"], "You", data["subject"], data["body"], datetime.now().isoformat(timespec="minutes"), 0))
                self.redirect("/messages?notice=Your+message+has+been+sent.")
            elif path == "/repeat":
                med = connection.execute("SELECT name FROM medications WHERE id=? AND patient_id=?", (data.get(
                    "id"), patient["id"])).fetchone()
                self.redirect("/medications?notice=" + (
                    "Repeat+request+sent+to+your+pharmacy." if med else "Medication+not+found."))
            elif path == "/profile":
                connection.execute("UPDATE patients SET name=?, phone=?, address=? WHERE id=?",
                                   (data["name"], data["phone"], data["address"], patient["id"]))
                self.redirect(
                    "/profile?notice=Your+details+have+been+updated.")
            else:
                self.send_html("Not found", 404)


if __name__ == "__main__":
    seed_database()
    server = ThreadingHTTPServer((HOST, PORT), PortalHandler)
    print(f"Harbour Health is running at http://{HOST}:{PORT}")
    print("Demo login: patient@example.com / demo1234")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPortal stopped.")
#hey