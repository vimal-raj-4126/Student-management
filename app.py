
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, flash
)
import mysql.connector
from mysql.connector import Error
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from config import Config
from datetime import datetime
from threading import Timer
import secrets
import webbrowser

from openpyxl import Workbook
from flask import send_file
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from xml.sax.saxutils import escape

import os
import secrets
from werkzeug.utils import secure_filename


app = Flask(__name__)
# =================================
# STUDENT PROFILE IMAGE UPLOAD
# =================================
print("STATIC FOLDER:", app.static_folder)
print("UPLOAD FOLDER:", os.path.join(app.static_folder, "uploads", "profiles"))

UPLOAD_FOLDER = os.path.join(
    app.static_folder,
    "uploads",
    "profiles"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )
app.config.from_object(Config)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE
    )


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# DATABASE CHECK
# ==========================================

@app.route("/db-check")
def db_check():
    try:
        connection = get_db_connection()
        connection.close()

        return jsonify({
            "status": "success",
            "message": "MySQL Connected Successfully!"
        })

    except Error:
        app.logger.exception("Database check failed")

        return jsonify({
            "status": "error",
            "message": "MySQL connection failed."
        }), 500


# ==========================================
# STUDENT REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    connection = None
    cursor = None
    courses = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT course_id, course_name
            FROM courses
            ORDER BY course_name
        """)

        courses = cursor.fetchall()

        if request.method == "POST":

            full_name = request.form.get("full_name", "").strip()
            dob = request.form.get("dob", "")
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()
            qualification = request.form.get("qualification", "")
            percentage = request.form.get("percentage", "")
            course_id = request.form.get("course_id", "")

            if not all([
                full_name, dob, email, phone,
                address, qualification,
                percentage, course_id
            ]):
                return render_template(
                    "register.html",
                    courses=courses,
                    error="Please fill in all required fields."
                )

            try:
                percentage = float(percentage)
                course_id = int(course_id)

                datetime.strptime(dob, "%Y-%m-%d")

                if not 0 <= percentage <= 100:
                    raise ValueError()

            except ValueError:
                return render_template(
                    "register.html",
                    courses=courses,
                    error="Please enter valid academic details."
                )

            while True:

                application_no = (
                    f"ADM{datetime.now().year}"
                    f"{secrets.randbelow(90000) + 10000}"
                )

                cursor.execute("""
                    SELECT student_id
                    FROM students
                    WHERE application_no = %s
                """, (application_no,))

                if cursor.fetchone() is None:
                    break

            password_hash = generate_password_hash(full_name)

            cursor.execute("""
                INSERT INTO students
                (
                    application_no,
                    full_name,
                    dob,
                    email,
                    phone,
                    password_hash,
                    must_change_password
                )
                VALUES (%s, %s, %s, %s, %s, %s, TRUE)
            """, (
                application_no,
                full_name,
                dob,
                email,
                phone,
                password_hash
            ))

            student_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO applications
                (
                    student_id,
                    course_id,
                    qualification,
                    percentage,
                    address,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, 'Pending')
            """, (
                student_id,
                course_id,
                qualification,
                percentage,
                address
            ))

            cursor.execute("""
                INSERT INTO application_status_history
                (
                    student_id,
                    status,
                    remarks
                )
                VALUES (%s, 'Pending', 'Application submitted')
            """, (student_id,))

            connection.commit()

            return render_template(
                "register_success.html",
                application_no=application_no,
                full_name=full_name
            )

        return render_template(
            "register.html",
            courses=courses
        )

    except mysql.connector.IntegrityError:

        if connection:
            connection.rollback()

        return render_template(
            "register.html",
            courses=courses,
            error="This email address may already be registered."
        )

    except Error:

        if connection:
            connection.rollback()

        app.logger.exception("Registration database error")

        return render_template(
            "register.html",
            courses=courses,
            error="Database error. Please try again."
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# STUDENT LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        application_no = request.form.get(
            "application_no", ""
        ).strip()

        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    student_id,
                    application_no,
                    full_name,
                    password_hash,
                    must_change_password
                FROM students
                WHERE application_no = %s
            """, (application_no,))

            student = cursor.fetchone()

            if student and check_password_hash(
                student["password_hash"], password
            ):

                session.clear()

                session["student_id"] = student["student_id"]
                session["application_no"] = student["application_no"]
                session["student_name"] = student["full_name"]

                session["must_change_password"] = bool(
                    student["must_change_password"]
                )

                return redirect(url_for("student_dashboard"))

            return render_template(
                "login.html",
                error="Invalid Application Number or Password!"
            )

        except Error:

            app.logger.exception("Student login error")

            return render_template(
                "login.html",
                error="Something went wrong. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("login.html")


# ==========================================
# FIRST LOGIN PASSWORD CHANGE
# ==========================================

@app.route("/change-password", methods=["GET", "POST"])
def change_password():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(new_password) < 8:
            return render_template(
                "change_password.html",
                error="Password must contain at least 8 characters."
            )

        if new_password != confirm_password:
            return render_template(
                "change_password.html",
                error="Passwords do not match."
            )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            password_hash = generate_password_hash(new_password)

            cursor.execute("""
                UPDATE students
                SET password_hash = %s,
                    must_change_password = FALSE
                WHERE student_id = %s
            """, (
                password_hash,
                session["student_id"]
            ))

            connection.commit()

            session["must_change_password"] = False

            return redirect(url_for("student_dashboard"))

        except Error:

            if connection:
                connection.rollback()

            app.logger.exception("Password change error")

            return render_template(
                "change_password.html",
                error="Could not update password. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("change_password.html")


# ==========================================
# FORGOT PASSWORD
# ==========================================

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        application_no = request.form.get(
            "application_no", ""
        ).strip()

        email = request.form.get("email", "").strip()

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT student_id
                FROM students
                WHERE application_no = %s
                AND email = %s
            """, (
                application_no,
                email
            ))

            student = cursor.fetchone()

            if student:

                session["reset_student_id"] = student["student_id"]

                return redirect(url_for("reset_password"))

            return render_template(
                "forgot_password.html",
                error="Invalid Application Number or Registered Email!"
            )

        except Error:

            app.logger.exception("Forgot password error")

            return render_template(
                "forgot_password.html",
                error="Something went wrong. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("forgot_password.html")


# ==========================================
# RESET PASSWORD
# ==========================================

@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():

    if "reset_student_id" not in session:
        return redirect(url_for("forgot_password"))

    if request.method == "POST":

        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(new_password) < 8:
            return render_template(
                "reset_password.html",
                error="Password must contain at least 8 characters."
            )

        if new_password != confirm_password:
            return render_template(
                "reset_password.html",
                error="Passwords do not match!"
            )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            password_hash = generate_password_hash(new_password)

            cursor.execute("""
                UPDATE students
                SET password_hash = %s,
                    must_change_password = FALSE
                WHERE student_id = %s
            """, (
                password_hash,
                session["reset_student_id"]
            ))

            connection.commit()

            session.pop("reset_student_id", None)

            return redirect(url_for("login"))

        except Error:

            if connection and connection.is_connected():
                connection.rollback()

            app.logger.exception("Reset password error")

            return render_template(
                "reset_password.html",
                error="Password reset failed. Please try again."
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("reset_password.html")


# ==========================================
# STUDENT DASHBOARD
# ==========================================


# ==========================================
# STUDENT DASHBOARD
# ==========================================

@app.route("/student-dashboard")
def student_dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        student_id = session["student_id"]

        cursor.execute("""
            SELECT
                s.student_id,
                s.application_no,
                s.full_name,
                s.dob,
                s.email,
                s.phone,
                s.created_at,
                s.profile_image,

                a.application_id,
                a.qualification,
                a.percentage,
                a.address,
                a.status,
                a.remarks,
                a.submitted_at,

                c.course_id,
                c.course_name,
                c.course_code

            FROM students AS s

            LEFT JOIN applications AS a
                ON s.student_id = a.student_id

            LEFT JOIN courses AS c
                ON a.course_id = c.course_id

            WHERE s.student_id = %s
        """, (student_id,))

        application_details = cursor.fetchone()

        if not application_details:
            session.clear()
            return redirect(url_for("login"))

        student_profile = {
            "student_id": application_details["student_id"],
            "full_name": application_details["full_name"],
            "application_no": application_details["application_no"],
            "dob": application_details["dob"],
            "email": application_details["email"],
            "phone": application_details["phone"],
            "created_at": application_details["created_at"],
            "profile_image": application_details["profile_image"]
        }

        cursor.execute("""
            SELECT
                history_id,
                status,
                remarks,
                updated_at
            FROM application_status_history
            WHERE student_id = %s
            ORDER BY updated_at DESC
        """, (student_id,))

        status_history = cursor.fetchall()

        return render_template(
            "student_dashboard.html",
            student_name=application_details["full_name"],
            application_no=application_details["application_no"],
            application_details=application_details,
            student_profile=student_profile,
            profile_image=application_details["profile_image"],
            status_history=status_history,
            application_status=application_details["status"]
        )

    except Error:

        app.logger.exception("Student dashboard database error")

        return (
            "Unable to load dashboard. Please try again.",
            500
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/student-profile")
def student_profile_page():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        student_id = session["student_id"]

        cursor.execute("""
            SELECT
                s.student_id,
                s.full_name,
                s.application_no,
                s.dob,
                s.email,
               s.phone,
               s.created_at,
               s.profile_image,
               a.address

            FROM students AS s

            LEFT JOIN applications AS a
                ON s.student_id = a.student_id

            WHERE s.student_id = %s
        """, (student_id,))

        profile = cursor.fetchone()

        if not profile:
            session.clear()
            return redirect(url_for("login"))

        return render_template(
            "student_profile.html",
            profile=profile
        )

    except Error:

        app.logger.exception("Student profile loading error")

        return (
            "Unable to load profile. Please try again.",
            500
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/student-save-profile", methods=["POST"])
def student_save_profile():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        student_id = session["student_id"]

        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not email or not phone or not address:
            flash("All fields are required.", "danger")
            return redirect(url_for("student_profile_page"))

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE students
            SET email = %s,
                phone = %s
            WHERE student_id = %s
        """, (email, phone, student_id))

        cursor.execute("""
            UPDATE applications
            SET address = %s
            WHERE student_id = %s
        """, (address, student_id))

        connection.commit()

        flash("Profile updated successfully!", "success")

    except Error as e:

        if connection:
            connection.rollback()

        if e.errno == 1062:
            flash("This email is already registered.", "danger")
        else:
            app.logger.exception("Student profile update error")
            flash("Unable to update profile.", "danger")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("student_profile_page"))



# ==========================================
# STUDENT PROFILE PAGE
# ==========================================
@app.route("/student-upload-photo", methods=["POST"])
def student_upload_photo():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    if "profile_image" not in request.files:
        flash("Please select an image to upload.", "error")
        return redirect(url_for("student_profile_page"))

    file = request.files["profile_image"]

    if file.filename == "":
        flash("No image selected.", "error")
        return redirect(url_for("student_profile_page"))

    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG and WEBP images are allowed.", "error")
        return redirect(url_for("student_profile_page"))

    student_id = session["student_id"]
    connection = None
    cursor = None
    new_filepath = None
    old_image = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get existing profile image
        cursor.execute(
            "SELECT profile_image FROM students WHERE student_id = %s",
            (student_id,)
        )
        student = cursor.fetchone()

        if not student:
            flash("Student profile not found.", "error")
            return redirect(url_for("student_profile_page"))

        old_image = student.get("profile_image")

        # Create a unique filename
        filename = secure_filename(file.filename)
        extension = filename.rsplit(".", 1)[1].lower()

        new_filename = (
            f"student_{student_id}_{secrets.token_hex(8)}.{extension}"
        )

        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

        new_filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            new_filename
        )

        # Save uploaded image
        file.save(new_filepath)

        # Update database
        cursor.execute(
            """
            UPDATE students
            SET profile_image = %s
            WHERE student_id = %s
            """,
            (new_filename, student_id)
        )

        connection.commit()

        # Delete previous image after successful update
        if old_image:
            old_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                os.path.basename(old_image)
            )

            if os.path.isfile(old_path):
                os.remove(old_path)

        flash("Profile photo updated successfully!", "success")

    except Exception as e:
        if connection:
            connection.rollback()

        if new_filepath and os.path.isfile(new_filepath):
            os.remove(new_filepath)

        print("Profile photo upload error:", e)
        flash("Unable to upload profile photo. Please try again.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return redirect(url_for("student_profile_page"))


@app.route("/student-download-receipt")
def student_download_receipt():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        student_id = session["student_id"]

        cursor.execute("""
            SELECT
                s.application_no,
                s.full_name,
                s.email,
                s.phone,
                s.dob,
                s.created_at,

                a.qualification,
                a.percentage,
                a.address,
                a.status,
                a.submitted_at,

                c.course_name,
                c.course_code

            FROM students AS s

            INNER JOIN applications AS a
                ON s.student_id = a.student_id

            LEFT JOIN courses AS c
                ON a.course_id = c.course_id

            WHERE s.student_id = %s
        """, (student_id,))

        application = cursor.fetchone()

        if not application:
            return "Application not found", 404

    except Error:
        app.logger.exception("Student receipt database error")
        return "Unable to generate receipt. Please try again.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    # Create PDF in memory
    output = BytesIO()

    pdf = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReceiptTitle",
        parent=styles["Title"],
        fontSize=22,
        textColor=colors.HexColor("#16A875"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "ReceiptSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#555555"),
        alignment=TA_CENTER,
        spaceAfter=20
    )

    elements = []

    elements.append(
        Paragraph("ADMITPRO", title_style)
    )

    elements.append(
        Paragraph("COLLEGE ADMISSION APPLICATION RECEIPT", subtitle_style)
    )

    elements.append(
        Paragraph(
            "<b>Application Number:</b> "
            + escape(str(application["application_no"])),
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 18))

    # Application information
    fields = [
        ("Student Name", application["full_name"]),
        ("Application Number", application["application_no"]),
        ("Email Address", application["email"]),
        ("Phone Number", application["phone"]),
        ("Date of Birth", application["dob"]),
        ("Applied Course", application["course_name"]),
        ("Course Code", application["course_code"]),
        ("Qualification", application["qualification"]),
        ("Percentage", str(application["percentage"]) + "%"
         if application["percentage"] is not None else "N/A"),
        ("Address", application["address"]),
        ("Application Status", application["status"]),
        ("Submitted Date", application["submitted_at"])
    ]

    table_data = [
        [
            Paragraph("<b>DETAILS</b>", styles["Normal"]),
            Paragraph("<b>INFORMATION</b>", styles["Normal"])
        ]
    ]

    for label, value in fields:
        safe_label = escape(str(label))
        safe_value = escape(str(value)) if value is not None else "N/A"

        table_data.append([
            Paragraph("<b>" + safe_label + "</b>", styles["Normal"]),
            Paragraph(safe_value, styles["Normal"])
        ])

    receipt_table = Table(
        table_data,
        colWidths=[145, 370],
        repeatRows=1
    )

    receipt_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#10251E")),

        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

        ("BACKGROUND", (0, 1), (0, -1),
         colors.HexColor("#EAF7F1")),

        ("GRID", (0, 0), (-1, -1),
         0.5, colors.HexColor("#B7CFC3")),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),

        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
    ]))

    elements.append(receipt_table)

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "Thank you for choosing ADMITPRO. "
            "Please keep this receipt for your reference.",
            subtitle_style
        )
    )

    pdf.build(elements)

    output.seek(0)

    filename = (
        f"ADMITPRO_Receipt_{application['application_no']}.pdf"
    )

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf"
    )


@app.route("/student-update-profile", methods=["POST"])
def student_update_profile():

    if "student_id" not in session:
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        student_id = session["student_id"]

        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not email or not phone or not address:
            flash("All profile fields are required.", "danger")
            return redirect(url_for("student_dashboard"))

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE students
            SET email = %s,
                phone = %s
            WHERE student_id = %s
        """, (email, phone, student_id))

        cursor.execute("""
            UPDATE applications
            SET address = %s
            WHERE student_id = %s
        """, (address, student_id))

        connection.commit()

        flash("Profile updated successfully!", "success")

    except Error as e:

        if connection:
            connection.rollback()

        if e.errno == 1062:
            flash("This email address is already registered.", "danger")
        else:
            app.logger.exception("Profile update error")
            flash("Unable to update profile. Please try again.", "danger")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("student_dashboard"))


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        username = (
            request.form.get("username")
            or request.form.get("admin_username")
            or ""
        ).strip()

        password = (
            request.form.get("password")
            or request.form.get("admin_password")
            or ""
        )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT admin_id, username, password_hash
                FROM admins
                WHERE username = %s
            """, (username,))

            admin = cursor.fetchone()

            if not admin:
                app.logger.warning(
                    "Admin login failed: username not found."
                )
                flash("Invalid username or password!", "danger")

            elif not check_password_hash(
                admin["password_hash"], password
            ):
                app.logger.warning(
                    "Admin login failed: password verification failed."
                )
                flash("Invalid username or password!", "danger")

            else:
                session.clear()

                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                flash("Admin login successful!", "success")

                return redirect(url_for("admin_dashboard"))

        except Error:
            app.logger.exception("Admin login database error")

            flash(
                "Database error. Please try again.",
                "danger"
            )

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("admin_login.html")


# ==========================================
# ADMIN APPLICATION MANAGEMENT
# ==========================================

@app.route("/admin-applications")
def admin_applications():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        search = request.args.get("search", "").strip()
        status = request.args.get("status", "").strip()

        query = """
            SELECT
                a.application_id,
                a.student_id,
                s.application_no,
                s.full_name,
                s.email,
                s.phone,
                c.course_name,
                c.course_code,
                a.qualification,
                a.percentage,
                a.address,
                a.status,
                a.remarks,
                a.submitted_at

            FROM applications AS a

            INNER JOIN students AS s
                ON a.student_id = s.student_id

            INNER JOIN courses AS c
                ON a.course_id = c.course_id

            WHERE 1=1
        """

        params = []

        if search:
            query += """
                AND (
                    s.application_no LIKE %s
                    OR s.full_name LIKE %s
                    OR s.email LIKE %s
                )
            """

            search_value = f"%{search}%"

            params.extend([
                search_value,
                search_value,
                search_value
            ])

        if status in [
            "Pending",
            "Under Review",
            "Approved",
            "Rejected"
        ]:
            query += " AND a.status = %s"
            params.append(status)

        query += " ORDER BY a.submitted_at DESC"

        cursor.execute(query, tuple(params))

        applications = cursor.fetchall()

        return render_template(
            "admin_applications.html",
            applications=applications,
            search=search,
            selected_status=status
        )

    except Error:

        app.logger.exception("Admin application management error")

        flash("Unable to load applications!", "danger")

        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADMIN STUDENT MANAGEMENT
# ==========================================

@app.route("/admin-students")
def admin_students():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    search = request.args.get("search", "").strip()

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                s.student_id,
                s.application_no,
                s.full_name,
                s.email,
                s.phone,
                s.dob,
                c.course_name,
                a.status
            FROM students AS s
            LEFT JOIN applications AS a
                ON s.student_id = a.student_id
            LEFT JOIN courses AS c
                ON a.course_id = c.course_id
        """

        if search:
            query += """
                WHERE
                    s.application_no LIKE %s
                    OR s.full_name LIKE %s
                    OR s.email LIKE %s
                    OR s.phone LIKE %s
            """

            search_value = f"%{search}%"

            cursor.execute(
                query + " ORDER BY s.created_at DESC",
                (
                    search_value,
                    search_value,
                    search_value,
                    search_value
                )
            )
        else:
            cursor.execute(
                query + " ORDER BY s.created_at DESC"
            )

        students = cursor.fetchall()

        return render_template(
            "admin_students.html",
            students=students,
            search=search
        )

    except Error:
        app.logger.exception("Student management error")
        flash("Unable to load students!", "danger")
        return redirect(url_for("admin_dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADMIN COURSE MANAGEMENT
# ==========================================

@app.route("/admin-courses")
def admin_courses():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get All Courses
        cursor.execute("""
            SELECT
                course_id,
                course_name,
                course_code,
                seats
            FROM courses
            ORDER BY course_id DESC
        """)

        courses = cursor.fetchall()

        # Get Course Statistics
        cursor.execute("""
            SELECT
                COUNT(*) AS total_courses,
                COALESCE(SUM(seats), 0) AS total_seats,
                COALESCE(ROUND(AVG(seats), 0), 0) AS average_seats
            FROM courses
        """)

        course_stats = cursor.fetchone()

        return render_template(
            "admin_courses.html",
            courses=courses,
            course_stats=course_stats
        )

    except Error:
        app.logger.exception("Course management error")
        flash("Unable to load courses!", "danger")
        return redirect(url_for("admin_dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADD COURSE
# ==========================================

@app.route("/admin-add-course", methods=["POST"])
def admin_add_course():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    course_name = request.form.get("course_name", "").strip()
    course_code = request.form.get("course_code", "").strip().upper()
    seats = request.form.get("seats", "").strip()

    if not course_name or not course_code or not seats:
        flash("All fields are required!", "danger")
        return redirect(url_for("admin_courses"))

    try:
        seats = int(seats)

        if seats <= 0:
            flash("Seats must be greater than zero!", "danger")
            return redirect(url_for("admin_courses"))

    except ValueError:
        flash("Enter a valid seat number!", "danger")
        return redirect(url_for("admin_courses"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO courses (course_name, course_code, seats)
            VALUES (%s, %s, %s)
        """, (course_name, course_code, seats))

        connection.commit()

        flash("Course added successfully!", "success")

    except Error as e:
        if connection:
            connection.rollback()

        if "1062" in str(e):
            flash("Course code already exists!", "danger")
        else:
            app.logger.exception("Add course error")
            flash("Unable to add course!", "danger")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_courses"))


# ==========================================
# EDIT COURSE
# ==========================================

@app.route("/admin-edit-course", methods=["POST"])
def admin_edit_course():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    course_id = request.form.get("course_id", "").strip()
    course_name = request.form.get("course_name", "").strip()
    course_code = request.form.get("course_code", "").strip().upper()
    seats = request.form.get("seats", "").strip()

    if not course_id or not course_name or not course_code or not seats:
        flash("All fields are required!", "danger")
        return redirect(url_for("admin_courses"))

    try:
        course_id = int(course_id)
        seats = int(seats)

        if course_id <= 0 or seats <= 0:
            flash("Invalid course ID or seat count!", "danger")
            return redirect(url_for("admin_courses"))

    except ValueError:
        flash("Enter valid course details!", "danger")
        return redirect(url_for("admin_courses"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE courses
            SET course_name = %s,
                course_code = %s,
                seats = %s
            WHERE course_id = %s
        """, (course_name, course_code, seats, course_id))

        if cursor.rowcount == 0:
            connection.rollback()
            flash("Course not found or no changes made!", "warning")
        else:
            connection.commit()
            flash("Course updated successfully!", "success")

    except Error as e:
        if connection:
            connection.rollback()

        if "1062" in str(e):
            flash("Course code already exists!", "danger")
        else:
            app.logger.exception("Edit course error")
            flash("Unable to update course!", "danger")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_courses"))


# ==========================================
# DELETE COURSE
# ==========================================

@app.route("/admin-delete-course/<int:course_id>", methods=["POST"])
def admin_delete_course(course_id):

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM courses WHERE course_id = %s",
            (course_id,)
        )

        if cursor.rowcount == 0:
            connection.rollback()
            flash("Course not found!", "warning")
        else:
            connection.commit()
            flash("Course deleted successfully!", "success")

    except Error:
        if connection:
            connection.rollback()

        app.logger.exception("Delete course error")

        flash(
            "Unable to delete course! It may be linked to applications.",
            "danger"
        )

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_courses"))


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin-dashboard")
def admin_dashboard():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Total Students
        cursor.execute("""
            SELECT COUNT(*) AS total_students
            FROM students
        """)
        total_students = cursor.fetchone()["total_students"]

        # Total Applications
        cursor.execute("""
            SELECT COUNT(*) AS total_applications
            FROM applications
        """)
        total_applications = cursor.fetchone()["total_applications"]

        # Pending Applications
        cursor.execute("""
            SELECT COUNT(*) AS pending_applications
            FROM applications
            WHERE status = 'Pending'
        """)
        pending_applications = cursor.fetchone()["pending_applications"]

        # Approved Applications
        cursor.execute("""
            SELECT COUNT(*) AS approved_applications
            FROM applications
            WHERE status = 'Approved'
        """)
        approved_applications = cursor.fetchone()["approved_applications"]

        # Rejected Applications
        cursor.execute("""
            SELECT COUNT(*) AS rejected_applications
            FROM applications
            WHERE status = 'Rejected'
        """)
        rejected_applications = cursor.fetchone()["rejected_applications"]

        # Monthly Application Analytics
        cursor.execute("""
            SELECT
                DATE_FORMAT(submitted_at, '%Y-%m') AS month_key,
                COUNT(*) AS application_count
            FROM applications
            WHERE submitted_at >= DATE_FORMAT(
                DATE_SUB(CURDATE(), INTERVAL 5 MONTH),
                '%Y-%m-01'
            )
            GROUP BY DATE_FORMAT(submitted_at, '%Y-%m')
            ORDER BY month_key ASC
        """)

        monthly_applications = cursor.fetchall()

        # Course-wise Application Analytics
        cursor.execute("""
            SELECT
                c.course_id,
                c.course_name,
                c.course_code,
                COUNT(a.application_id) AS application_count
            FROM courses AS c
            LEFT JOIN applications AS a
                ON c.course_id = a.course_id
            GROUP BY
                c.course_id,
                c.course_name,
                c.course_code
            ORDER BY application_count DESC
        """)

        course_applications = cursor.fetchall()

        # Recent Activities
        cursor.execute("""
            SELECT
                h.history_id,
                h.status,
                h.remarks,
                h.updated_at,
                s.full_name,
                s.application_no
            FROM application_status_history AS h
            JOIN students AS s
                ON h.student_id = s.student_id
            ORDER BY h.updated_at DESC
            LIMIT 10
        """)

        recent_activities = cursor.fetchall()

        return render_template(
            "admin_dashboard.html",
            total_students=total_students,
            total_applications=total_applications,
            pending_applications=pending_applications,
            approved_applications=approved_applications,
            rejected_applications=rejected_applications,
            monthly_applications=monthly_applications,
            course_applications=course_applications,
            recent_activities=recent_activities
        )

    except Error:

        app.logger.exception("Admin dashboard error")

        flash("Unable to load dashboard!", "danger")

        return redirect(url_for("admin_login"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# COURSE-WISE APPLICATION DETAILS
# ==========================================

@app.route("/admin-course-applications/<int:course_id>")
def admin_course_applications(course_id):

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get Selected Course
        cursor.execute("""
            SELECT
                course_id,
                course_name,
                course_code,
                seats
            FROM courses
            WHERE course_id = %s
        """, (course_id,))

        course = cursor.fetchone()

        if not course:
            flash("Course not found!", "warning")
            return redirect(url_for("admin_dashboard"))

        # Get Course Applications
        cursor.execute("""
        SELECT
            a.application_id,
            s.application_no,
            s.full_name,
            s.email,
            s.phone,
            a.status,
            a.submitted_at
        FROM applications AS a
        INNER JOIN students AS s
            ON a.student_id = s.student_id
        WHERE a.course_id = %s
        ORDER BY a.application_id DESC
    """, (course_id,))

        applications = cursor.fetchall()

        return render_template(
            "admin_course_applications.html",
            course=course,
            applications=applications
        )

    except Error:

        app.logger.exception("Course applications error")

        flash("Unable to load course applications!", "danger")

        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route('/admin-export-pdf/<status>')
def admin_export_pdf(status):

    if 'admin_id' not in session:
        return redirect(url_for('admin_login'))

    # Allowed PDF report types
    allowed_statuses = {
        'all': None,
        'pending': 'Pending',
        'approved': 'Approved',
        'rejected': 'Rejected'
    }

    if status not in allowed_statuses:
        return "Invalid report type", 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        query = """
            SELECT
                s.application_no,
                s.full_name,
                s.email,
                s.phone,
                c.course_name,
                a.status,
                a.submitted_at
            FROM applications AS a
            INNER JOIN students AS s
                ON a.student_id = s.student_id
            LEFT JOIN courses AS c
                ON a.course_id = c.course_id
        """

        selected_status = allowed_statuses[status]

        if selected_status:
            query += " WHERE a.status = %s"

        query += " ORDER BY a.submitted_at DESC"

        if selected_status:
            cursor.execute(query, (selected_status,))
        else:
            cursor.execute(query)

        applications = cursor.fetchall()

    finally:
        cursor.close()
        conn.close()

    output = BytesIO()

    pdf = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Title'],
        fontSize=20,
        textColor=colors.HexColor('#16A875'),
        alignment=TA_CENTER,
        spaceAfter=15
    )

    elements = []

    report_title = (
        "ADMITPRO - All Applications Report"
        if status == 'all'
        else f"ADMITPRO - {allowed_statuses[status]} Applications Report"
    )

    elements.append(Paragraph(report_title, title_style))
    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f"Total Applications: {len(applications)}",
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 15))

    data = [[
        "Application No",
        "Student Name",
        "Email",
        "Phone",
        "Course",
        "Status",
        "Submitted Date"
    ]]

    for app in applications:
        data.append([
            str(app['application_no'] or ''),
            str(app['full_name'] or ''),
            str(app['email'] or ''),
            str(app['phone'] or ''),
            str(app['course_name'] or ''),
            str(app['status'] or ''),
            str(app['submitted_at'] or '')
        ])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[95, 105, 145, 85, 115, 75, 105]
    )

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10251E')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#EAF7F1')
        ]),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7)
    ]))

    elements.append(table)

    pdf.build(elements)

    output.seek(0)

    filename = f"ADMITPRO_{status.capitalize()}_Applications.pdf"

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )
# ==========================================
# ADMIN APPLICATION DETAILS
# ==========================================

@app.route("/admin-application-details/<int:application_id>")
def admin_application_details(application_id):

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                a.application_id,
                a.student_id,
                s.application_no,
                s.full_name,
                s.dob,
                s.email,
                s.phone,
                c.course_name,
                c.course_code,
                a.qualification,
                a.percentage,
                a.address,
                a.status,
                a.remarks,
                a.submitted_at
            FROM applications AS a
            INNER JOIN students AS s
                ON a.student_id = s.student_id
            INNER JOIN courses AS c
                ON a.course_id = c.course_id
            WHERE a.application_id = %s
        """, (application_id,))

        application = cursor.fetchone()

        if not application:
            flash("Application not found!", "danger")
            return redirect(url_for("admin_applications"))

        cursor.execute("""
            SELECT status, remarks, updated_at
            FROM application_status_history
            WHERE student_id = %s
            ORDER BY updated_at DESC
        """, (application["student_id"],))

        status_history = cursor.fetchall()

        return render_template(
            "admin_application_details.html",
            application=application,
            status_history=status_history
        )

    except Error:
        app.logger.exception("Application details error")
        flash("Unable to load application details!", "danger")
        return redirect(url_for("admin_applications"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADMIN APPLICATION STATUS UPDATE
# ==========================================

@app.route(
    "/admin-update-status/<int:application_id>",
    methods=["POST"]
)
def admin_update_status(application_id):

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    new_status = request.form.get("status", "").strip()
    remarks = request.form.get("remarks", "").strip()

    allowed_statuses = [
        "Pending",
        "Under Review",
        "Approved",
        "Rejected"
    ]

    if new_status not in allowed_statuses:
        flash("Invalid application status!", "danger")
        return redirect(url_for("admin_applications"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT student_id
            FROM applications
            WHERE application_id = %s
        """, (application_id,))

        application = cursor.fetchone()

        if not application:
            flash("Application not found!", "danger")
            return redirect(url_for("admin_applications"))

        student_id = application["student_id"]

        cursor.execute("""
            UPDATE applications
            SET status = %s,
                remarks = %s
            WHERE application_id = %s
        """, (
            new_status,
            remarks,
            application_id
        ))

        cursor.execute("""
            INSERT INTO application_status_history
            (student_id, status, remarks)
            VALUES (%s, %s, %s)
        """, (
            student_id,
            new_status,
            remarks
        ))

        connection.commit()

        flash(
            "Application status updated successfully!",
            "success"
        )

    except Error:

        if connection:
            connection.rollback()

        app.logger.exception("Application status update error")

        flash(
            "Unable to update application status!",
            "danger"
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_applications"))


# ==========================================
# ADMIN LOGOUT
# ==========================================

@app.route("/admin-logout")
def admin_logout():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    session.clear()

    flash("Admin logged out successfully!", "success")

    return redirect(url_for("admin_login"))


# ==========================================
# STUDENT LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    Timer(
        1.5,
        lambda: webbrowser.open(
            "http://127.0.0.1:5000/"
        )
    ).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
