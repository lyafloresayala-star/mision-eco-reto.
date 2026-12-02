from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from pathlib import Path
from functools import wraps

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "eco_reto.db")))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "clave-de-demostracion-cambiar-en-render")

RETOS_INICIALES = [
    ("Ahorra agua", "Cierra la llave mientras te cepillas los dientes.", "Agua", 10),
    ("Separa tus residuos", "Clasifica papel, plástico, vidrio y residuos orgánicos.", "Reciclaje", 15),
    ("Usa una botella reutilizable", "Evita comprar botellas desechables durante el día.", "Residuos", 10),
    ("Apaga las luces", "Apaga las luces y aparatos que no estés utilizando.", "Energía", 10),
    ("Cuida una planta", "Riega una planta y revisa que tenga lo necesario para crecer.", "Naturaleza", 15),
    ("Camina o usa bicicleta", "Si el trayecto es seguro y adecuado, evita usar automóvil.", "Transporte", 20),
    ("Reutiliza una bolsa", "Lleva una bolsa reutilizable cuando vayas de compras.", "Residuos", 10),
    ("Limpia un espacio verde", "Recoge residuos de un área segura y deposítalos correctamente.", "Comunidad", 20),
    ("Reduce el papel", "Utiliza ambas caras de las hojas cuando sea posible.", "Reciclaje", 10),
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS challenges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            points INTEGER NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            challenge_id INTEGER NOT NULL,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, challenge_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(challenge_id) REFERENCES challenges(id) ON DELETE CASCADE
        )""")
        count = db.execute("SELECT COUNT(*) AS n FROM challenges").fetchone()["n"]
        if count == 0:
            db.executemany(
                "INSERT INTO challenges (title, description, category, points) VALUES (?, ?, ?, ?)",
                RETOS_INICIALES
            )

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_user():
    if "user_id" in session:
        with get_db() as db:
            user = db.execute("SELECT id, name, email FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        return {"current_user": user}
    return {"current_user": None}

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/registro", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Completa todos los campos. La contraseña debe tener al menos 6 caracteres.", "danger")
            return render_template("register.html")
        try:
            with get_db() as db:
                cur = db.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password))
                )
                user_id = cur.lastrowid
            session.clear()
            session["user_id"] = user_id
            flash("¡Tu cuenta fue creada! Ya puedes comenzar tus retos.", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("Ese correo ya está registrado. Inicia sesión o utiliza otro correo.", "warning")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Correo o contraseña incorrectos.", "danger")
    return render_template("login.html")

@app.route("/salir")
def logout():
    session.clear()
    flash("Has cerrado sesión.", "success")
    return redirect(url_for("login"))

@app.route("/inicio")
@login_required
def dashboard():
    uid = session["user_id"]
    with get_db() as db:
        stats = db.execute("""
            SELECT COUNT(c.id) AS completed_count, COALESCE(SUM(ch.points), 0) AS total_points
            FROM completions c JOIN challenges ch ON ch.id = c.challenge_id
            WHERE c.user_id = ?
        """, (uid,)).fetchone()
        total = db.execute("SELECT COUNT(*) AS n FROM challenges").fetchone()["n"]
        challenges = db.execute("""
            SELECT ch.*, CASE WHEN c.id IS NULL THEN 0 ELSE 1 END AS completed
            FROM challenges ch
            LEFT JOIN completions c ON c.challenge_id = ch.id AND c.user_id = ?
            ORDER BY ch.id
        """, (uid,)).fetchall()
        history = db.execute("""
            SELECT ch.title, ch.points, c.completed_at
            FROM completions c JOIN challenges ch ON ch.id = c.challenge_id
            WHERE c.user_id = ? ORDER BY c.completed_at DESC LIMIT 5
        """, (uid,)).fetchall()
    points = stats["total_points"]
    level = points // 50 + 1
    progress = points % 50
    return render_template(
        "dashboard.html", challenges=challenges, stats=stats, total=total,
        history=history, level=level, progress=progress
    )

@app.route("/completar/<int:challenge_id>", methods=["POST"])
@login_required
def complete_challenge(challenge_id):
    uid = session["user_id"]
    with get_db() as db:
        challenge = db.execute("SELECT id FROM challenges WHERE id = ?", (challenge_id,)).fetchone()
        if not challenge:
            flash("Ese reto no existe.", "danger")
            return redirect(url_for("dashboard"))
        try:
            db.execute("INSERT INTO completions (user_id, challenge_id) VALUES (?, ?)", (uid, challenge_id))
            flash("¡Reto completado! Tus puntos se agregaron a tu cuenta.", "success")
        except sqlite3.IntegrityError:
            flash("Ya habías completado este reto. ¡Elige otro!", "info")
    return redirect(url_for("dashboard"))

init_db()  # También se ejecuta al importar la app con Gunicorn en Render.

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
