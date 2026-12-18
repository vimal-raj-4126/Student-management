import mysql.connector
from werkzeug.security import generate_password_hash
from getpass import getpass
from config import Config

new_password = getpass("Enter new admin password: ")

if len(new_password) < 8:
    print("Password must be at least 8 characters.")
    exit()

confirm_password = getpass("Confirm new password: ")

if new_password != confirm_password:
    print("Passwords do not match!")
    exit()

connection = mysql.connector.connect(
    host=Config.MYSQL_HOST,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DATABASE
)

cursor = connection.cursor()

password_hash = generate_password_hash(new_password)

cursor.execute(
    "UPDATE admins SET password_hash = %s WHERE username = %s",
    (password_hash, "admin")
)

connection.commit()

if cursor.rowcount > 0:
    print("Admin password updated successfully!")
else:
    print("Admin username not found!")

cursor.close()
connection.close()