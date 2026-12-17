
import os

class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "college-admission-secret-key-change-later"
    )

    MYSQL_HOST = "127.0.0.1"
    MYSQL_USER = "root"
    MYSQL_PASSWORD = "root"
    MYSQL_DATABASE = "college_admission"
