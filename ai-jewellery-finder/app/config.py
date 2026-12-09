from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_USER_IMAGES_DIR = Path(r"C:\Users\bkc.acct110\Downloads\Jewellery Images")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Pinecone
    pinecone_api_key: str = ""
    pinecone_index_name: str = "jewellery-clip-index"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    pinecone_namespace: str = "company-catalog"

    # CLIP
    clip_model_name: str = "openai/clip-vit-base-patch32"

    # App
    default_top_k: int = 5
    max_top_k: int = 20
    host: str = "0.0.0.0"
    port: int = 8000

    # Paths
    data_dir: Path = BASE_DIR / "data"
    images_dir: Path = DEFAULT_USER_IMAGES_DIR if DEFAULT_USER_IMAGES_DIR.exists() else (BASE_DIR / "data" / "images")
    catalog_path: Path = BASE_DIR / "data" / "catalog.json"
    static_dir: Path = BASE_DIR / "static"


@lru_cache
def get_settings() -> Settings:
    return Settings()
