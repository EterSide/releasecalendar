"""
TMDB API 클라이언트
"""
import httpx
from typing import List, Dict, Optional
from datetime import datetime
from config import settings


class TMDBClient:
    """TMDB API 클라이언트"""
    
    def __init__(self):
        self.base_url = settings.TMDB_BASE_URL
        self.api_key = settings.TMDB_API_KEY
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "accept": "application/json"
        }
    
    async def get_upcoming_movies(
        self, 
        year: Optional[int] = None, 
        month: Optional[int] = None,
        region: str = "KR"
    ) -> List[Dict]:
        """
        출시 예정 영화 가져오기 (discover 엔드포인트 + 페이지네이션)
        
        Args:
            year: 년도 필터
            month: 월 필터
            region: 지역 코드 (기본: KR)
        
        Returns:
            영화 목록
        """
        # 날짜 범위 계산
        if year and month:
            from calendar import monthrange
            last_day = monthrange(year, month)[1]
            start_date = f"{year}-{month:02d}-01"
            end_date = f"{year}-{month:02d}-{last_day}"
        elif year:
            start_date = f"{year}-01-01"
            end_date = f"{year}-12-31"
        else:
            # 현재부터 2년 후까지
            from datetime import datetime
            now = datetime.now()
            start_date = now.strftime("%Y-%m-%d")
            end_date = f"{now.year + 2}-12-31"
        
        all_movies = []
        page = 1
        max_pages = 20  # 최대 20페이지 (페이지당 20개 = 최대 400개)
        
        async with httpx.AsyncClient() as client:
            while page <= max_pages:
                params = {
                    "api_key": self.api_key,
                    "language": "ko-KR",
                    "region": region,
                    "primary_release_date.gte": start_date,
                    "primary_release_date.lte": end_date,
                    "page": page,
                    "sort_by": "primary_release_date.asc"
                }
                
                try:
                    response = await client.get(
                        f"{self.base_url}/discover/movie",
                        params=params,
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    movies = data.get("results", [])
                    if not movies:
                        break  # 더 이상 데이터가 없음
                    
                    all_movies.extend(movies)
                    
                    total_pages = data.get("total_pages", 1)
                    if page >= total_pages:
                        break  # 마지막 페이지
                    
                    page += 1
                    
                except Exception as e:
                    print(f"TMDB API 오류 (페이지 {page}): {e}")
                    break
        
        return all_movies
    
    async def get_upcoming_tvshows(
        self, 
        year: Optional[int] = None, 
        month: Optional[int] = None,
        region: str = "KR"
    ) -> List[Dict]:
        """
        출시 예정 TV 프로그램 가져오기 (discover 엔드포인트 + 페이지네이션)
        
        Args:
            year: 년도 필터
            month: 월 필터
            region: 지역 코드 (기본: KR)
        
        Returns:
            TV 프로그램 목록
        """
        # 날짜 범위 계산
        if year and month:
            from calendar import monthrange
            last_day = monthrange(year, month)[1]
            start_date = f"{year}-{month:02d}-01"
            end_date = f"{year}-{month:02d}-{last_day}"
        elif year:
            start_date = f"{year}-01-01"
            end_date = f"{year}-12-31"
        else:
            # 현재부터 2년 후까지
            from datetime import datetime
            now = datetime.now()
            start_date = now.strftime("%Y-%m-%d")
            end_date = f"{now.year + 2}-12-31"
        
        all_tvshows = []
        page = 1
        max_pages = 20
        
        async with httpx.AsyncClient() as client:
            while page <= max_pages:
                params = {
                    "api_key": self.api_key,
                    "language": "ko-KR",
                    "region": region,
                    "first_air_date.gte": start_date,
                    "first_air_date.lte": end_date,
                    "page": page,
                    "sort_by": "first_air_date.asc"
                }
                
                try:
                    response = await client.get(
                        f"{self.base_url}/discover/tv",
                        params=params,
                        timeout=10.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    
                    tvshows = data.get("results", [])
                    if not tvshows:
                        break
                    
                    all_tvshows.extend(tvshows)
                    
                    total_pages = data.get("total_pages", 1)
                    if page >= total_pages:
                        break
                    
                    page += 1
                    
                except Exception as e:
                    print(f"TMDB TV API 오류 (페이지 {page}): {e}")
                    break
        
        return all_tvshows

    
    async def get_tba_movies(self, region: str = "KR") -> List[Dict]:
        """
        날짜 미정 영화 가져오기 (출시일이 없거나 년도만 있는 경우)
        
        Args:
            region: 지역 코드
        
        Returns:
            TBA 영화 목록
        """
        # TMDB는 명시적인 TBA 엔드포인트가 없으므로
        # 여러 페이지를 조회하고 날짜가 불완전한 항목 필터링
        tba_movies = []
        
        async with httpx.AsyncClient() as client:
            params = {
                "api_key": self.api_key,
                "language": "ko-KR",
                "region": region,
                "page": 1
            }
            
            response = await client.get(
                f"{self.base_url}/movie/upcoming",
                params=params,
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            for movie in data.get("results", []):
                release_date = movie.get("release_date")
                # 날짜가 없거나 불완전한 경우
                if not release_date or release_date == "":
                    tba_movies.append(movie)
        
        return tba_movies
    
    async def search_movies(self, query: str, year: Optional[int] = None) -> List[Dict]:
        """
        영화 검색
        
        Args:
            query: 검색어
            year: 년도 필터 (선택)
        
        Returns:
            영화 목록
        """
        async with httpx.AsyncClient() as client:
            params = {
                "api_key": self.api_key,
                "language": "ko-KR",
                "query": query,
                "page": 1
            }
            
            if year:
                params["year"] = year
            
            response = await client.get(
                f"{self.base_url}/search/movie",
                params=params,
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            return data.get("results", [])
