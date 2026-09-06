# from pathlib import Path
# from pydantic_settings import BaseSettings, SettingsConfigDict

# BACKEND_DIR = Path(__file__).resolve().parents[1]
# ENV_FILE = BACKEND_DIR / ".env"


# class Settings(BaseSettings):
#     APP_NAME: str = "JanDrishti AI"
#     SECRET_KEY: str = "change-this-in-development"

#     # SQLite keeps the local/no-Docker setup simple. A PostgreSQL URL can still
#     # be supplied through DATABASE_URL for a production deployment.
#     DATABASE_URL: str = "sqlite:///./jandrishti.db"

#     GEMINI_API_KEY: str = ""
#     GEMINI_MODEL: str = "gemini-2.5-flash"

#     BHASHINI_USER_ID: str = ""
#     BHASHINI_API_KEY: str = ""
#     BHASHINI_PIPELINE_ID: str = "64392f96daac500b55c543cd"
#     BHASHINI_CONFIG_URL: str = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
#     BHASHINI_INFERENCE_URL: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"

#     ADMIN_USERNAME: str = "admin"
#     ADMIN_PASSWORD: str = "jandrishti2024"

#     UPLOAD_DIR: str = "uploads"
#     MAX_UPLOAD_MB: int = 20


#     model_config = SettingsConfigDict(
#         env_file=str(ENV_FILE),
#         extra="ignore",
#     )


# settings = Settings()


# comment 2 - working

# from pathlib import Path
# from pydantic_settings import BaseSettings, SettingsConfigDict

# BACKEND_DIR = Path(__file__).resolve().parents[1]
# ENV_FILE = BACKEND_DIR / ".env"


# class Settings(BaseSettings):
#     APP_NAME: str = "JanDrishti AI"
#     SECRET_KEY: str = "change-this-in-development"

#     # SQLite keeps the local/no-Docker setup simple. A PostgreSQL URL can still
#     # be supplied through DATABASE_URL for a production deployment.
#     DATABASE_URL: str = "sqlite:///./jandrishti.db"

#     GEMINI_API_KEY: str = ""
#     GEMINI_MODEL: str = "gemini-2.5-flash"
#     GEMINI_IMAGE_MODEL: str = ""
#     GEMINI_FALLBACK_MODEL: str = "gemini-2.5-flash"

#     BHASHINI_USER_ID: str = ""
#     BHASHINI_API_KEY: str = ""
#     BHASHINI_PIPELINE_ID: str = "64392f96daac500b55c543cd"
#     BHASHINI_CONFIG_URL: str = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
#     BHASHINI_INFERENCE_URL: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"

#     ADMIN_USERNAME: str = "admin"
#     ADMIN_PASSWORD: str = "jandrishti2024"

#     UPLOAD_DIR: str = "uploads"
#     MAX_UPLOAD_MB: int = 20


#     model_config = SettingsConfigDict(
#         env_file=str(ENV_FILE),
#         extra="ignore",
#     )


# settings = Settings()

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    APP_NAME: str = "JanDrishti AI"
    SECRET_KEY: str = "change-this-in-development"

    # SQLite keeps the local/no-Docker setup simple. A PostgreSQL URL can still
    # be supplied through DATABASE_URL for a production deployment.
    DATABASE_URL: str = "sqlite:///./jandrishti.db"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.6-flash"
    GEMINI_IMAGE_MODEL: str = ""
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash"

    BHASHINI_USER_ID: str = ""
    BHASHINI_API_KEY: str = ""
    BHASHINI_PIPELINE_ID: str = "64392f96daac500b55c543cd"
    BHASHINI_CONFIG_URL: str = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
    BHASHINI_INFERENCE_URL: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"

    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "jandrishti2024"

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 20


    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        extra="ignore",
    )


settings = Settings()
