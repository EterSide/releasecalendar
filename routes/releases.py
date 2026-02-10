"""
API 라우터 - 출시 예정작 조회
"""
from fastapi import APIRouter, Query, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import json

from models import get_db, Movie, Game, TVShow
from api.tmdb_client import TMDBClient
from api.igdb_client import IGDBClient
from config import settings

router = APIRouter(prefix="/api/releases", tags=["releases"])

# API 클라이언트 인스턴스
tmdb_client = TMDBClient()
igdb_client = IGDBClient()


def apply_movie_sort(movies: List, sort_by: str) -> List:
    """영화 정렬 함수"""
    if sort_by == "date_asc":
        return sorted(movies, key=lambda m: m.release_date or "9999-12-31")
    elif sort_by == "date_desc":
        return sorted(movies, key=lambda m: m.release_date or "0000-00-00", reverse=True)
    elif sort_by == "rating":
        return sorted(movies, key=lambda m: m.vote_average or 0, reverse=True)
    elif sort_by == "popularity":
        return sorted(movies, key=lambda m: m.popularity or 0, reverse=True)
    return movies


def apply_game_sort(games: List, sort_by: str) -> List:
    """게임 정렬 함수"""
    if sort_by == "date_asc":
        return sorted(games, key=lambda g: g.release_date or "9999-12-31")
    elif sort_by == "date_desc":
        return sorted(games, key=lambda g: g.release_date or "0000-00-00", reverse=True)
    elif sort_by == "rating":
        return sorted(games, key=lambda g: g.rating or 0, reverse=True)
    return games


@router.get("/calendar")
async def get_calendar(
    year: int = Query(..., description="년도"),
    month: int = Query(..., description="월 (1-12)"),
    type: str = Query("movie", description="'movie', 'game', 또는 'tv'"),
    db: Session = Depends(get_db)
):
    """
    월간 캘린더 데이터 조회 - 각 날짜별 출시 개수 + TBA 항목
    """
    try:
        from collections import defaultdict
        
        # 해당 월의 날짜가 확정된 데이터 조회
        if type == "movie":
            items = db.query(Movie).filter(
                Movie.release_year == year,
                Movie.release_month == month,
                Movie.is_tba == False
            ).all()
            
            # TBA 항목 조회 (월만 알고 날짜를 모르는 경우)
            tba_items = db.query(Movie).filter(
                Movie.release_year == year,
                Movie.release_month == month,
                Movie.is_tba == True
            ).all()
        elif type == "tv":
            items = db.query(TVShow).filter(
                TVShow.release_year == year,
                TVShow.release_month == month,
                TVShow.is_tba == False
            ).all()
            
            # TBA 항목 조회
            tba_items = db.query(TVShow).filter(
                TVShow.release_year == year,
                TVShow.release_month == month,
                TVShow.is_tba == True
            ).all()
        else:  # game
            items = db.query(Game).filter(
                Game.release_year == year,
                Game.release_month == month,
                Game.is_tba == False
            ).all()
            
            # TBA 항목 조회
            tba_items = db.query(Game).filter(
                Game.release_year == year,
                Game.release_month == month,
                Game.is_tba == True
            ).all()
        
        # 날짜별로 집계
        date_counts = defaultdict(int)
        for item in items:
            # TV는 first_air_date, 영화/게임은 release_date 사용
            date_field = item.first_air_date if type == "tv" else item.release_date
            if date_field:
                # YYYY-MM-DD에서 DD 추출
                try:
                    day = int(date_field.split('-')[2])
                    date_counts[day] += 1
                except (IndexError, ValueError):
                    continue
        
        # 1일부터 31일까지의 딕셔너리로 변환
        calendar_data = {day: date_counts.get(day, 0) for day in range(1, 32)}
        
        # TBA 항목 정보 (샘플 5개만)
        tba_preview = [item.to_dict() for item in tba_items[:5]]
        
        return {
            "year": year,
            "month": month,
            "type": type,
            "dates": calendar_data,
            "tba_count": len(tba_items),
            "tba_preview": tba_preview
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@router.get("/movies")
async def get_movies(
    year: Optional[int] = Query(None, description="년도"),
    month: Optional[int] = Query(None, description="월 (1-12)"),
    day: Optional[int] = Query(None, description="일 (1-31)"),
    sort_by: str = Query("date_asc", description="정렬 (date_asc, date_desc, rating, popularity)"),
    db: Session = Depends(get_db)
):
    """
    월별 출시 예정 영화 조회
    """
    try:
        # 캐시 확인
        cache_ttl = timedelta(hours=settings.CACHE_TTL_HOURS)
        cache_cutoff = datetime.utcnow() - cache_ttl
        
        query = db.query(Movie).filter(Movie.cached_at > cache_cutoff)
        
        if year:
            query = query.filter(Movie.release_year == year)
        if month:
            query = query.filter(Movie.release_month == month)
        if day:
            # 날짜 문자열로 필터링
            date_str = f"{year:04d}-{month:02d}-{day:02d}" if year and month else None
            if date_str:
                query = query.filter(Movie.release_date == date_str)
        
        cached_movies = query.all()
        
        # 정렬 적용
        cached_movies = apply_movie_sort(cached_movies, sort_by)
        
        # 캐시가 있으면 반환
        if cached_movies:
            return {
                "source": "cache",
                "count": len(cached_movies),
                "movies": [movie.to_dict() for movie in cached_movies]
            }
        
        # 캐시가 없으면 API 호출
        movies_data = await tmdb_client.get_upcoming_movies(year=year, month=month)
        
        # 데이터베이스에 저장
        saved_movies = []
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
            
            if existing_movie:
                # 업데이트
                existing_movie.title = movie_data.get("title")
                existing_movie.original_title = movie_data.get("original_title")
                existing_movie.overview = movie_data.get("overview")
                existing_movie.poster_path = movie_data.get("poster_path")
                existing_movie.backdrop_path = movie_data.get("backdrop_path")
                existing_movie.release_date = release_date
                existing_movie.release_year = release_year
                existing_movie.release_month = release_month
                existing_movie.is_tba = is_tba
                existing_movie.popularity = movie_data.get("popularity")
                existing_movie.vote_average = movie_data.get("vote_average")
                existing_movie.vote_count = movie_data.get("vote_count")
                existing_movie.cached_at = datetime.utcnow()
                saved_movies.append(existing_movie)
            else:
                # 새로 생성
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
                saved_movies.append(new_movie)
        
        db.commit()
        
        # day 파라미터가 있으면 해당 날짜로 필터링
        if day and year and month:
            date_str = f"{year:04d}-{month:02d}-{day:02d}"
            saved_movies = [m for m in saved_movies if m.release_date == date_str]
        
        # 정렬 적용
        saved_movies = apply_movie_sort(saved_movies, sort_by)
        
        return {
            "source": "api",
            "count": len(saved_movies),
            "movies": [movie.to_dict() for movie in saved_movies]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/games")
async def get_games(
    year: Optional[int] = Query(None, description="년도"),
    month: Optional[int] = Query(None, description="월 (1-12)"),
    day: Optional[int] = Query(None, description="일 (1-31)"),
    sort_by: str = Query("date_asc", description="정렬 (date_asc, date_desc, rating)"),
    db: Session = Depends(get_db)
):
    """
    월별 출시 예정 게임 조회
    """
    try:
        # 캐시 확인
        cache_ttl = timedelta(hours=settings.CACHE_TTL_HOURS)
        cache_cutoff = datetime.utcnow() - cache_ttl
        
        query = db.query(Game).filter(Game.cached_at > cache_cutoff)
        
        if year:
            query = query.filter(Game.release_year == year)
        if month:
            query = query.filter(Game.release_month == month)
        if day:
            # 날짜 문자열로 필터링
            date_str = f"{year:04d}-{month:02d}-{day:02d}" if year and month else None
            if date_str:
                query = query.filter(Game.release_date == date_str)
        
        cached_games = query.all()
        
        # 정렬 적용
        cached_games = apply_game_sort(cached_games, sort_by)
        
        # 캐시가 있으면 반환
        if cached_games:
            return {
                "source": "cache",
                "count": len(cached_games),
                "games": [game.to_dict() for game in cached_games]
            }
        
        # 캐시가 없으면 API 호출
        games_data = await igdb_client.get_upcoming_games(year=year, month=month)
        
        # 데이터베이스에 저장
        saved_games = []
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
            
            if existing_game:
                # 업데이트
                existing_game.name = game_data.get("name")
                existing_game.summary = game_data.get("summary")
                existing_game.cover_url = cover_url
                existing_game.screenshot_url = screenshot_url
                existing_game.release_date = release_date_str
                existing_game.release_year = release_year
                existing_game.release_month = release_month
                existing_game.is_tba = is_tba
                existing_game.platforms = json.dumps(platforms, ensure_ascii=False)
                existing_game.rating = game_data.get("rating")
                existing_game.cached_at = datetime.utcnow()
                saved_games.append(existing_game)
            else:
                # 새로 생성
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
                saved_games.append(new_game)
        
        db.commit()
        
        # day 파라미터가 있으면 해당 날짜로 필터링
        if day and year and month:
            date_str = f"{year:04d}-{month:02d}-{day:02d}"
            saved_games = [g for g in saved_games if g.release_date == date_str]
        
        # 정렬 적용
        saved_games = apply_game_sort(saved_games, sort_by)
        
        return {
            "source": "api",
            "count": len(saved_games),
            "games": [game.to_dict() for game in saved_games]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tvshows")
async def get_tvshows(
    year: Optional[int] = Query(None, description="년도"),
    month: Optional[int] = Query(None, description="월 (1-12)"),
    day: Optional[int] = Query(None, description="일 (1-31)"),
    sort_by: str = Query("date_asc", description="정렬 (date_asc, date_desc, rating, popularity)"),
    db: Session = Depends(get_db)
):
    """
    월별 출시 예정 TV 프로그램 조회
    """
    try:
        # 캐시 확인
        cache_ttl = timedelta(hours=settings.CACHE_TTL_HOURS)
        cache_cutoff = datetime.utcnow() - cache_ttl
        
        query = db.query(TVShow).filter(TVShow.cached_at > cache_cutoff)
        
        if year:
            query = query.filter(TVShow.release_year == year)
        if month:
            query = query.filter(TVShow.release_month == month)
        if day:
            # 날짜 문자열로 필터링
            date_str = f"{year:04d}-{month:02d}-{day:02d}" if year and month else None
            if date_str:
                query = query.filter(TVShow.first_air_date == date_str)
        
        cached_tvshows = query.all()
        
        # 정렬 적용
        if sort_by == "date_asc":
            cached_tvshows = sorted(cached_tvshows, key=lambda t: t.first_air_date or "9999-12-31")
        elif sort_by == "date_desc":
            cached_tvshows = sorted(cached_tvshows, key=lambda t: t.first_air_date or "0000-00-00", reverse=True)
        elif sort_by == "rating":
            cached_tvshows = sorted(cached_tvshows, key=lambda t: t.vote_average or 0, reverse=True)
        elif sort_by == "popularity":
            cached_tvshows = sorted(cached_tvshows, key=lambda t: t.popularity or 0, reverse=True)
        
        # 캐시가 있으면 반환
        if cached_tvshows:
            return {
                "source": "cache",
                "count": len(cached_tvshows),
                "tvshows": [tvshow.to_dict() for tvshow in cached_tvshows]
            }
        
        # 캐시가 없으면 API 호출
        tvshows_data = await tmdb_client.get_upcoming_tvshows(year=year, month=month)
        
        # 데이터베이스에 저장
        saved_tvshows = []
        for tvshow_data in tvshows_data:
            first_air_date = tvshow_data.get("first_air_date")
            release_year = None
            release_month = None
            is_tba = False
            
            if first_air_date:
                try:
                    date_obj = datetime.strptime(first_air_date, "%Y-%m-%d")
                    release_year = date_obj.year
                    release_month = date_obj.month
                except ValueError:
                    is_tba = True
            else:
                is_tba = True
            
            # 기존 TV 프로그램 확인
            existing_tvshow = db.query(TVShow).filter(
                TVShow.tmdb_id == tvshow_data.get("id")
            ).first()
            
            if existing_tvshow:
                # 업데이트
                existing_tvshow.name = tvshow_data.get("name")
                existing_tvshow.original_name = tvshow_data.get("original_name")
                existing_tvshow.overview = tvshow_data.get("overview")
                existing_tvshow.poster_path = tvshow_data.get("poster_path")
                existing_tvshow.backdrop_path = tvshow_data.get("backdrop_path")
                existing_tvshow.first_air_date = first_air_date
                existing_tvshow.release_year = release_year
                existing_tvshow.release_month = release_month
                existing_tvshow.is_tba = is_tba
                existing_tvshow.popularity = tvshow_data.get("popularity")
                existing_tvshow.vote_average = tvshow_data.get("vote_average")
                existing_tvshow.vote_count = tvshow_data.get("vote_count")
                existing_tvshow.cached_at = datetime.utcnow()
                saved_tvshows.append(existing_tvshow)
            else:
                # 새로 생성
                new_tvshow = TVShow(
                    tmdb_id=tvshow_data.get("id"),
                    name=tvshow_data.get("name"),
                    original_name=tvshow_data.get("original_name"),
                    overview=tvshow_data.get("overview"),
                    poster_path=tvshow_data.get("poster_path"),
                    backdrop_path=tvshow_data.get("backdrop_path"),
                    first_air_date=first_air_date,
                    release_year=release_year,
                    release_month=release_month,
                    is_tba=is_tba,
                    popularity=tvshow_data.get("popularity"),
                    vote_average=tvshow_data.get("vote_average"),
                    vote_count=tvshow_data.get("vote_count")
                )
                db.add(new_tvshow)
                saved_tvshows.append(new_tvshow)
        
        db.commit()
        
        # day 파라미터가 있으면 해당 날짜로 필터링
        if day and year and month:
            date_str = f"{year:04d}-{month:02d}-{day:02d}"
            saved_tvshows = [tv for tv in saved_tvshows if tv.first_air_date == date_str]
        
        # 정렬 적용
        if sort_by == "date_asc":
            saved_tvshows = sorted(saved_tvshows, key=lambda t: t.first_air_date or "9999-12-31")
        elif sort_by == "date_desc":
            saved_tvshows = sorted(saved_tvshows, key=lambda t: t.first_air_date or "0000-00-00", reverse=True)
        elif sort_by == "rating":
            saved_tvshows = sorted(saved_tvshows, key=lambda t: t.vote_average or 0, reverse=True)
        elif sort_by == "popularity":
            saved_tvshows = sorted(saved_tvshows, key=lambda t: t.popularity or 0, reverse=True)
        
        return {
            "source": "api",
            "count": len(saved_tvshows),
            "tvshows": [tvshow.to_dict() for tvshow in saved_tvshows]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tba")
async def get_tba_items(
    type: str = Query(..., description="'movie' 또는 'game'"),
    db: Session = Depends(get_db)
):
    """
    날짜 미정(TBA) 작품 조회
    """
    try:
        if type == "movie":
            tba_items = db.query(Movie).filter(Movie.is_tba == True).all()
            return {
                "type": "movie",
                "count": len(tba_items),
                "items": [item.to_dict() for item in tba_items]
            }
        elif type == "game":
            tba_items = db.query(Game).filter(Game.is_tba == True).all()
            return {
                "type": "game",
                "count": len(tba_items),
                "items": [item.to_dict() for item in tba_items]
            }
        else:
            raise HTTPException(status_code=400, detail="type은 'movie' 또는 'game'이어야 합니다")
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
