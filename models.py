"""
데이터베이스 모델 정의
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import settings

Base = declarative_base()


class Movie(Base):
    """영화 정보 모델"""
    __tablename__ = "movies"
    
    id = Column(Integer, primary_key=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True)
    title = Column(String(500), nullable=False)
    original_title = Column(String(500))
    overview = Column(Text)
    poster_path = Column(String(500))
    backdrop_path = Column(String(500))
    release_date = Column(String(50))  # YYYY-MM-DD 형식
    release_year = Column(Integer, index=True)
    release_month = Column(Integer, index=True)
    is_tba = Column(Boolean, default=False)  # 날짜 미정 여부
    popularity = Column(Float)
    vote_average = Column(Float)
    vote_count = Column(Integer)
    cached_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """딕셔너리로 변환"""
        return {
            "id": self.tmdb_id,
            "title": self.title,
            "original_title": self.original_title,
            "overview": self.overview,
            "poster_path": f"https://image.tmdb.org/t/p/w500{self.poster_path}" if self.poster_path else None,
            "backdrop_path": f"https://image.tmdb.org/t/p/w1280{self.backdrop_path}" if self.backdrop_path else None,
            "release_date": self.release_date,
            "is_tba": self.is_tba,
            "popularity": self.popularity,
            "vote_average": self.vote_average,
            "vote_count": self.vote_count
        }


class TVShow(Base):
    """TV 프로그램 정보 모델"""
    __tablename__ = "tvshows"
    
    id = Column(Integer, primary_key=True, index=True)
    tmdb_id = Column(Integer, unique=True, index=True)
    name = Column(String(500), nullable=False)
    original_name = Column(String(500))
    overview = Column(Text)
    poster_path = Column(String(500))
    backdrop_path = Column(String(500))
    first_air_date = Column(String(50))  # YYYY-MM-DD 형식
    release_year = Column(Integer, index=True)
    release_month = Column(Integer, index=True)
    is_tba = Column(Boolean, default=False)
    popularity = Column(Float)
    vote_average = Column(Float)
    vote_count = Column(Integer)
    cached_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """딕셔너리로 변환"""
        # 포스터 경로 처리 - 이미 전체 URL이면 그대로, 아니면 TMDB URL 추가
        poster_url = None
        if self.poster_path:
            if self.poster_path.startswith('http'):
                poster_url = self.poster_path
            else:
                poster_url = f"https://image.tmdb.org/t/p/w500{self.poster_path}"
        
        backdrop_url = None
        if self.backdrop_path:
            if self.backdrop_path.startswith('http'):
                backdrop_url = self.backdrop_path
            else:
                backdrop_url = f"https://image.tmdb.org/t/p/w1280{self.backdrop_path}"
        
        return {
            "id": self.tmdb_id,
            "name": self.name,
            "original_name": self.original_name,
            "overview": self.overview,
            "poster_path": poster_url,
            "backdrop_path": backdrop_url,
            "first_air_date": self.first_air_date,
            "is_tba": self.is_tba,
            "popularity": self.popularity,
            "vote_average": self.vote_average,
            "vote_count": self.vote_count
        }



class Game(Base):
    """게임 정보 모델"""
    __tablename__ = "games"
    
    id = Column(Integer, primary_key=True, index=True)
    igdb_id = Column(Integer, unique=True, index=True)
    name = Column(String(500), nullable=False)
    summary = Column(Text)
    cover_url = Column(String(500))
    screenshot_url = Column(String(500))
    release_date = Column(String(50))  # YYYY-MM-DD 형식 또는 타임스탬프
    release_year = Column(Integer, index=True)
    release_month = Column(Integer, index=True)
    is_tba = Column(Boolean, default=False)  # 날짜 미정 여부
    platforms = Column(Text)  # JSON 문자열로 저장
    rating = Column(Float)
    cached_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """딕셔너리로 변환"""
        import json
        return {
            "id": self.igdb_id,
            "name": self.name,
            "summary": self.summary,
            "cover_url": self.cover_url,
            "screenshot_url": self.screenshot_url,
            "release_date": self.release_date,
            "is_tba": self.is_tba,
            "platforms": json.loads(self.platforms) if self.platforms else [],
            "rating": self.rating
        }


# 데이터베이스 엔진 및 세션 생성
# SQLite는 check_same_thread 필요, MySQL은 불필요
connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """데이터베이스 초기화"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """데이터베이스 세션 가져오기"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
