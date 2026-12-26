import os
import secrets
import mysql.connector
import requests

from datetime import datetime
from decimal import Decimal
from io import BytesIO
from threading import Timer
import webbrowser

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, flash, send_file
)

from mysql.connector import Error
from dotenv import load_dotenv

from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)
from werkzeug.utils import secure_filename

from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from config import Config

# =====================================
# LOAD ENVIRONMENT VARIABLES
# =====================================
load_dotenv()

# =====================================
# INITIALIZE FLASK APPLICATION
# =====================================
app = Flask(__name__)

@app.after_request
def prevent_cache(response):
    response.headers["Cache-Control"] = (
        "no-cache, no-store, must-revalidate, private"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# =====================================
# LOAD FLASK CONFIGURATION
# =====================================
app.config.from_object(Config)

# =====================================
# GOOGLE RECAPTCHA CONFIGURATION
# =====================================
app.config["RECAPTCHA_SITE_KEY"] = os.getenv(
    "RECAPTCHA_SITE_KEY"
)

app.config["RECAPTCHA_SECRET_KEY"] = os.getenv(
    "RECAPTCHA_SECRET_KEY"
)

print(
    "SITE KEY LOADED:",
    bool(app.config["RECAPTCHA_SITE_KEY"])
)

print(
    "SECRET KEY LOADED:",
    bool(app.config["RECAPTCHA_SECRET_KEY"])
)

# =====================================
# GOOGLE RECAPTCHA VERIFICATION
# =====================================
def verify_recaptcha():

    captcha_response = request.form.get(
        "g-recaptcha-response"
    )

    if not captcha_response:
        return False

    try:
        response = requests.post(
            "https://www.google.com/recaptcha/api/siteverify",
            data={
                "secret": app.config["RECAPTCHA_SECRET_KEY"],
                "response": captcha_response
            },
            timeout=10
        )

        result = response.json()
        app.logger.warning(
    "RECAPTCHA RESULT: success=%s, error-codes=%s",
    result.get("success"),
    result.get("error-codes")
)

        return result.get("success", False)

    except Exception as e:
        print("RECAPTCHA ERROR:", e)
        return False



# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():

    db_config = {
        "host": Config.MYSQL_HOST,
        "user": Config.MYSQL_USER,
        "password": Config.MYSQL_PASSWORD,
        "database": Config.MYSQL_DATABASE,
        "port": Config.MYSQL_PORT,
        "connection_timeout": 15
    }

    if Config.MYSQL_SSL_CA:
        db_config["ssl_ca"] = Config.MYSQL_SSL_CA
        db_config["ssl_verify_cert"] = True
        db_config["ssl_verify_identity"] = True

    return mysql.connector.connect(**db_config)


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
                VALUES (%s, %s, %s, %s, %s, %s, FALSE)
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

# ==========================================
# STUDENT LOGIN
# ==========================================

@app.route("/student-login", methods=["GET", "POST"])
def student_login():

    connection = None
    cursor = None

    # =====================================
    # GET REQUEST: DISPLAY LOGIN PAGE
    # =====================================

    if request.method == "GET":

        if "student_id" in session:
            return redirect(url_for("student_dashboard"))

        error = session.pop("login_error", None)

        return render_template(
            "login.html",
            error=error
        )

    # =====================================
    # GOOGLE RECAPTCHA VERIFICATION
    # =====================================

    if not verify_recaptcha():

        session["login_error"] = (
            "Please verify that you are not a robot."
        )

        return redirect(url_for("student_login"))

    # =====================================
    # GET LOGIN DETAILS
    # =====================================

    application_no = request.form.get(
        "application_no", ""
    ).strip()

    password = request.form.get("password", "")

    # =====================================
    # VALIDATE LOGIN INPUTS
    # =====================================

    if not application_no or not password:

        session["login_error"] = (
            "Please enter Application Number and Password."
        )

        return redirect(url_for("student_login"))

    try:

        # =====================================
        # DATABASE CONNECTION
        # =====================================

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # =====================================
        # FETCH STUDENT DETAILS
        # =====================================

        cursor.execute("""
            SELECT
                student_id,
                application_no,
                full_name,
                password_hash
            FROM students
            WHERE application_no = %s
        """, (application_no,))

        student = cursor.fetchone()

        # =====================================
        # VERIFY LOGIN CREDENTIALS
        # =====================================

        if (
            not student
            or not check_password_hash(
                student["password_hash"],
                password
            )
        ):

            session["login_error"] = (
                "Invalid Application Number or Password."
            )

            return redirect(url_for("student_login"))

        # =====================================
        # CLEAR OLD SESSION
        # =====================================

        session.clear()

        session["student_id"] = student["student_id"]
        session["student_name"] = student["full_name"]
        session["must_change_password"] = False

        # =====================================
        # RECORD STUDENT LOGIN ACTIVITY
        # =====================================

        cursor.execute("""
            INSERT INTO student_login_activity
                (student_id, login_time, is_active)
            VALUES (%s, CURRENT_TIMESTAMP, TRUE)
        """, (student["student_id"],))

        connection.commit()

        session["student_login_id"] = cursor.lastrowid

        # =====================================
        # SUCCESSFUL LOGIN
        # =====================================

        return redirect(url_for("student_dashboard"))

    except Error:

        if connection:
            connection.rollback()

        app.logger.exception("Student login error")

        session["login_error"] = (
            "Login failed. Please try again."
        )

        return redirect(url_for("student_login"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# FIRST LOGIN PASSWORD CHANGE
# ==========================================

@app.route("/change-password", methods=["GET", "POST"])
def change_password():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    if request.method == "POST":
        # if not verify_recaptcha():
        #     return render_template(
        #             "register.html",
        #             courses=courses,
        #             error="Please verify that you are not a robot."
        #         )

        full_name = request.form.get("full_name", "").strip()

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

            return redirect(url_for("student_login"))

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




@app.route("/student-dashboard")
def student_dashboard():

    if "student_id" not in session:
        return redirect(url_for("student_login"))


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
            return redirect(url_for("student_login"))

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

        # Fetch application status history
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

        # Fetch student notifications
        cursor.execute("""
            SELECT
                notification_id,
                message,
                is_read,
                created_at
            FROM notifications
            WHERE student_id = %s
            ORDER BY created_at DESC
        """, (student_id,))

        notifications = cursor.fetchall()

        # Count unread notifications
        cursor.execute("""
            SELECT COUNT(*) AS unread_count
            FROM notifications
            WHERE student_id = %s
            AND is_read = FALSE
        """, (student_id,))

        unread_result = cursor.fetchone()
        unread_count = unread_result["unread_count"]

        return render_template(
            "student_dashboard.html",
            student_name=application_details["full_name"],
            application_no=application_details["application_no"],
            application_details=application_details,
            student_profile=student_profile,
            profile_image=application_details["profile_image"],
            status_history=status_history,
            application_status=application_details["status"],
            notifications=notifications,
            unread_count=unread_count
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
        return redirect(url_for("student_login"))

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
            return redirect(url_for("student_login"))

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
        return redirect(url_for("student_login"))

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
        return redirect(url_for("student_login"))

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
        return redirect(url_for("student_login"))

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
        return redirect(url_for("student_login"))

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



@app.route("/student-mark-notification-read/<int:notification_id>",
           methods=["POST"])
def student_mark_notification_read(notification_id):

    if "student_id" not in session:
        flash("Please login first!", "warning")
        return redirect(url_for("login"))

    if session.get("must_change_password"):
        return redirect(url_for("change_password"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE notifications
            SET is_read = TRUE
            WHERE notification_id = %s
            AND student_id = %s
        """, (
            notification_id,
            session["student_id"]
        ))

        connection.commit()

        if cursor.rowcount > 0:
            flash("Notification marked as read!", "success")

    except Error:

        if connection:
            connection.rollback()

        app.logger.exception("Mark notification as read error")

        flash("Unable to update notification!", "danger")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("student_dashboard") + "#notifications")


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        # =====================================
        # GET LOGIN DETAILS
        # =====================================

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

        # =====================================
        # GOOGLE RECAPTCHA VERIFICATION
        # =====================================

        if not verify_recaptcha():

            app.logger.warning(
                "Admin login blocked: reCAPTCHA verification failed."
            )

            flash(
                "Please complete the reCAPTCHA verification!",
                "danger"
            )

            return redirect(url_for("admin_login"))

        # =====================================
        # DATABASE LOGIN
        # =====================================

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

            # =================================
            # CHECK USERNAME
            # =================================

            if not admin:

                app.logger.warning(
                    "Admin login failed: username not found."
                )

                flash(
                    "Invalid username or password!",
                    "danger"
                )

            # =================================
            # CHECK PASSWORD
            # =================================

            elif not check_password_hash(
                admin["password_hash"], password
            ):

                app.logger.warning(
                    "Admin login failed: password verification failed."
                )

                flash(
                    "Invalid username or password!",
                    "danger"
                )

            # =================================
            # LOGIN SUCCESS
            # =================================

            else:

                session.clear()

                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                flash(
                    "Admin login successful!",
                    "success"
                )

                return redirect(
                    url_for("admin_dashboard")
                )

        except Error:

            app.logger.exception(
                "Admin login database error"
            )

            flash(
                "Database error. Please try again.",
                "danger"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    # =====================================
    # RENDER ADMIN LOGIN PAGE
    # =====================================

    return render_template(
        "admin_login.html",
        debug_template_check="ADMIN LOGIN TEMPLATE CHECK"
    )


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

        # =====================================
        # TOTAL STUDENTS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM students
        """)
        total_students = cursor.fetchone()["total"]

        # =====================================
        # TOTAL APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM applications
        """)
        total_applications = cursor.fetchone()["total"]

        # =====================================
        # PENDING APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM applications
            WHERE status = 'Pending'
        """)
        pending_applications = cursor.fetchone()["total"]

        # =====================================
        # APPROVED APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM applications
            WHERE status = 'Approved'
        """)
        approved_applications = cursor.fetchone()["total"]

        # =====================================
        # REJECTED APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM applications
            WHERE status = 'Rejected'
        """)
        rejected_applications = cursor.fetchone()["total"]

        # =====================================
        # TOTAL COURSES
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM courses
        """)
        total_courses = cursor.fetchone()["total"]

        # =====================================
        # ESTIMATED REVENUE
        # =====================================
        cursor.execute("""
            SELECT
                COALESCE(
                    SUM(
                        COALESCE(c.tuition_fee, 0) +
                        COALESCE(c.admission_fee, 0) +
                        COALESCE(c.other_fee, 0)
                    ),
                    0
                ) AS estimated_revenue
            FROM applications a
            INNER JOIN courses c
                ON a.course_id = c.course_id
            WHERE a.status = 'Approved'
        """)

        estimated_revenue = cursor.fetchone()["estimated_revenue"]

        # =====================================
        # ADMISSION SUCCESS RATE
        # =====================================
        if total_applications > 0:
            admission_success_rate = round(
                (approved_applications / total_applications) * 100,
                1
            )
        else:
            admission_success_rate = 0

        # =====================================
        # AVAILABLE SEATS
        # =====================================
        cursor.execute("""
            SELECT
                COALESCE(
                    SUM(
                        GREATEST(
                            COALESCE(c.seats, 0) -
                            COALESCE(a.approved_count, 0),
                            0
                        )
                    ),
                    0
                ) AS available_seats
            FROM courses c
            LEFT JOIN (
                SELECT
                    course_id,
                    COUNT(*) AS approved_count
                FROM applications
                WHERE status = 'Approved'
                GROUP BY course_id
            ) a
                ON c.course_id = a.course_id
        """)

        available_seats = cursor.fetchone()["available_seats"]

        # =====================================
        # TODAY'S APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM applications
            WHERE DATE(submitted_at) = CURDATE()
        """)

        today_applications = cursor.fetchone()["total"]

        # =====================================
        # MONTHLY APPLICATION STATISTICS
        # =====================================
        cursor.execute("""
            SELECT
                DATE_FORMAT(MIN(submitted_at), '%b %Y') AS month,
                COUNT(*) AS total
            FROM applications
            WHERE submitted_at >= DATE_SUB(
                CURDATE(), INTERVAL 11 MONTH
            )
            GROUP BY
                YEAR(submitted_at),
                MONTH(submitted_at)
            ORDER BY
                YEAR(submitted_at),
                MONTH(submitted_at)
        """)

        monthly_applications = cursor.fetchall()

        # =====================================
        # CURRENT MONTH ADMISSION STATUS
        # =====================================
        cursor.execute("""
            SELECT
                COUNT(*) AS total,

                COALESCE(SUM(CASE
                    WHEN status = 'Approved' THEN 1
                    ELSE 0
                END), 0) AS approved,

                COALESCE(SUM(CASE
                    WHEN status = 'Pending' THEN 1
                    ELSE 0
                END), 0) AS pending,

                COALESCE(SUM(CASE
                    WHEN status = 'Rejected' THEN 1
                    ELSE 0
                END), 0) AS rejected

            FROM applications

            WHERE submitted_at >= DATE_FORMAT(
                CURDATE(), '%Y-%m-01'
            )
            AND submitted_at < DATE_ADD(
                DATE_FORMAT(CURDATE(), '%Y-%m-01'),
                INTERVAL 1 MONTH
            )
        """)

        monthly_status = cursor.fetchone()

        monthly_total = monthly_status["total"]
        monthly_approved = monthly_status["approved"]
        monthly_pending = monthly_status["pending"]
        monthly_rejected = monthly_status["rejected"]

        # =====================================
        # MONTHLY STATUS PERCENTAGES
        # =====================================
        if monthly_total > 0:

            approved_percentage = round(
                (monthly_approved / monthly_total) * 100, 1
            )

            pending_percentage = round(
                (monthly_pending / monthly_total) * 100, 1
            )

            rejected_percentage = round(
                (monthly_rejected / monthly_total) * 100, 1
            )

        else:
            approved_percentage = 0
            pending_percentage = 0
            rejected_percentage = 0

        # =====================================
        # COURSE-WISE APPLICATIONS
        # =====================================
        cursor.execute("""
            SELECT
                c.course_id,
                c.course_name,
                COUNT(a.application_id) AS total
            FROM courses c
            LEFT JOIN applications a
                ON c.course_id = a.course_id
            GROUP BY
                c.course_id,
                c.course_name
            ORDER BY total DESC
        """)

        course_applications = cursor.fetchall()

        # =====================================
        # RECENT APPLICATION STATUS ACTIVITIES
        # =====================================
        cursor.execute("""
            SELECT
                ash.status,
                s.full_name,
                s.application_no,
                ash.remarks,
                ash.updated_at
            FROM application_status_history ash
            INNER JOIN students s
                ON ash.student_id = s.student_id
            ORDER BY ash.updated_at DESC
            LIMIT 10
        """)

        recent_activities = cursor.fetchall()

        # =====================================
        # RENDER ADMIN DASHBOARD
        # =====================================
        return render_template(
            "admin_dashboard.html",

            # Main Statistics
            total_students=total_students,
            total_applications=total_applications,
            pending_applications=pending_applications,
            approved_applications=approved_applications,
            rejected_applications=rejected_applications,
            total_courses=total_courses,

            # Advanced Statistics
            estimated_revenue=estimated_revenue,
            admission_success_rate=admission_success_rate,
            available_seats=available_seats,
            today_applications=today_applications,

            # Monthly Application Statistics
            monthly_applications=monthly_applications,

            # Monthly Progress Rings
            monthly_total=monthly_total,
            monthly_approved=monthly_approved,
            monthly_pending=monthly_pending,
            monthly_rejected=monthly_rejected,

            approved_percentage=approved_percentage,
            pending_percentage=pending_percentage,
            rejected_percentage=rejected_percentage,

            # Other Dashboard Data
            course_applications=course_applications,
            recent_activities=recent_activities
        )

    except Exception as e:

        print("\n========== ADMIN DASHBOARD ERROR ==========")
        print("ERROR:", repr(e))

        import traceback
        traceback.print_exc()

        print("============================================\n")

        session.pop("admin_id", None)

        flash(f"Dashboard Error: {e}", "danger")

        return redirect(url_for("admin_login"))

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

        # =====================================
        # GET ALL COURSES
        # =====================================

        cursor.execute("""
            SELECT
                course_id,
                course_name,
                course_code,
                seats,
                tuition_fee,
                admission_fee,
                other_fee,
                (
                    COALESCE(tuition_fee, 0) +
                    COALESCE(admission_fee, 0) +
                    COALESCE(other_fee, 0)
                ) AS total_fee
            FROM courses
            ORDER BY course_id DESC
        """)

        courses = cursor.fetchall()

        # =====================================
        # COURSE STATISTICS
        # =====================================

        cursor.execute("""
            SELECT
                COUNT(*) AS total_courses,
                COALESCE(SUM(seats), 0) AS total_seats,
                COALESCE(ROUND(AVG(seats), 1), 0) AS average_seats
            FROM courses
        """)

        course_stats = cursor.fetchone()

        # =====================================
        # SEND DATA TO TEMPLATE
        # =====================================

        return render_template(
            "admin_courses.html",
            courses=courses,
            course_stats=course_stats
        )

    except Error:
        app.logger.exception("Admin course loading error")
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
            raise ValueError()

    except ValueError:
        flash("Enter a valid seat number!", "danger")
        return redirect(url_for("admin_courses"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO courses
                (course_name, course_code, seats)
            VALUES (%s, %s, %s)
        """, (course_name, course_code, seats))

        connection.commit()

        flash("Course added successfully!", "success")

    except Error as e:

        if connection:
            connection.rollback()

        if e.errno == 1062:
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

    if not all([course_id, course_name, course_code, seats]):
        flash("All fields are required!", "danger")
        return redirect(url_for("admin_courses"))

    try:
        course_id = int(course_id)
        seats = int(seats)

        if course_id <= 0 or seats <= 0:
            raise ValueError()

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
            SET
                course_name = %s,
                course_code = %s,
                seats = %s
            WHERE course_id = %s
        """, (course_name, course_code, seats, course_id))

        connection.commit()

        if cursor.rowcount == 0:
            flash("Course not found or no changes made!", "warning")
        else:
            flash("Course updated successfully!", "success")

    except Error as e:

        if connection:
            connection.rollback()

        if e.errno == 1062:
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

        cursor.execute("""
            DELETE FROM courses
            WHERE course_id = %s
        """, (course_id,))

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
            "Unable to delete course. It may be linked to applications.",
            "danger"
        )

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_courses"))


# ==========================================
# PUBLIC - CAMPUS GALLERY
# ==========================================

@app.route("/campus-gallery")
def campus_gallery():

    gallery_images = [
        {
            "title": "Campus Building",
            "image": "images/campus/campus-building.jpg",
            "description": "Explore our college campus."
        },
        {
            "title": "Computer Laboratory",
            "image": "images/campus/computer-lab.jpg",
            "description": "Modern computer learning facilities."
        },
        {
            "title": "Library",
            "image": "images/campus/library.jpg",
            "description": "A peaceful place for learning."
        },
        {
            "title": "Classroom",
            "image": "images/campus/classroom.jpg",
            "description": "Comfortable learning environment."
        },
        {
            "title": "Auditorium",
            "image": "images/campus/auditorium.jpg",
            "description": "Events and student activities."
        },
        {
            "title": "Campus Grounds",
            "image": "images/campus/grounds.jpg",
            "description": "Enjoy our campus surroundings."
        }
    ]

    return render_template(
        "campus_gallery.html",
        gallery_images=gallery_images
    )


# ==========================================
# ADMIN PROFILE
# ==========================================

@app.route("/admin-profile")
def admin_profile():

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
                admin_id,
                username,
                profile_image
            FROM admins
            WHERE admin_id = %s
        """, (session["admin_id"],))

        admin = cursor.fetchone()

        if not admin:
            session.clear()
            flash("Admin account not found!", "danger")
            return redirect(url_for("admin_login"))

        return render_template(
            "admin_profile.html",
            admin=admin,
            admin_id=admin["admin_id"],
            admin_username=admin["username"],
            profile_image=admin["profile_image"]
        )

    except Error:

        app.logger.exception("Admin profile loading error")

        flash("Unable to load admin profile!", "danger")

        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# ==========================================
# ADMIN PROFILE PHOTO UPLOAD
# ==========================================

@app.route("/admin-upload-photo", methods=["POST"])
def admin_upload_photo():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    if "profile_image" not in request.files:
        flash("Please select a profile photo!", "warning")
        return redirect(url_for("admin_profile"))

    file = request.files["profile_image"]

    if file.filename == "":
        flash("No image selected!", "warning")
        return redirect(url_for("admin_profile"))

    if not allowed_file(file.filename):
        flash(
            "Only PNG, JPG, JPEG and WEBP images are allowed!",
            "danger"
        )
        return redirect(url_for("admin_profile"))

    connection = None
    cursor = None
    new_filepath = None

    try:
        admin_id = session["admin_id"]

        upload_folder = app.config["UPLOAD_FOLDER"]

        os.makedirs(upload_folder, exist_ok=True)

        original_filename = secure_filename(file.filename)
        extension = original_filename.rsplit(".", 1)[1].lower()

        new_filename = (
            f"admin_{admin_id}_{secrets.token_hex(8)}.{extension}"
        )

        new_filepath = os.path.join(
            upload_folder,
            new_filename
        )

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get existing admin photo
        cursor.execute("""
            SELECT profile_image
            FROM admins
            WHERE admin_id = %s
        """, (admin_id,))

        admin = cursor.fetchone()

        if not admin:
            flash("Admin account not found!", "danger")
            return redirect(url_for("admin_profile"))

        old_image = admin["profile_image"]

        # Save new image
        file.save(new_filepath)

        # Update database
        cursor.execute("""
            UPDATE admins
            SET profile_image = %s
            WHERE admin_id = %s
        """, (new_filename, admin_id))

        connection.commit()

        # Delete old image after successful update
        if old_image:
            old_path = os.path.join(
                upload_folder,
                os.path.basename(old_image)
            )

            if os.path.isfile(old_path):
                os.remove(old_path)

        new_filepath = None

        flash(
            "Admin profile photo updated successfully!",
            "success"
        )

    except Exception:

        if connection:
            connection.rollback()

        if new_filepath and os.path.isfile(new_filepath):
            os.remove(new_filepath)

        app.logger.exception("Admin photo upload error")

        flash("Unable to upload admin profile photo!", "danger")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_profile"))

# ==========================================
# ADMIN SETTINGS
# ==========================================

@app.route("/admin-settings")
def admin_settings():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    return render_template(
        "admin_settings.html",
        admin_id=session["admin_id"],
        admin_username=session.get("admin_username", "Admin")
    )


@app.route("/admin-change-password", methods=["POST"])
def admin_change_password():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    current_password = request.form.get("current_password", "").strip()
    new_password = request.form.get("new_password", "").strip()
    confirm_password = request.form.get("confirm_password", "").strip()

    if not current_password or not new_password or not confirm_password:
        flash("All password fields are required!", "danger")
        return redirect(url_for("admin_settings"))

    if len(new_password) < 8:
        flash("New password must contain at least 8 characters!", "danger")
        return redirect(url_for("admin_settings"))

    if new_password != confirm_password:
        flash("New password and confirm password do not match!", "danger")
        return redirect(url_for("admin_settings"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT password_hash
            FROM admins
            WHERE admin_id = %s
        """, (session["admin_id"],))

        admin = cursor.fetchone()

        if not admin or not check_password_hash(
            admin["password_hash"], current_password
        ):
            flash("Current password is incorrect!", "danger")
            return redirect(url_for("admin_settings"))

        cursor.execute("""
            UPDATE admins
            SET password_hash = %s
            WHERE admin_id = %s
        """, (
            generate_password_hash(new_password),
            session["admin_id"]
        ))

        connection.commit()

        flash("Admin password changed successfully!", "success")

    except Error:
        if connection:
            connection.rollback()

        app.logger.exception("Admin password change error")
        flash("Unable to change password. Please try again!", "danger")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_settings"))
@app.route("/admin-create-account", methods=["POST"])
def admin_create_account():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    confirm_password = request.form.get("confirm_password", "").strip()

    if not username or not password or not confirm_password:
        flash("All fields are required!", "danger")
        return redirect(url_for("admin_settings"))

    if len(username) < 3:
        flash("Username must contain at least 3 characters!", "danger")
        return redirect(url_for("admin_settings"))

    if len(password) < 8:
        flash("Password must contain at least 8 characters!", "danger")
        return redirect(url_for("admin_settings"))

    if password != confirm_password:
        flash("Passwords do not match!", "danger")
        return redirect(url_for("admin_settings"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT admin_id
            FROM admins
            WHERE username = %s
        """, (username,))

        if cursor.fetchone():
            flash("Username already exists!", "danger")
            return redirect(url_for("admin_settings"))

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO admins (username, password_hash)
            VALUES (%s, %s)
        """, (username, password_hash))

        connection.commit()

        flash("New admin account created successfully!", "success")

    except Error:
        if connection:
            connection.rollback()

        app.logger.exception("Admin account creation error")
        flash("Unable to create admin account!", "danger")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_settings"))
@app.route("/admin-accounts")
def admin_accounts():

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
                admin_id,
                username
            FROM admins
            ORDER BY admin_id ASC
        """)

        admins = cursor.fetchall()

        return render_template(
            "admin_accounts.html",
            admins=admins,
            current_admin_id=session["admin_id"]
        )

    except Error:
        app.logger.exception("Admin accounts loading error")
        flash("Unable to load admin accounts!", "danger")
        return redirect(url_for("admin_settings"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/admin-student-logins")
def admin_student_logins():

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Total Registered Students
        cursor.execute("""
            SELECT COUNT(*) AS total_students
            FROM students
        """)
        total_students = cursor.fetchone()["total_students"]

        # Active Student Sessions
        cursor.execute("""
            SELECT COUNT(*) AS active_sessions
            FROM student_login_activity
            WHERE is_active = TRUE
        """)
        active_sessions = cursor.fetchone()["active_sessions"]

        # Total Login Records
        cursor.execute("""
            SELECT COUNT(*) AS total_logins
            FROM student_login_activity
        """)
        total_logins = cursor.fetchone()["total_logins"]

        # Student Login History
        cursor.execute("""
            SELECT
                sla.login_id,
                sla.student_id,
                sla.login_time,
                sla.logout_time,
                sla.is_active,
                s.application_no,
                s.full_name,
                s.email,
                s.phone,
                s.profile_image,
                c.course_name

            FROM student_login_activity AS sla

            JOIN students AS s
                ON sla.student_id = s.student_id

            LEFT JOIN applications AS a
                ON s.student_id = a.student_id

            LEFT JOIN courses AS c
                ON a.course_id = c.course_id

            ORDER BY sla.login_time DESC
            LIMIT 100
        """)

        login_records = cursor.fetchall()

        return render_template(
            "admin_student_logins.html",
            total_students=total_students,
            active_sessions=active_sessions,
            total_logins=total_logins,
            login_records=login_records
        )

    except Error:

        app.logger.exception("Student login monitoring error")
        flash("Unable to load student login details!", "danger")
        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/admin-delete-account/<int:admin_id>", methods=["POST"])
def admin_delete_account(admin_id):

    if "admin_id" not in session:
        flash("Please login as admin!", "warning")
        return redirect(url_for("admin_login"))

    # Prevent deleting the currently logged-in admin
    if admin_id == session["admin_id"]:
        flash("You cannot delete your own admin account!", "danger")
        return redirect(url_for("admin_accounts"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM admins
            WHERE admin_id = %s
        """, (admin_id,))

        if cursor.rowcount == 0:
            flash("Admin account not found!", "warning")
        else:
            connection.commit()
            flash("Admin account deleted successfully!", "success")

    except Error:
        if connection:
            connection.rollback()

        app.logger.exception("Admin account deletion error")
        flash("Unable to delete admin account!", "danger")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_accounts"))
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

        # Create student notification
        notification_message = (
            f"Your application status has been updated to: {new_status}."
        )

        if remarks:
            notification_message += f" Remarks: {remarks}"

        cursor.execute("""
            INSERT INTO notifications
            (student_id, message)
            VALUES (%s, %s)
        """, (
            student_id,
            notification_message[:255]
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

# ==========================================
# ADMIN LOGOUT
# ==========================================

@app.route("/admin-logout")
def admin_logout():

    session.clear()

    flash("Admin logged out successfully!", "success")

    # Redirect to Home Page
    return redirect(url_for("home"))


# ==========================================
# STUDENT LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    connection = None
    cursor = None

    try:
        student_login_id = session.get("student_login_id")

        if student_login_id:

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                UPDATE student_login_activity
                SET
                    logout_time = CURRENT_TIMESTAMP,
                    is_active = FALSE
                WHERE login_id = %s
            """, (student_login_id,))

            connection.commit()

    except Error:

        if connection:
            connection.rollback()

        app.logger.exception("Student logout tracking error")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    # Clear session
    session.clear()

    flash("Student logged out successfully!", "success")

    # Redirect to Home Page
    return redirect(url_for("home"))



# ==========================================
# PUBLIC - EXPLORE COURSES
# ==========================================

@app.route("/explore-courses")
def explore_courses():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                course_id,
                course_name,
                course_code,
                seats,
                tuition_fee,
                admission_fee,
                other_fee
            FROM courses
            ORDER BY course_name
        """)

        courses = cursor.fetchall()

        return render_template(
            "explore_courses.html",
            courses=courses
        )

    except Error:
        app.logger.exception("Explore courses error")
        flash("Unable to load courses.", "danger")
        return redirect(url_for("home"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# PUBLIC - ADMISSION FEE CALCULATOR
# ==========================================

@app.route("/fee-calculator", methods=["GET", "POST"])
def fee_calculator():

    connection = None
    cursor = None

    courses = []
    selected_course = None
    total_fee = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                course_id,
                course_name,
                course_code,
                tuition_fee,
                admission_fee,
                other_fee
            FROM courses
            ORDER BY course_name
        """)

        courses = cursor.fetchall()

        if request.method == "POST":

            course_id = request.form.get("course_id", "").strip()

            try:
                course_id = int(course_id)
            except (ValueError, TypeError):
                flash("Please select a valid course.", "danger")
                return render_template(
                    "fee_calculator.html",
                    courses=courses
                )

            cursor.execute("""
                SELECT
                    course_id,
                    course_name,
                    course_code,
                    tuition_fee,
                    admission_fee,
                    other_fee
                FROM courses
                WHERE course_id = %s
            """, (course_id,))

            selected_course = cursor.fetchone()

            if not selected_course:
                flash("Selected course was not found.", "danger")

            else:
                tuition = Decimal(str(selected_course["tuition_fee"]))
                admission = Decimal(str(selected_course["admission_fee"]))
                other = Decimal(str(selected_course["other_fee"]))

                total_fee = tuition + admission + other

        return render_template(
            "fee_calculator.html",
            courses=courses,
            selected_course=selected_course,
            total_fee=total_fee
        )

    except Error:
        app.logger.exception("Fee calculator error")
        flash("Unable to calculate fees. Please try again.", "danger")
        return redirect(url_for("home"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADMIN - FEE MANAGEMENT
# ==========================================

@app.route("/admin-fees", methods=["GET"])
def admin_fees():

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
                course_id,
                course_name,
                course_code,
                tuition_fee,
                admission_fee,
                other_fee,
                (
                    COALESCE(tuition_fee, 0) +
                    COALESCE(admission_fee, 0) +
                    COALESCE(other_fee, 0)
                ) AS total_fee
            FROM courses
            ORDER BY course_name
        """)
        courses = cursor.fetchall()

        return render_template(
            "admin_fees.html",
            courses=courses
        )

    except Error:
        app.logger.exception("Admin fee management error")
        flash("Unable to load course fees.", "danger")
        return redirect(url_for("admin_dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# ADMIN - UPDATE COURSE FEES
# ==========================================
# ==========================================
# PUBLIC - CAMPUS GALLERY
# ==========================================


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
