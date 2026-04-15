from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import psutil
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        password TEXT,
        role TEXT
    )''')

    # Deployments table
    c.execute('''CREATE TABLE IF NOT EXISTS deployments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        app_name TEXT,
        status TEXT,
        time TEXT
    )''')

    # Default users
    c.execute("INSERT OR IGNORE INTO users VALUES (1,'admin','admin','admin')")
    c.execute("INSERT OR IGNORE INTO users VALUES (2,'user','user','user')")

    conn.commit()
    conn.close()

init_db()

# ---------------- ROUTES ----------------

# Login Page
@app.route('/')
def home():
    return render_template('login.html')


# Login Logic
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()

    if user:
        session['user'] = user[1]
        session['role'] = user[3]
        return redirect('/dashboard')

    return "Invalid Login ❌"


# Dashboard
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/')

    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent

    role = session.get('role')

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM deployments ORDER BY id DESC")
    deployments = c.fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        cpu=cpu,
        ram=ram,
        disk=disk,
        role=role,
        deployments=deployments
    )


# ---------------- METRICS ----------------
@app.route('/metrics')
def metrics():
    return jsonify({
        "cpu": psutil.cpu_percent(),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage('/').percent
    })


# ---------------- DEPLOY ROUTES ----------------

# Deploy Nginx
@app.route('/deploy-nginx', methods=['POST'])
def deploy_nginx():
    if session.get('role') != 'admin':
        return "Access Denied ❌"

    # Run Nginx container
    os.system("docker run -d -p 8080:80 nginx")

    # Save deployment
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("INSERT INTO deployments (app_name, status, time) VALUES (?, ?, ?)",
              ("Nginx App", "Running", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

    return redirect('/dashboard')


# Deploy Student App (NEW)
@app.route('/deploy-student', methods=['POST'])
def deploy_student():
    if session.get('role') != 'admin':
        return "Access Denied ❌"

    # Run Student App container
    os.system("docker run -d -p 8001:5000 ritesh881/student-portal")

    # Save deployment
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("INSERT INTO deployments (app_name, status, time) VALUES (?, ?, ?)",
              ("Student App", "Running", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

    return redirect('/dashboard')


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8000, debug=True)