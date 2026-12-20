from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "TerraVida Colombia API"
    api_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    stac_api_url: str = "https://earth-search.aws.element84.com/v1"
    nasa_power_api_url: str = "https://power.larc.nasa.gov/api/temporal/daily/point"
    stac_max_items: int = Field(default=5, ge=1, le=20)
    analysis_max_items: int = Field(default=10, ge=1, le=200)
    analysis_cloud_cover_max: float = Field(default=80.0, ge=0, le=100)
    analysis_download_workers: int = Field(default=8, ge=1, le=16)
    analysis_download_timeout_seconds: float = Field(default=90.0, gt=0, le=300)
    analysis_asset_timeout_seconds: int = 90
    analysis_scene_timeout_seconds: float = Field(default=180.0, gt=0, le=600)
    analysis_use_overview: bool = True
    analysis_target_resolution_m: int = Field(default=40, ge=20, le=100)
    analysis_cache_dir: str = "./cache"
    analysis_result_ttl_seconds: int = Field(default=86_400, gt=0, le=2_592_000)
    export_dir: str = "./exports"
    export_ttl_seconds: int = Field(default=86_400, gt=0, le=2_592_000)
    geodata_dir: str = "./geodata"
    geodata_max_upload_bytes: int = Field(default=50_000_000, gt=0, le=500_000_000)
    geodata_max_extracted_bytes: int = Field(default=200_000_000, gt=0, le=2_000_000_000)
    geodata_max_files: int = Field(default=100, gt=0, le=10_000)
    territorial_dem_enabled: bool = True
    mistral_api_key: str | None = None
    mistral_api_url: str = "https://api.mistral.ai/v1/chat/completions"
    mistral_model: str = "ministral-8b-2512"
    mistral_max_output_tokens: int = Field(default=512, ge=32, le=1024)
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-flash-lite-latest"
    gemini_max_output_tokens: int = Field(default=1024, ge=128, le=2048)
    llm_provider: str = "gemini"
    gemini_enabled: bool = True
    mistral_enabled: bool = False
    admin_check_token: str | None = None
    sqlite_path: str = "./terravid.sqlite3"

    # Resolve the local environment file from this module, not from the
    # process working directory. This keeps `uvicorn --app-dir backend`
    # consistent with running the API from `backend/`.
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def sqlite_file(self) -> Path:
        return Path(self.sqlite_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()

