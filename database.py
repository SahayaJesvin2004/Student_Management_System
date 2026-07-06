import sqlite3

DATABASE = "students.db"


def get_db_connection():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    return conn


def create_database():

    conn = get_db_connection()
    cursor = conn.cursor()

    # Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students(

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        course TEXT,
        photo TEXT

    )
    """)

    # Admin Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin(

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT

    )
    """)

    # Default Admin
    cursor.execute("SELECT * FROM admin")

    if cursor.fetchone() is None:

        cursor.execute("""
        INSERT INTO admin(username, password)
        VALUES(?, ?)
        """, ("admin", "admin123"))

    conn.commit()
    conn.close()