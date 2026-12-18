from werkzeug.security import generate_password_hash
from config import Config
import mysql.connector
import getpass

username = "admin"
password = getpass.getpass("Enter Admin Password: ")

if len(password) < 8:
    print("Password must contain at least 8 characters.")
    raise SystemExit

connection = mysql.connector.connect(
    host=Config.MYSQL_HOST,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DATABASE
)

cursor = connection.cursor()

cursor.execute(
    "SELECT admin_id FROM admins WHERE username = %s",
    (username,)
)

if cursor.fetchone():
    print("Admin account already exists.")
else:
    password_hash = generate_password_hash(password)

    cursor.execute(
        """
        INSERT INTO admins (username, password_hash)
        VALUES (%s, %s)
        """,
        (username, password_hash)
    )

    connection.commit()
    print("Admin account created successfully!")

cursor.close()
connection.close()