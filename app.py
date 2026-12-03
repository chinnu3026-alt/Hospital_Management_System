import os
import re
from datetime import date, datetime, time, timedelta
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash

from database import get_connection, initialize_database

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "healthcare_hospital_mgmt_secret_2026")

ALLOWED_GENDERS = {"Male", "Female", "Other"}
ALLOWED_BLOOD_GROUPS = {"Unknown", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}
ALLOWED_STATUSES = {"Scheduled", "Confirmed", "Completed", "Cancelled"}

PHONE_PATTERN = re.compile(r"^[+]?[\d\s\-()]{7,20}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def login_required(view_func):
    """Redirect unauthenticated visitors to the login page."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please sign in to access the Hospital Management System.", "error")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


def _format_time_24(value):
    """Normalize MySQL TIME (timedelta/time/str) to HH:MM for HTML time inputs."""
    if value is None:
        return ""
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = (total_seconds // 3600) % 24
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"
    if isinstance(value, time):
        return value.strftime("%H:%M")
    text = str(value).strip()
    parts = text.split(":")
    if len(parts) >= 2:
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    return text


def _format_time_display(value):
    """Format MySQL TIME to 12-hour readable string like 02:30 PM."""
    hhmm = _format_time_24(value)
    if not hhmm:
        return ""
    try:
        dt = datetime.strptime(hhmm, "%H:%M")
        return dt.strftime("%I:%M %p")
    except ValueError:
        return hhmm


def _format_date_iso(value):
    """Normalize MySQL DATE to YYYY-MM-DD."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value)


def _validate_phone(phone):
    if not phone or not PHONE_PATTERN.match(phone):
        return False
    digits = re.sub(r"\D", "", phone)
    return 7 <= len(digits) <= 15


def _validate_patient_form(form):
    errors = []
    name = form.get("name", "").strip()
    age_raw = form.get("age", "").strip()
    gender = form.get("gender", "").strip()
    phone = form.get("phone", "").strip()
    address = form.get("address", "").strip()
    disease = form.get("disease", "").strip()
    blood_group = form.get("blood_group", "Unknown").strip() or "Unknown"

    if len(name) < 2 or len(name) > 100:
        errors.append("Patient name must be between 2 and 100 characters.")

    age = None
    try:
        age = int(age_raw)
        if age < 0 or age > 120:
            errors.append("Patient age must be between 0 and 120.")
    except ValueError:
        errors.append("Patient age must be a valid whole number.")

    if gender not in ALLOWED_GENDERS:
        errors.append("Please select a valid gender.")

    if not _validate_phone(phone):
        errors.append("Please enter a valid phone number (7 to 15 digits).")

    if len(address) < 3 or len(address) > 255:
        errors.append("Address must be between 3 and 255 characters.")

    if len(disease) < 2 or len(disease) > 150:
        errors.append("Diagnosis / disease must be between 2 and 150 characters.")

    if blood_group not in ALLOWED_BLOOD_GROUPS:
        errors.append("Please select a valid blood group.")

    cleaned = {
        "name": name,
        "age": age if age is not None else age_raw,
        "gender": gender,
        "phone": phone,
        "address": address,
        "disease": disease,
        "blood_group": blood_group,
    }
    return cleaned, errors


def _validate_doctor_form(form):
    errors = []
    name = form.get("name", "").strip()
    specialization = form.get("specialization", "").strip()
    phone = form.get("phone", "").strip()
    email = form.get("email", "").strip()
    salary_raw = form.get("salary", "").strip()
    availability = form.get("availability", "").strip() or "Mon - Sat (9:00 AM - 5:00 PM)"

    if len(name) < 2 or len(name) > 100:
        errors.append("Doctor name must be between 2 and 100 characters.")

    if len(specialization) < 2 or len(specialization) > 100:
        errors.append("Specialization must be between 2 and 100 characters.")

    if not _validate_phone(phone):
        errors.append("Please enter a valid phone number (7 to 15 digits).")

    if email and (len(email) > 120 or not EMAIL_PATTERN.match(email)):
        errors.append("Please enter a valid email address.")

    salary = None
    try:
        salary = round(float(salary_raw), 2)
        if salary < 0 or salary > 10000000:
            errors.append("Salary must be between 0 and 10,000,000.")
    except ValueError:
        errors.append("Salary must be a valid numeric amount.")

    if len(availability) > 100:
        errors.append("Availability text must be 100 characters or fewer.")

    cleaned = {
        "name": name,
        "specialization": specialization,
        "phone": phone,
        "email": email,
        "salary": salary if salary is not None else salary_raw,
        "availability": availability,
    }
    return cleaned, errors


def _validate_appointment_form(form, allow_past_date=False):
    errors = []
    patient_id_raw = form.get("patient_id", "").strip()
    doctor_id_raw = form.get("doctor_id", "").strip()
    date_raw = form.get("appointment_date", "").strip()
    time_raw = form.get("appointment_time", "").strip()
    reason = form.get("reason", "").strip()
    status = form.get("status", "Scheduled").strip() or "Scheduled"

    patient_id = None
    doctor_id = None
    try:
        patient_id = int(patient_id_raw)
    except ValueError:
        errors.append("Please select a valid patient.")

    try:
        doctor_id = int(doctor_id_raw)
    except ValueError:
        errors.append("Please select a valid doctor.")

    parsed_date = None
    try:
        parsed_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
        if not allow_past_date and parsed_date < date.today():
            errors.append("Appointment date cannot be in the past.")
    except ValueError:
        errors.append("Please choose a valid appointment date.")

    parsed_time = None
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            parsed_time = datetime.strptime(time_raw, fmt).time()
            break
        except ValueError:
            continue
    if parsed_time is None:
        errors.append("Please choose a valid appointment time.")

    if len(reason) > 255:
        errors.append("Reason / notes must be 255 characters or fewer.")

    if status not in ALLOWED_STATUSES:
        errors.append("Please select a valid appointment status.")

    cleaned = {
        "patient_id": patient_id if patient_id is not None else patient_id_raw,
        "doctor_id": doctor_id if doctor_id is not None else doctor_id_raw,
        "appointment_date": parsed_date.isoformat() if parsed_date else date_raw,
        "appointment_time": parsed_time.strftime("%H:%M:%S") if parsed_time else time_raw,
        "reason": reason,
        "status": status,
    }
    return cleaned, errors


# ==================== AUTHENTICATION ====================

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    username_value = ""
    if request.method == "POST":
        username_value = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username_value or not password:
            flash("Please enter both username and password.", "error")
            return render_template("login.html", username=username_value)

        con = None
        cursor = None
        try:
            con = get_connection()
            cursor = con.cursor(dictionary=True)
            cursor.execute(
                "SELECT user_id, username, password_hash, full_name, role FROM users WHERE username = %s",
                (username_value,),
            )
            user = cursor.fetchone()
        except Error as err:
            flash(f"Database connection error: {err}", "error")
            return render_template("login.html", username=username_value)
        finally:
            if cursor is not None:
                cursor.close()
            if con is not None and con.is_connected():
                con.close()

        if user and check_password_hash(user["password_hash"], password):
            session["logged_in"] = True
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password. Please try again.", "error")

    return render_template("login.html", username=username_value)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out securely.", "success")
    return redirect(url_for("login"))


# ==================== DASHBOARD ====================

@app.route("/")
@login_required
def dashboard():
    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS count FROM patients")
        total_patients = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM doctors")
        total_doctors = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM appointments")
        total_appointments = cursor.fetchone()["count"]

        cursor.execute(
            "SELECT COUNT(*) AS count FROM appointments WHERE status IN ('Scheduled', 'Confirmed')"
        )
        upcoming_appointments = cursor.fetchone()["count"]

        cursor.execute("SELECT COUNT(*) AS count FROM appointments WHERE status = 'Completed'")
        completed_appointments = cursor.fetchone()["count"]

        cursor.execute(
            """
            SELECT
                a.appointment_id,
                p.name AS patient_name,
                d.name AS doctor_name,
                d.specialization,
                a.appointment_date,
                a.appointment_time,
                a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            ORDER BY a.appointment_date DESC, a.appointment_time DESC, a.appointment_id DESC
            LIMIT 6
            """
        )
        recent_appointments = cursor.fetchall()
        for appt in recent_appointments:
            appt["date_str"] = _format_date_iso(appt["appointment_date"])
            appt["time_display"] = _format_time_display(appt["appointment_time"])

        cursor.execute(
            """
            SELECT patient_id, name, age, gender, disease
            FROM patients
            ORDER BY patient_id DESC
            LIMIT 5
            """
        )
        recent_patients = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                d.doctor_id,
                d.name,
                d.specialization,
                COUNT(a.appointment_id) AS appt_count
            FROM doctors d
            LEFT JOIN appointments a ON d.doctor_id = a.doctor_id
            GROUP BY d.doctor_id, d.name, d.specialization
            ORDER BY appt_count DESC, d.name ASC
            LIMIT 5
            """
        )
        top_doctors = cursor.fetchall()

        return render_template(
            "index.html",
            total_patients=total_patients,
            total_doctors=total_doctors,
            total_appointments=total_appointments,
            upcoming_appointments=upcoming_appointments,
            completed_appointments=completed_appointments,
            recent_appointments=recent_appointments,
            recent_patients=recent_patients,
            top_doctors=top_doctors,
        )
    except Error as err:
        flash(f"Unable to load dashboard data: {err}", "error")
        return render_template(
            "index.html",
            total_patients=0,
            total_doctors=0,
            total_appointments=0,
            upcoming_appointments=0,
            completed_appointments=0,
            recent_appointments=[],
            recent_patients=[],
            top_doctors=[],
        )
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()


# ==================== PATIENT MANAGEMENT ====================

def _fetch_patients(cursor, search="", gender_filter=""):
    query = "SELECT * FROM patients WHERE 1=1"
    params = []
    if search:
        like = f"%{search}%"
        query += " AND (name LIKE %s OR phone LIKE %s OR disease LIKE %s)"
        params.extend([like, like, like])
    if gender_filter in ALLOWED_GENDERS:
        query += " AND gender = %s"
        params.append(gender_filter)
    query += " ORDER BY patient_id DESC"
    cursor.execute(query, tuple(params))
    return cursor.fetchall()


@app.route("/patients", methods=["GET", "POST"])
@login_required
def patients():
    search = request.args.get("search", "").strip()
    gender_filter = request.args.get("gender", "").strip()
    form_data = {}

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor(dictionary=True)

        if request.method == "POST":
            cleaned, errors = _validate_patient_form(request.form)
            if errors:
                for msg in errors:
                    flash(msg, "error")
                form_data = cleaned
            else:
                cursor.execute(
                    """
                    INSERT INTO patients (name, age, gender, phone, address, disease, blood_group)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cleaned["name"],
                        cleaned["age"],
                        cleaned["gender"],
                        cleaned["phone"],
                        cleaned["address"],
                        cleaned["disease"],
                        cleaned["blood_group"],
                    ),
                )
                con.commit()
                flash(f"Patient '{cleaned['name']}' added successfully!", "success")
                return redirect(url_for("patients"))

        patient_list = _fetch_patients(cursor, search, gender_filter)
        return render_template(
            "patients.html",
            patients=patient_list,
            search=search,
            gender_filter=gender_filter,
            form_data=form_data,
        )
    except Error as err:
        flash(f"Database error: {err}", "error")
        return render_template(
            "patients.html",
            patients=[],
            search=search,
            gender_filter=gender_filter,
            form_data=form_data,
        )
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()


@app.route("/patients/edit/<int:patient_id>", methods=["POST"])
@login_required
def edit_patient(patient_id):
    cleaned, errors = _validate_patient_form(request.form)
    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("patients"))

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute(
            """
            UPDATE patients
            SET name = %s, age = %s, gender = %s, phone = %s,
                address = %s, disease = %s, blood_group = %s
            WHERE patient_id = %s
            """,
            (
                cleaned["name"],
                cleaned["age"],
                cleaned["gender"],
                cleaned["phone"],
                cleaned["address"],
                cleaned["disease"],
                cleaned["blood_group"],
                patient_id,
            ),
        )
        con.commit()
        if cursor.rowcount == 0:
            flash("Patient record not found.", "error")
        else:
            flash(f"Patient '{cleaned['name']}' updated successfully!", "success")
    except Error as err:
        flash(f"Unable to update patient: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("patients"))


@app.route("/patients/delete/<int:patient_id>", methods=["POST"])
@login_required
def delete_patient(patient_id):
    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute("DELETE FROM patients WHERE patient_id = %s", (patient_id,))
        con.commit()
        if cursor.rowcount == 0:
            flash("Patient record not found.", "error")
        else:
            flash("Patient record deleted successfully!", "success")
    except Error as err:
        flash(f"Unable to delete patient: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("patients"))


# ==================== DOCTOR MANAGEMENT ====================

def _fetch_doctors(cursor, search="", specialization_filter=""):
    query = "SELECT * FROM doctors WHERE 1=1"
    params = []
    if search:
        like = f"%{search}%"
        query += " AND (name LIKE %s OR specialization LIKE %s OR phone LIKE %s OR email LIKE %s)"
        params.extend([like, like, like, like])
    if specialization_filter:
        query += " AND specialization = %s"
        params.append(specialization_filter)
    query += " ORDER BY doctor_id DESC"
    cursor.execute(query, tuple(params))
    return cursor.fetchall()


@app.route("/doctors", methods=["GET", "POST"])
@login_required
def doctors():
    search = request.args.get("search", "").strip()
    specialization_filter = request.args.get("specialization", "").strip()
    form_data = {}

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor(dictionary=True)

        if request.method == "POST":
            cleaned, errors = _validate_doctor_form(request.form)
            if errors:
                for msg in errors:
                    flash(msg, "error")
                form_data = cleaned
            else:
                cursor.execute(
                    """
                    INSERT INTO doctors (name, specialization, phone, email, salary, availability)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cleaned["name"],
                        cleaned["specialization"],
                        cleaned["phone"],
                        cleaned["email"],
                        cleaned["salary"],
                        cleaned["availability"],
                    ),
                )
                con.commit()
                flash(f"Doctor '{cleaned['name']}' added successfully!", "success")
                return redirect(url_for("doctors"))

        doctor_list = _fetch_doctors(cursor, search, specialization_filter)
        cursor.execute("SELECT DISTINCT specialization FROM doctors ORDER BY specialization ASC")
        specializations = [row["specialization"] for row in cursor.fetchall()]

        return render_template(
            "doctors.html",
            doctors=doctor_list,
            specializations=specializations,
            search=search,
            specialization_filter=specialization_filter,
            form_data=form_data,
        )
    except Error as err:
        flash(f"Database error: {err}", "error")
        return render_template(
            "doctors.html",
            doctors=[],
            specializations=[],
            search=search,
            specialization_filter=specialization_filter,
            form_data=form_data,
        )
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()


@app.route("/doctors/edit/<int:doctor_id>", methods=["POST"])
@login_required
def edit_doctor(doctor_id):
    cleaned, errors = _validate_doctor_form(request.form)
    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("doctors"))

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute(
            """
            UPDATE doctors
            SET name = %s, specialization = %s, phone = %s,
                email = %s, salary = %s, availability = %s
            WHERE doctor_id = %s
            """,
            (
                cleaned["name"],
                cleaned["specialization"],
                cleaned["phone"],
                cleaned["email"],
                cleaned["salary"],
                cleaned["availability"],
                doctor_id,
            ),
        )
        con.commit()
        if cursor.rowcount == 0:
            flash("Doctor record not found.", "error")
        else:
            flash(f"Doctor '{cleaned['name']}' updated successfully!", "success")
    except Error as err:
        flash(f"Unable to update doctor: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("doctors"))


@app.route("/doctors/delete/<int:doctor_id>", methods=["POST"])
@login_required
def delete_doctor(doctor_id):
    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute("DELETE FROM doctors WHERE doctor_id = %s", (doctor_id,))
        con.commit()
        if cursor.rowcount == 0:
            flash("Doctor record not found.", "error")
        else:
            flash("Doctor record deleted successfully!", "success")
    except Error as err:
        flash(f"Unable to delete doctor: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("doctors"))


# ==================== APPOINTMENT MANAGEMENT ====================

def _has_doctor_conflict(cursor, doctor_id, appt_date, appt_time, exclude_id=None):
    query = """
        SELECT COUNT(*) AS cnt
        FROM appointments
        WHERE doctor_id = %s
          AND appointment_date = %s
          AND appointment_time = %s
          AND status != 'Cancelled'
    """
    params = [doctor_id, appt_date, appt_time]
    if exclude_id is not None:
        query += " AND appointment_id != %s"
        params.append(exclude_id)
    cursor.execute(query, tuple(params))
    return cursor.fetchone()["cnt"] > 0


@app.route("/appointments", methods=["GET", "POST"])
@login_required
def appointments():
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip()
    form_data = {}
    today_iso = date.today().isoformat()

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor(dictionary=True)

        if request.method == "POST":
            cleaned, errors = _validate_appointment_form(request.form, allow_past_date=False)
            if not errors:
                cursor.execute("SELECT 1 FROM patients WHERE patient_id = %s", (cleaned["patient_id"],))
                if cursor.fetchone() is None:
                    errors.append("Selected patient does not exist.")

                cursor.execute("SELECT 1 FROM doctors WHERE doctor_id = %s", (cleaned["doctor_id"],))
                if cursor.fetchone() is None:
                    errors.append("Selected doctor does not exist.")

            if not errors and _has_doctor_conflict(
                cursor,
                cleaned["doctor_id"],
                cleaned["appointment_date"],
                cleaned["appointment_time"],
            ):
                errors.append(
                    "This doctor already has an appointment at that date and time. Please choose another slot."
                )

            if errors:
                for msg in errors:
                    flash(msg, "error")
                form_data = cleaned
            else:
                cursor.execute(
                    """
                    INSERT INTO appointments
                        (patient_id, doctor_id, appointment_date, appointment_time, reason, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cleaned["patient_id"],
                        cleaned["doctor_id"],
                        cleaned["appointment_date"],
                        cleaned["appointment_time"],
                        cleaned["reason"],
                        cleaned["status"],
                    ),
                )
                con.commit()
                flash("Appointment booked successfully!", "success")
                return redirect(url_for("appointments"))

        cursor.execute("SELECT patient_id, name, phone FROM patients ORDER BY name ASC")
        patient_list = cursor.fetchall()

        cursor.execute("SELECT doctor_id, name, specialization FROM doctors ORDER BY name ASC")
        doctor_list = cursor.fetchall()

        query = """
            SELECT
                a.appointment_id,
                a.patient_id,
                a.doctor_id,
                p.name AS patient_name,
                p.phone AS patient_phone,
                d.name AS doctor_name,
                d.specialization,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.patient_id
            JOIN doctors d ON a.doctor_id = d.doctor_id
            WHERE 1=1
        """
        params = []
        if search:
            like = f"%{search}%"
            query += " AND (p.name LIKE %s OR d.name LIKE %s OR d.specialization LIKE %s OR a.reason LIKE %s)"
            params.extend([like, like, like, like])
        if status_filter in ALLOWED_STATUSES:
            query += " AND a.status = %s"
            params.append(status_filter)

        query += " ORDER BY a.appointment_date DESC, a.appointment_time DESC, a.appointment_id DESC"
        cursor.execute(query, tuple(params))
        appointment_list = cursor.fetchall()

        for appt in appointment_list:
            appt["date_iso"] = _format_date_iso(appt["appointment_date"])
            appt["time_24"] = _format_time_24(appt["appointment_time"])
            appt["time_display"] = _format_time_display(appt["appointment_time"])

        return render_template(
            "appointments.html",
            patients=patient_list,
            doctors=doctor_list,
            appointments=appointment_list,
            today=today_iso,
            search=search,
            status_filter=status_filter,
            form_data=form_data,
        )
    except Error as err:
        flash(f"Database error: {err}", "error")
        return render_template(
            "appointments.html",
            patients=[],
            doctors=[],
            appointments=[],
            today=today_iso,
            search=search,
            status_filter=status_filter,
            form_data=form_data,
        )
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()


@app.route("/appointments/edit/<int:appointment_id>", methods=["POST"])
@login_required
def edit_appointment(appointment_id):
    cleaned, errors = _validate_appointment_form(request.form, allow_past_date=True)
    if errors:
        for msg in errors:
            flash(msg, "error")
        return redirect(url_for("appointments"))

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor(dictionary=True)

        cursor.execute("SELECT 1 FROM patients WHERE patient_id = %s", (cleaned["patient_id"],))
        if cursor.fetchone() is None:
            flash("Selected patient does not exist.", "error")
            return redirect(url_for("appointments"))

        cursor.execute("SELECT 1 FROM doctors WHERE doctor_id = %s", (cleaned["doctor_id"],))
        if cursor.fetchone() is None:
            flash("Selected doctor does not exist.", "error")
            return redirect(url_for("appointments"))

        if _has_doctor_conflict(
            cursor,
            cleaned["doctor_id"],
            cleaned["appointment_date"],
            cleaned["appointment_time"],
            exclude_id=appointment_id,
        ):
            flash(
                "This doctor already has another appointment at that date and time.",
                "error",
            )
            return redirect(url_for("appointments"))

        cursor.execute(
            """
            UPDATE appointments
            SET patient_id = %s, doctor_id = %s, appointment_date = %s,
                appointment_time = %s, reason = %s, status = %s
            WHERE appointment_id = %s
            """,
            (
                cleaned["patient_id"],
                cleaned["doctor_id"],
                cleaned["appointment_date"],
                cleaned["appointment_time"],
                cleaned["reason"],
                cleaned["status"],
                appointment_id,
            ),
        )
        con.commit()
        if cursor.rowcount == 0:
            flash("Appointment not found.", "error")
        else:
            flash("Appointment updated successfully!", "success")
    except Error as err:
        flash(f"Unable to update appointment: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("appointments"))


@app.route("/appointments/status/<int:appointment_id>/<status>", methods=["POST"])
@login_required
def update_appointment_status(appointment_id, status):
    if status not in ALLOWED_STATUSES:
        flash("Invalid appointment status.", "error")
        return redirect(url_for("appointments"))

    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s",
            (status, appointment_id),
        )
        con.commit()
        if cursor.rowcount == 0:
            flash("Appointment not found.", "error")
        else:
            flash(f"Appointment marked as {status}.", "success")
    except Error as err:
        flash(f"Unable to update appointment status: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("appointments"))


@app.route("/appointments/delete/<int:appointment_id>", methods=["POST"])
@login_required
def delete_appointment(appointment_id):
    con = None
    cursor = None
    try:
        con = get_connection()
        cursor = con.cursor()
        cursor.execute("DELETE FROM appointments WHERE appointment_id = %s", (appointment_id,))
        con.commit()
        if cursor.rowcount == 0:
            flash("Appointment not found.", "error")
        else:
            flash("Appointment deleted successfully!", "success")
    except Error as err:
        flash(f"Unable to delete appointment: {err}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()

    return redirect(url_for("appointments"))


if __name__ == "__main__":
    try:
        initialize_database()
    except Error as err:
        print(f"Warning: Could not initialize database on startup: {err}")

    print("HealthCare+ Hospital Management System running at http://127.0.0.1:5000")
    app.run(debug=True)
