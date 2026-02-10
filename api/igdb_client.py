"""
IGDB API 클라이언트 (간단 버전, games 엔드포인트 사용)
"""
import httpx
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from config import settings
import logging

logger = logging.getLogger(__name__)


class IGDBClient:
    """IGDB API 클라이언트 (Twitch OAuth 사용)"""
    
    def __init__(self):
        self.base_url = settings.IGDB_BASE_URL
        self.token_url = settings.IGDB_TOKEN_URL
        self.client_id = settings.IGDB_CLIENT_ID
        self.client_secret = settings.IGDB_CLIENT_SECRET
        self.access_token = None
        self.token_expires_at = None
    
    async def _get_access_token(self) -> str:
        """
        Twitch OAuth 토큰 가져오기 (자동 갱신)
        """
        # 토큰이 유효하면 재사용
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at:
                return self.access_token
        
        # 새 토큰 발급
        async with httpx.AsyncClient() as client:
            params = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "client_credentials"
            }
            
            response = await client.post(
                self.token_url,
                params=params,
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()
            
            self.access_token = data["access_token"]
            expires_in = data.get("expires_in", 3600)
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
            
            return self.access_token
    
    async def _make_request(self, endpoint: str, query: str) -> List[Dict]:
        """
        IGDB API 요청 보내기
        """
        if not self.client_id or not self.client_secret:
            # IGDB 설정이 없으면 빈 목록 반환
            return []
        
        token = await self._get_access_token()
        
        async with httpx.AsyncClient() as client:
            headers = {
                "Client-ID": self.client_id,
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }
            
            response = await client.post(
                f"{self.base_url}/{endpoint}",
                headers=headers,
                data=query,
                timeout=15.0
            )
            response.raise_for_status()
            
            return response.json()
    
    async def get_upcoming_games(
        self, 
        year: Optional[int] = None, 
        month: Optional[int] = None,
        limit: int = 500
    ) -> List[Dict]:
        """
        출시 예정 게임 가져오기 (페이지네이션 지원)
        """
        # 현재 날짜 타임스탬프
        now = datetime.now()
        
        # 날짜 범위 설정
        if year and month:
            start_date = datetime(year, month, 1)
            if month == 12:
                end_date = datetime(year + 1, 1, 1)
            else:
                end_date = datetime(year, month + 1, 1)
        elif year:
            start_date = datetime(year, 1, 1)
            end_date = datetime(year + 1, 1, 1)
        else:
            start_date = now
            end_date = datetime(now.year + 2, 12, 31)
        
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        # 페이지네이션으로 모든 게임 가져오기
        all_games = []
        offset = 0
        batch_size = 500
        max_iterations = 10  # 최대 5000개까지
        
        try:
            for iteration in range(max_iterations):
                # IGDB 쿼리 (Apicalypse 문법)
                query = f"""
                fields name, summary, cover.url, screenshots.url, first_release_date, platforms.name, rating;
                where first_release_date >= {start_timestamp} & first_release_date < {end_timestamp};
                sort first_release_date asc;
                limit {batch_size};
                offset {offset};
                """
                
                batch = await self._make_request("games", query)
                
                if not batch:
                    break  # 더 이상 데이터가 없음
                
                all_games.extend(batch)
                logger.info(f"IGDB 게임: offset {offset}에서 {len(batch)}개 가져옴 (총: {len(all_games)}개)")
                
                if len(batch) < batch_size:
                    break  # 마지막 배치
                
                offset += batch_size
                
                # API rate limit 고려
                import asyncio
                await asyncio.sleep(0.1)
            
            logger.info(f"IGDB 총 {len(all_games)}개 게임 발견")
            return all_games
            
        except Exception as e:
            logger.error(f"IGDB API 오류: {e}")
            return all_games  # 지금까지 수집한 데이터라도 반환
    
    async def get_tba_games(self, limit: int = 50) -> List[Dict]:
        """
        날짜 미정 게임 가져오기
        """
        # first_release_date가 null인 게임들
        query = f"""
        fields name, summary, cover.url, screenshots.url, platforms.name, rating;
        where first_release_date = null & category = 0;
        sort rating desc;
        limit {limit};
        """
        
        games = await self._make_request("games", query)
        
        return games
    
    async def search_games(self, search_query: str, limit: int = 20) -> List[Dict]:
        """
        게임 검색
        """
        query = f"""
        search "{search_query}";
        fields name, summary, cover.url, screenshots.url, first_release_date, platforms.name, rating;
        limit {limit};
        """
        
        games = await self._make_request("games", query)
        
        return games
