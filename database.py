import os
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "Sanika@242007")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "hospital_management")


def get_connection():
    """Return an active MySQL connection to the hospital_management database."""
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
    )


def _column_exists(cursor, table_name, column_name):
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s
        """,
        (MYSQL_DATABASE, table_name, column_name),
    )
    return cursor.fetchone()[0] > 0


def _ensure_column(cursor, table_name, column_name, column_def):
    """Add a column to an existing table only if it does not already exist."""
    if not _column_exists(cursor, table_name, column_name):
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")


def initialize_database():
    """Create database, tables, missing columns, and default admin user."""
    con = None
    cursor = None
    try:
        con = mysql.connector.connect(
            host=MYSQL_HOST,
            port=MYSQL_PORT,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
        )
        cursor = con.cursor()

        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS {MYSQL_DATABASE} "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cursor.execute(f"USE {MYSQL_DATABASE}")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100) NOT NULL DEFAULT 'Administrator',
                role VARCHAR(30) NOT NULL DEFAULT 'Admin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                patient_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                age INT NOT NULL,
                gender VARCHAR(20) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                address VARCHAR(255) NOT NULL,
                disease VARCHAR(150) NOT NULL,
                blood_group VARCHAR(10) DEFAULT 'Unknown',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS doctors (
                doctor_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                specialization VARCHAR(100) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                email VARCHAR(120) DEFAULT '',
                salary DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
                availability VARCHAR(100) DEFAULT 'Mon - Sat (9:00 AM - 5:00 PM)',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_id INT NOT NULL,
                doctor_id INT NOT NULL,
                appointment_date DATE NOT NULL,
                appointment_time TIME NOT NULL,
                reason VARCHAR(255) DEFAULT '',
                status VARCHAR(30) NOT NULL DEFAULT 'Scheduled',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE CASCADE,
                FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
            )
        """)

        # Upgrade any pre-existing tables safely
        if _column_exists(cursor, "doctors", "doctor_name") and not _column_exists(cursor, "doctors", "name"):
            cursor.execute("ALTER TABLE doctors CHANGE COLUMN doctor_name name VARCHAR(100) NOT NULL")

        _ensure_column(cursor, "patients", "blood_group", "VARCHAR(10) DEFAULT 'Unknown'")
        _ensure_column(cursor, "patients", "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        cursor.execute("UPDATE patients SET phone = '' WHERE phone IS NULL")
        cursor.execute("ALTER TABLE patients MODIFY COLUMN phone VARCHAR(20) NOT NULL DEFAULT ''")

        _ensure_column(cursor, "doctors", "email", "VARCHAR(120) DEFAULT ''")
        _ensure_column(cursor, "doctors", "availability", "VARCHAR(100) DEFAULT 'Mon - Sat (9:00 AM - 5:00 PM)'")
        _ensure_column(cursor, "doctors", "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        cursor.execute("UPDATE doctors SET phone = '' WHERE phone IS NULL")
        cursor.execute("ALTER TABLE doctors MODIFY COLUMN phone VARCHAR(20) NOT NULL DEFAULT ''")

        _ensure_column(cursor, "appointments", "reason", "VARCHAR(255) DEFAULT ''")
        _ensure_column(cursor, "appointments", "created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        cursor.execute(
            "ALTER TABLE appointments MODIFY COLUMN status VARCHAR(30) NOT NULL DEFAULT 'Scheduled'"
        )

        # Seed default administrator account if missing
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = %s", ("admin",))
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s)
                """,
                ("admin", generate_password_hash("admin123"), "Dr. Admin Staff", "Administrator"),
            )

        con.commit()
        print("Database initialized successfully!")

    except Error as err:
        print(f"Database initialization error: {err}")
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()
