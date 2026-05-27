import os


class Settings:
    mongodb_uri: str = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
    mongodb_db_name: str = os.environ.get("MONGODB_DB_NAME", "notebook")
    ai_model: str = os.environ.get("AI_MODEL", "claude-sonnet-4-6")


settings = Settings()
