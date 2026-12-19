import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")

    MYSQL_HOST = os.environ.get("MYSQL_HOST")
    MYSQL_USER = os.environ.get("MYSQL_USER")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "college_admission")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 13892))
    MYSQL_SSL_CA = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "ca.pem"
)