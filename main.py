"""
FastAPI 애플리케이션 메인 진입점
"""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os

from models import init_db
from routes.releases import router as releases_router
from startup_loader import load_initial_data

# 데이터베이스 초기화
init_db()

# FastAPI 앱 생성
app = FastAPI(
    title="영화 & 게임 출시 예정작 추적 API",
    description="TMDB와 IGDB API를 활용한 출시 예정작 추적 시스템",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(releases_router)

# 서버 시작 시 초기 데이터 로드
@app.on_event("startup")
async def startup_event():
    """서버 시작 시 초기 데이터 로드"""
    await load_initial_data()

# 정적 파일 서빙 (static 폴더가 있으면)
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def read_root():
    """루트 경로 - index.html 반환"""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(
            index_path,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    return {
        "message": "영화 & 게임 출시 예정작 추적 API",
        "docs": "/docs",
        "api": "/api/releases"
    }


@app.get("/health")
async def health_check():
    """헬스 체크"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
