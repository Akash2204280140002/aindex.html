import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///restaurant_platform.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LICENSE_CRON_MINUTES = int(os.getenv("LICENSE_CRON_MINUTES", "5"))
