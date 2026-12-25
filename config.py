import os

class Config:

    SECRET_KEY = os.environ.get("SECRET_KEY")

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "root")
    MYSQL_DATABASE = os.environ.get(
    "MYSQL_DATABASE",
    "college_admission"
    )
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))

    MYSQL_SSL_CA = os.environ.get("MYSQL_SSL_CA") or None