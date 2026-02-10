"""
Steam API 클라이언트 (개선 버전)
"""
import httpx
from typing import List, Dict, Optional
from datetime import datetime
import logging
import asyncio

logger = logging.getLogger(__name__)


class SteamClient:
    def __init__(self, api_key: str = None):
        from config import settings
        self.api_key = api_key or settings.STEAM_API_KEY
        self.store_api = "https://store.steampowered.com/api"
        
    async def get_upcoming_games(
        self,
        year: Optional[int] = None,
        month: Optional[int] = None
    ) -> List[Dict]:
        """
        Steam에서 출시 예정 게임 조회 (날짜 필터링)
        """
        try:
            all_games = []
            
            # 1. Featured Categories에서 Coming Soon 가져오기
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{self.store_api}/featuredcategories")
                
                if response.status_code != 200:
                    logger.warning(f"Steam API 실패: {response.status_code}")
                    return []
                
                data = response.json()
                
                # Coming Soon 아이템들
                app_ids = []
                if "coming_soon" in data and "items" in data["coming_soon"]:
                    for item in data["coming_soon"]["items"]:
                        app_id = item.get("id")
                        if app_id:
                            app_ids.append(app_id)
                
                logger.info(f"Steam Coming Soon 게임: {len(app_ids)}개")
                
                # 2. 각 게임의 상세 정보 가져오기 (병렬 처리)
                tasks = [self.get_game_details(app_id) for app_id in app_ids[:100]]  # 최대 100개
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 3. 출시일 필터링
                for game in results:
                    if isinstance(game, dict) and game:
                        release_date = game.get("release_date")
                        
                        # 날짜 필터링
                        if year and month and release_date:
                            try:
                                date_obj = datetime.strptime(release_date, "%Y-%m-%d")
                                if date_obj.year == year and date_obj.month == month:
                                    all_games.append(game)
                            except (ValueError, TypeError):
                                continue
                        elif not year and not month:
                            # 필터 없으면 모두 포함
                            all_games.append(game)
                
                logger.info(f"필터 후: {len(all_games)}개")
                return all_games
        
        except Exception as e:
            logger.error(f"Steam API 오류: {e}")
            return []
    
    async def get_game_details(self, app_id: int) -> Optional[Dict]:
        """
        개별 게임 상세 정보 조회
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.store_api}/appdetails",
                    params={
                        "appids": app_id,
                        "l": "korean",
                        "cc": "kr"
                    }
                )
                
                if response.status_code != 200:
                    return None
                
                data = response.json()
                
                if str(app_id) not in data or not data[str(app_id)].get("success"):
                    return None
                
                game_data = data[str(app_id)]["data"]
                
                # 출시일 정보
                release_info = game_data.get("release_date", {})
                release_date_str = release_info.get("date", "")
                coming_soon = release_info.get("coming_soon", False)
                
                # 출시일 파싱
                release_date = None
                if release_date_str and coming_soon:
                    release_date = self._parse_release_date(release_date_str)
                
                # Coming Soon이 아니면 제외
                if not coming_soon:
                    return None
                
                # 플랫폼
                platforms = []
                platform_data = game_data.get("platforms", {})
                if platform_data.get("windows"):
                    platforms.append("Windows")
                if platform_data.get("mac"):
                    platforms.append("Mac")
                if platform_data.get("linux"):
                    platforms.append("Linux")
                
                return {
                    "id": app_id,
                    "name": game_data.get("name"),
                    "summary": game_data.get("short_description", ""),
                    "cover_url": game_data.get("header_image"),
                    "screenshots": [
                        ss.get("path_full") 
                        for ss in game_data.get("screenshots", [])[:5]
                    ] if game_data.get("screenshots") else [],
                    "release_date": release_date,
                    "is_coming_soon": coming_soon,
                    "platforms": platforms,
                    "genres": [g.get("description", "") for g in game_data.get("genres", [])],
                    "developers": game_data.get("developers", []),
                    "publishers": game_data.get("publishers", []),
                    "metacritic_score": game_data.get("metacritic", {}).get("score"),
                }
        
        except Exception as e:
            logger.debug(f"게임 {app_id} 상세 정보 실패: {e}")
            return None
    
    def _parse_release_date(self, date_str: str) -> Optional[str]:
        """
        Steam 날짜 문자열을 YYYY-MM-DD로 변환
        """
        if not date_str:
            return None
        
        # Steam 날짜 형식들
        formats = [
            "%d %b, %Y",      # "7 Feb, 2026"
            "%b %d, %Y",      # "Feb 7, 2026"
            "%Y-%m-%d",       # "2026-02-07"
            "%B %d, %Y",      # "February 7, 2026"
            "%d %B, %Y",      # "7 February, 2026"
        ]
        
        for fmt in formats:
            try:
                date_obj = datetime.strptime(date_str.strip(), fmt)
                return date_obj.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        # 파싱 실패 - "Q1 2026" 같은 경우
        # 분기나 연도만 있는 경우 해당 분기/연도의 첫날로 설정
        if "Q1" in date_str:
            year = self._extract_year(date_str)
            return f"{year}-01-01" if year else None
        elif "Q2" in date_str:
            year = self._extract_year(date_str)
            return f"{year}-04-01" if year else None
        elif "Q3" in date_str:
            year = self._extract_year(date_str)
            return f"{year}-07-01" if year else None
        elif "Q4" in date_str:
            year = self._extract_year(date_str)
            return f"{year}-10-01" if year else None
        
        return None
    
    def _extract_year(self, text: str) -> Optional[int]:
        """텍스트에서 연도 추출"""
        import re
        match = re.search(r'20\d{2}', text)
        return int(match.group()) if match else None
