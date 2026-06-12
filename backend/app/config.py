from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]  # satelit_mockup/


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://ews:ews_dev_password@localhost:55432/ews_mockup"
    cdse_username: str = ""
    cdse_password: str = ""
    gee_service_account_json: str = ""
    gee_project_id: str = ""
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # When real satellite data sources are not reachable/authenticated yet
    # (Copernicus / Earth Engine / Himawari S3 + satpy), the pipeline falls
    # back to seeded-but-realistic synthetic data so the rest of the system
    # (baseline, detection, dashboard) can be developed and demoed end-to-end.
    use_synthetic_tropomi: bool = True
    use_synthetic_himawari: bool = True

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"), env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()
