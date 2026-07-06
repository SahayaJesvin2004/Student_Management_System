from flask import Flask, render_template, request, redirect, session, flash, send_file
from werkzeug.utils import secure_filename
from openpyxl import Workbook
import os
from database import create_database, get_db_connection
from reportlab.platypus import SimpleDocTemplate, Table
from reportlab.lib import colors
from openpyxl import load_workbook
app = Flask(__name__)
app.secret_key = "student_management_secret"
UPLOAD_FOLDER = "static/uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM admin WHERE username=? AND password=?",
            (username, password)
        )

        admin = cursor.fetchone()

        conn.close()

        if admin:

            session["user"] = username

            flash("Login Successful!", "success")

            return redirect("/dashboard")

        else:

            flash("Invalid Username or Password!", "danger")

    return render_template("login.html")

@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if "user" not in session:
        return redirect("/login")
    if request.method == "POST":

        name = request.form["name"]
        age = request.form["age"]
        course = request.form["course"]

        photo = request.files["photo"]

        filename = ""

        if photo.filename != "":
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO students(name, age, course, photo) VALUES (?, ?, ?, ?)",
            (name, age, course, filename)
        )

        conn.commit()
        conn.close()

        flash("Student Added Successfully!", "success")

        return redirect("/students")

    return render_template("add_student.html")

@app.route("/students")
def students():

    if "user" not in session:
        return redirect("/login")

    page = request.args.get("page", 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    search = request.args.get("search", "")

    conn = get_db_connection()
    cursor = conn.cursor()

    if search:

        cursor.execute(
            "SELECT COUNT(*) FROM students WHERE name LIKE ?",
            ('%' + search + '%',)
        )
        total = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT * FROM students
            WHERE name LIKE ?
            LIMIT ? OFFSET ?
            """,
            ('%' + search + '%', per_page, offset)
        )

    else:

        cursor.execute("SELECT COUNT(*) FROM students")
        total = cursor.fetchone()[0]

        cursor.execute(
            "SELECT * FROM students LIMIT ? OFFSET ?",
            (per_page, offset)
        )

    students = cursor.fetchall()

    conn.close()

    total_pages = (total + per_page - 1) // per_page

    return render_template(
        "students.html",
        students=students,
        page=page,
        total_pages=total_pages
    )


@app.route("/delete/<int:id>")
def delete_student(id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM students WHERE id = ?", (id,))

    conn.commit()
    conn.close()

    flash("Student Deleted Successfully!", "danger")

    return redirect("/students")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students WHERE id = ?", (id,))
    student = cursor.fetchone()

    if request.method == "POST":

        name = request.form["name"]
        age = request.form["age"]
        course = request.form["course"]

        filename = student["photo"]

        if "photo" in request.files:

            photo = request.files["photo"]

            if photo.filename != "":

                filename = secure_filename(photo.filename)

                photo.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        filename
                    )
                )

        cursor.execute("""
            UPDATE students
            SET name = ?, age = ?, course = ?, photo = ?
            WHERE id = ?
        """, (name, age, course, filename, id))

        conn.commit()
        conn.close()

        flash("Student Updated Successfully!", "success")

        return redirect("/students")

    conn.close()

    return render_template(
        "edit_student.html",
        student=student
    )
@app.route("/student/<int:id>")
def student_details(id):

    if "user" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students WHERE id = ?", (id,))
    student = cursor.fetchone()

    conn.close()

    return render_template(
        "student_details.html",
        student=student
    )
@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    # Total Students
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    # Average Age
    cursor.execute("SELECT AVG(age) FROM students")
    avg_age = cursor.fetchone()[0]

    if avg_age is None:
        avg_age = 0
    else:
        avg_age = round(avg_age, 1)

    # Total Courses
    cursor.execute("SELECT COUNT(DISTINCT course) FROM students")
    total_courses = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        avg_age=avg_age,
        total_courses=total_courses
    )
@app.route("/import_students", methods=["GET", "POST"])
def import_students():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        file = request.files["excel_file"]

        if file.filename == "":
            flash("Please select an Excel file.", "danger")
            return redirect("/import_students")

        workbook = load_workbook(file)
        sheet = workbook.active

        conn = get_db_connection()
        cursor = conn.cursor()

        for row in sheet.iter_rows(min_row=2, values_only=True):

            name = row[1]
            age = row[2]
            course = row[3]

            photo = ""

            cursor.execute(
                """
                INSERT INTO students(name, age, course, photo)
                VALUES (?, ?, ?, ?)
                """,
                (name, age, course, photo)
            )

        conn.commit()
        conn.close()

        flash("Students Imported Successfully!", "success")

        return redirect("/students")

    return render_template("import_students.html")
@app.route("/export")
def export_students():

    if "user" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()

    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Students"

    ws.append(["ID", "Name", "Age", "Course", "Photo"])

    for student in students:
        ws.append([
            student["id"],
            student["name"],
            student["age"],
            student["course"],
            student["photo"]
        ])

    filename = "students.xlsx"
    wb.save(filename)

    return send_file(
        filename,
        as_attachment=True
    )
@app.route("/export_pdf")
def export_pdf():

    if "user" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()

    conn.close()

    pdf = SimpleDocTemplate("students.pdf")

    data = [["ID", "Name", "Age", "Course"]]

    for student in students:
        data.append([
            student["id"],
            student["name"],
            student["age"],
            student["course"]
        ])

    table = Table(data)

    table.setStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
    ])

    pdf.build([table])

    return send_file(
        "students.pdf",
        as_attachment=True
    )
@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            flash("New passwords do not match.", "danger")
            return redirect("/change_password")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM admin WHERE username=? AND password=?",
            (session["user"], current_password)
        )

        admin = cursor.fetchone()

        if admin:

            cursor.execute(
                "UPDATE admin SET password=? WHERE username=?",
                (new_password, session["user"])
            )

            conn.commit()
            conn.close()

            flash("Password changed successfully!", "success")
            return redirect("/dashboard")

        else:

            conn.close()
            flash("Current password is incorrect.", "danger")

    return render_template("change_password.html")
@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect("/login")

@app.route("/test")
def test():
    return "TEST WORKING"
if __name__ == "__main__":
    create_database()
    app.run(debug=True)