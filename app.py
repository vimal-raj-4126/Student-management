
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


app = Flask(__name__)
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

            full_name = request.form.get(
                "full_name", ""
            ).strip()

            dob = request.form.get("dob", "")

            email = request.form.get(
                "email", ""
            ).strip().lower()

            phone = request.form.get(
                "phone", ""
            ).strip()

            address = request.form.get(
                "address", ""
            ).strip()

            qualification = request.form.get(
                "qualification", ""
            )

            percentage = request.form.get(
                "percentage", ""
            )

            course_id = request.form.get(
                "course_id", ""
            )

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

            # Generate unique application number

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

            # Initial password = Student full name

            password_hash = generate_password_hash(
                full_name
            )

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

        password = request.form.get(
            "password", ""
        )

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

                return redirect(
                    url_for("student_dashboard")
                )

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

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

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

            password_hash = generate_password_hash(
                new_password
            )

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

            return redirect(
                url_for("student_dashboard")
            )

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

        email = request.form.get(
            "email", ""
        ).strip()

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

                session["reset_student_id"] = (
                    student["student_id"]
                )

                return redirect(
                    url_for("reset_password")
                )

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
        return redirect(
            url_for("forgot_password")
        )

    if request.method == "POST":

        new_password = request.form.get(
            "new_password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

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

            password_hash = generate_password_hash(
                new_password
            )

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

            return redirect(
                url_for("login")
            )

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
            "created_at": application_details["created_at"]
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


# ==========================================
# ADMIN LOGIN
# ==========================================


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

                flash(
                    "Invalid username or password!",
                    "danger"
                )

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

        app.logger.exception(
            "Admin application management error"
        )

        flash(
            "Unable to load applications!",
            "danger"
        )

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

        cursor.execute("""
            SELECT COUNT(*) AS total_students
            FROM students
        """)
        total_students = cursor.fetchone()["total_students"]

        cursor.execute("""
            SELECT COUNT(*) AS total_applications
            FROM applications
        """)
        total_applications = cursor.fetchone()["total_applications"]

        cursor.execute("""
            SELECT COUNT(*) AS pending_applications
            FROM applications
            WHERE status = 'Pending'
        """)
        pending_applications = cursor.fetchone()["pending_applications"]

        cursor.execute("""
            SELECT COUNT(*) AS approved_applications
            FROM applications
            WHERE status = 'Approved'
        """)
        approved_applications = cursor.fetchone()["approved_applications"]

        cursor.execute("""
            SELECT COUNT(*) AS rejected_applications
            FROM applications
            WHERE status = 'Rejected'
        """)
        rejected_applications = cursor.fetchone()["rejected_applications"]

        return render_template(
            "admin_dashboard.html",
            total_students=total_students,
            total_applications=total_applications,
            pending_applications=pending_applications,
            approved_applications=approved_applications,
            rejected_applications=rejected_applications
        )

    except Error:

        app.logger.exception("Admin dashboard error")

        flash(
            "Unable to load dashboard!",
            "danger"
        )

        return redirect(url_for("admin_login"))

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

        app.logger.exception(
            "Application status update error"
        )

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
