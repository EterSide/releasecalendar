"""
서버 시작 시 초기 데이터 로드
"""
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session

from models import SessionLocal, Movie, Game
from api.tmdb_client import TMDBClient
from api.igdb_client import IGDBClient
import json


async def load_initial_data():
    """
    서버 시작 시 현재 월과 다음 월의 영화/게임 데이터 미리 로드
    """
    print("[INFO] 초기 데이터 로드 시작...")
    
    db = SessionLocal()
    tmdb_client = TMDBClient()
    igdb_client = IGDBClient()
    
    try:
        # 현재 날짜
        now = datetime.now()
        current_year = now.year
        current_month = now.month
        next_month = current_month + 1 if current_month < 12 else 1
        next_year = current_year if current_month < 12 else current_year + 1
        
        # 현재 월 + 다음 월 영화 데이터 로드
        print(f"[MOVIE] {current_year}년 {current_month}월 영화 데이터 로드 중...")
        await load_movies(db, tmdb_client, current_year, current_month)
        
        print(f"[MOVIE] {next_year}년 {next_month}월 영화 데이터 로드 중...")
        await load_movies(db, tmdb_client, next_year, next_month)
        
        # 현재 월 + 다음 월 게임 데이터 로드
        print(f"[GAME] {current_year}년 {current_month}월 게임 데이터 로드 중...")
        await load_games(db, igdb_client, current_year, current_month)
        
        print(f"[GAME] {next_year}년 {next_month}월 게임 데이터 로드 중...")
        await load_games(db, igdb_client, next_year, next_month)
        
        print("[SUCCESS] 초기 데이터 로드 완료!")
        
    except Exception as e:
        print(f"[ERROR] 초기 데이터 로드 실패: {e}")
    finally:
        db.close()


async def load_movies(db: Session, tmdb_client: TMDBClient, year: int, month: int):
    """영화 데이터 로드"""
    try:
        # DB에 이미 해당 월 데이터가 있는지 확인
        existing_count = db.query(Movie).filter(
            Movie.release_year == year,
            Movie.release_month == month
        ).count()
        
        if existing_count > 0:
            print(f"  [SKIP] {year}년 {month}월 영화 데이터 이미 존재 (개수: {existing_count})")
            return
        
        # API에서 데이터 가져오기
        movies_data = await tmdb_client.get_upcoming_movies(year=year, month=month)
        
        # DB에 저장
        saved_count = 0
        for movie_data in movies_data:
            release_date = movie_data.get("release_date")
            release_year = None
            release_month = None
            is_tba = False
            
            if release_date:
                try:
                    date_obj = datetime.strptime(release_date, "%Y-%m-%d")
                    release_year = date_obj.year
                    release_month = date_obj.month
                except ValueError:
                    is_tba = True
            else:
                is_tba = True
            
            # 기존 영화 확인
            existing_movie = db.query(Movie).filter(
                Movie.tmdb_id == movie_data.get("id")
            ).first()
            
            if not existing_movie:
                new_movie = Movie(
                    tmdb_id=movie_data.get("id"),
                    title=movie_data.get("title"),
                    original_title=movie_data.get("original_title"),
                    overview=movie_data.get("overview"),
                    poster_path=movie_data.get("poster_path"),
                    backdrop_path=movie_data.get("backdrop_path"),
                    release_date=release_date,
                    release_year=release_year,
                    release_month=release_month,
                    is_tba=is_tba,
                    popularity=movie_data.get("popularity"),
                    vote_average=movie_data.get("vote_average"),
                    vote_count=movie_data.get("vote_count")
                )
                db.add(new_movie)
                saved_count += 1
        
        db.commit()
        print(f"  [OK] {year}년 {month}월 영화 {saved_count}개 저장 완료")
        
    except Exception as e:
        print(f"  [ERROR] {year}년 {month}월 영화 로드 실패: {e}")
        db.rollback()


async def load_games(db: Session, igdb_client: IGDBClient, year: int, month: int):
    """게임 데이터 로드"""
    try:
        # DB에 이미 해당 월 데이터가 있는지 확인
        existing_count = db.query(Game).filter(
            Game.release_year == year,
            Game.release_month == month
        ).count()
        
        if existing_count > 0:
            print(f"  [SKIP] {year}년 {month}월 게임 데이터 이미 존재 (개수: {existing_count})")
            return
        
        # API에서 데이터 가져오기
        games_data = await igdb_client.get_upcoming_games(year=year, month=month)
        
        # DB에 저장
        saved_count = 0
        for game_data in games_data:
            first_release_date = game_data.get("first_release_date")
            release_year = None
            release_month = None
            release_date_str = None
            is_tba = False
            
            if first_release_date:
                try:
                    date_obj = datetime.fromtimestamp(first_release_date)
                    release_year = date_obj.year
                    release_month = date_obj.month
                    release_date_str = date_obj.strftime("%Y-%m-%d")
                except (ValueError, OSError):
                    is_tba = True
            else:
                is_tba = True
            
            # 커버 이미지 URL 처리
            cover_url = None
            if game_data.get("cover"):
                cover_path = game_data["cover"].get("url", "")
                if cover_path:
                    cover_url = f"https:{cover_path.replace('t_thumb', 't_cover_big')}"
            
            # 스크린샷 URL 처리
            screenshot_url = None
            if game_data.get("screenshots") and len(game_data["screenshots"]) > 0:
                screenshot_path = game_data["screenshots"][0].get("url", "")
                if screenshot_path:
                    screenshot_url = f"https:{screenshot_path.replace('t_thumb', 't_screenshot_big')}"
            
            # 플랫폼 정보
            platforms = []
            if game_data.get("platforms"):
                platforms = [p.get("name") for p in game_data["platforms"]]
            
            # 기존 게임 확인
            existing_game = db.query(Game).filter(
                Game.igdb_id == game_data.get("id")
            ).first()
            
            if not existing_game:
                new_game = Game(
                    igdb_id=game_data.get("id"),
                    name=game_data.get("name"),
                    summary=game_data.get("summary"),
                    cover_url=cover_url,
                    screenshot_url=screenshot_url,
                    release_date=release_date_str,
                    release_year=release_year,
                    release_month=release_month,
                    is_tba=is_tba,
                    platforms=json.dumps(platforms, ensure_ascii=False),
                    rating=game_data.get("rating")
                )
                db.add(new_game)
                saved_count += 1
        
        db.commit()
        print(f"  [OK] {year}년 {month}월 게임 {saved_count}개 저장 완료")
        
    except Exception as e:
        print(f"  [ERROR] {year}년 {month}월 게임 로드 실패: {e}")
        db.rollback()
