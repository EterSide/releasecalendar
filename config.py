"""
애플리케이션 설정
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # TMDB API
    TMDB_API_KEY: str
    TMDB_BASE_URL: str = "https://api.themoviedb.org/3"
    
    # IGDB API (Twitch)
    IGDB_CLIENT_ID: Optional[str] = None
    IGDB_CLIENT_SECRET: Optional[str] = None
    IGDB_BASE_URL: str = "https://api.igdb.com/v4"
    IGDB_TOKEN_URL: str = "https://id.twitch.tv/oauth2/token"
    
    # Database
    DATABASE_URL: str = "sqlite:///./releases.db"
    
    # General
    DEBUG: bool = True
    CACHE_TTL_HOURS: int = 24
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
