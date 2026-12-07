from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "YOUR_MYSQL_PASSWORD",
    "database": "restaurant_booking"
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if session.get("role") not in roles:
                flash("You do not have permission to access that page.")
                return redirect(url_for("index"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, password = (request.form.get(k, "").strip() for k in ("name", "email", "password"))
        if not all((name, email, password)):
            flash("Please complete all fields.")
            return redirect(url_for("register"))
        db = get_db()
        cur = db.cursor()
        try:
            cur.execute("INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,'customer')",
                        (name, email, generate_password_hash(password)))
            db.commit()
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
        except Error:
            db.rollback()
            flash("That email may already be registered.")
        finally:
            cur.close()
            db.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email, password = request.form.get("email", "").strip(), request.form.get("password", "")
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close()
        db.close()
        if user and check_password_hash(user["password_hash"], password):
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    if session["role"] == "admin":
        return redirect(url_for("admin"))
    if session["role"] == "staff":
        return redirect(url_for("staff"))
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("""SELECT b.*, t.table_number FROM bookings b JOIN restaurant_tables t
                   ON b.table_id=t.id WHERE b.user_id=%s ORDER BY b.booking_date DESC,b.booking_time DESC""",
                (session["user_id"],))
    bookings = cur.fetchall()
    cur.close()
    db.close()
    return render_template("dashboard.html", bookings=bookings)

@app.route("/book", methods=["GET", "POST"])
@login_required
@role_required("customer")
def book():
    if request.method == "POST":
        date, time = request.form.get("booking_date"), request.form.get("booking_time")
        guests = request.form.get("guests", type=int)
        table_id = request.form.get("table_id", type=int)
        if not date or not time or not guests or not table_id or guests < 1:
            flash("Enter valid booking details.")
            return redirect(url_for("book"))
        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT capacity FROM restaurant_tables WHERE id=%s AND is_active=1", (table_id,))
        table = cur.fetchone()
        if not table or guests > table[0]:
            flash("Selected table cannot accommodate that number of guests.")
        else:
            cur.execute("""SELECT COUNT(*) FROM bookings WHERE table_id=%s AND booking_date=%s
                           AND booking_time=%s AND status='Confirmed'""", (table_id, date, time))
            if cur.fetchone()[0]:
                flash("This table is already reserved for that date and time.")
            else:
                cur.execute("""INSERT INTO bookings(user_id,table_id,booking_date,booking_time,guests,status)
                               VALUES(%s,%s,%s,%s,%s,'Confirmed')""",
                            (session["user_id"], table_id, date, time, guests))
                db.commit()
                flash("Booking confirmed successfully.")
                cur.close()
                db.close()
                return redirect(url_for("dashboard"))
        db.rollback()
        cur.close()
        db.close()
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM restaurant_tables WHERE is_active=1 ORDER BY table_number")
    tables = cur.fetchall()
    cur.close()
    db.close()
    return render_template("book.html", tables=tables)

@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    db = get_db()
    cur = db.cursor()
    if session["role"] == "customer":
        cur.execute("""UPDATE bookings SET status='Cancelled' WHERE id=%s AND user_id=%s
                       AND status='Confirmed'""", (booking_id, session["user_id"]))
    else:
        cur.execute("UPDATE bookings SET status='Cancelled' WHERE id=%s AND status='Confirmed'", (booking_id,))
    db.commit()
    cur.close()
    db.close()
    flash("Booking status updated.")
    return redirect(request.referrer or url_for("dashboard"))

@app.route("/staff")
@login_required
@role_required("staff", "admin")
def staff():
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("""SELECT b.*,u.name AS customer,t.table_number FROM bookings b
                   JOIN users u ON b.user_id=u.id JOIN restaurant_tables t ON b.table_id=t.id
                   ORDER BY b.booking_date DESC,b.booking_time DESC""")
    bookings = cur.fetchall()
    cur.close()
    db.close()
    return render_template("staff.html", bookings=bookings)

@app.route("/admin", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin():
    db = get_db()
    cur = db.cursor(dictionary=True)
    if request.method == "POST":
        number = request.form.get("table_number", "").strip()
        capacity = request.form.get("capacity", type=int)
        if number and capacity and capacity > 0:
            try:
                cur.execute("INSERT INTO restaurant_tables(table_number,capacity) VALUES(%s,%s)", (number, capacity))
                db.commit()
                flash("Table added.")
            except Error:
                db.rollback()
                flash("Could not add table. Check that the table number is unique.")
    cur.execute("SELECT * FROM restaurant_tables ORDER BY table_number")
    tables = cur.fetchall()
    cur.execute("SELECT COUNT(*) AS total FROM bookings")
    total = cur.fetchone()["total"]
    cur.close()
    db.close()
    return render_template("admin.html", tables=tables, total=total)

if __name__ == "__main__":
    app.run(debug=True)
