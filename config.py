
import os

class Config:

    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "admitpro_local_dev_secret_change_later"
    )

    # Local MySQL Configuration
    MYSQL_HOST = "localhost"
    MYSQL_USER = "root"

    # Replace with your actual MySQL root password
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "root")

    MYSQL_DATABASE = "college_admission"
    MYSQL_PORT = 3306

    # Local MySQL does not require SSL
    MYSQL_SSL_CA = None
