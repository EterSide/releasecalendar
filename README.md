# 🎬 Release Calendar / 출시 캘린더

영화, 게임, TV 프로그램의 출시 예정작을 한눈에 볼 수 있는 캘린더 애플리케이션입니다.

TMDB(The Movie Database)와 IGDB(Internet Game Database) API를 활용하여 최신 출시 정보를 제공합니다.

![Release Calendar](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

## ✨ 주요 기능

- 📅 **월간 캘린더 뷰**: 날짜별 출시 예정작을 한눈에 확인
- 🎬 **영화**: TMDB API를 통한 영화 출시 정보
- 🎮 **게임**: IGDB API를 통한 게임 출시 정보
- 📺 **TV 프로그램**: TMDB API를 통한 TV 프로그램 방영 정보
- 🔄 **자동 캐싱**: 데이터베이스 캐싱으로 빠른 응답 속도
- 📱 **반응형 디자인**: 모바일, 태블릿, 데스크톱 모두 지원

## 🛠️ 기술 스택

### Backend
- **FastAPI**: 고성능 웹 프레임워크
- **SQLAlchemy**: ORM 및 데이터베이스 관리
- **SQLite**: 로컬 데이터베이스
- **HTTPX**: 비동기 HTTP 클라이언트

### Frontend
- **Vanilla JavaScript**: 프레임워크 없는 순수 JavaScript
- **Modern CSS**: CSS Grid, Flexbox, 커스텀 속성
- **Google Fonts**: Inter 폰트 사용

### External APIs
- **TMDB API**: 영화 및 TV 프로그램 정보
- **IGDB API**: 게임 정보
- **Twitch OAuth**: IGDB API 인증

## 📋 요구 사항

- Python 3.8 이상
- TMDB API 키
- IGDB API 자격 증명 (Client ID, Client Secret)

## 🚀 설치 및 실행

### 1. 저장소 클론

```bash
git clone https://github.com/EterSide/releasecalendar.git
cd releasecalendar
```

### 2. 가상환경 생성 및 활성화

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

### 4. 환경 변수 설정

`.env.example` 파일을 `.env`로 복사하고 API 키를 입력합니다:

```env
# Database
DATABASE_URL=sqlite:///./releases.db

# Cache settings
CACHE_TTL_HOURS=24

# TMDB API
TMDB_API_KEY=your_tmdb_api_key_here
TMDB_BASE_URL=https://api.themoviedb.org/3

# IGDB API (Twitch)
IGDB_CLIENT_ID=your_igdb_client_id_here
IGDB_CLIENT_SECRET=your_igdb_client_secret_here
```

#### API 키 발급 방법

**TMDB API**:
1. [TMDB 웹사이트](https://www.themoviedb.org/)에서 계정 생성
2. 설정 → API → API 키 요청
3. 발급받은 API 키를 `.env`에 입력

**IGDB API**:
1. [Twitch Developers](https://dev.twitch.tv/)에서 애플리케이션 등록
2. Client ID와 Client Secret 발급
3. 발급받은 자격 증명을 `.env`에 입력

### 5. 애플리케이션 실행

```bash
python main.py
```

또는

```bash
uvicorn main:app --reload
```

서버가 시작되면 브라우저에서 `http://localhost:8000`으로 접속합니다.

## 📁 프로젝트 구조

```
releasecalendar/
├── api/                      # API 클라이언트
│   ├── tmdb_client.py       # TMDB API 클라이언트
│   ├── igdb_client.py       # IGDB API 클라이언트
│   └── steam_client.py      # Steam API 클라이언트 (선택)
├── routes/                   # API 라우트
│   └── releases.py          # 출시 정보 엔드포인트
├── static/                   # 프론트엔드 정적 파일
│   ├── css/                 # 스타일시트
│   ├── js/                  # JavaScript
│   └── index.html           # 메인 HTML
├── models.py                # 데이터베이스 모델
├── config.py                # 설정 관리
├── main.py                  # 애플리케이션 진입점
├── startup_loader.py        # 초기 데이터 로더
├── requirements.txt         # Python 의존성
└── .env.example            # 환경 변수 예시
```

## 🎯 API 엔드포인트

### 캘린더 데이터
```
GET /api/releases/calendar?year={year}&month={month}&type={type}
```
- `year`: 년도 (예: 2026)
- `month`: 월 (1-12)
- `type`: 타입 (`movie`, `game`, `tv`)

**응답 예시**:
```json
{
  "year": 2026,
  "month": 2,
  "type": "movie",
  "dates": {
    "1": 130,
    "2": 63,
    ...
  },
  "tba_count": 0,
  "tba_preview": []
}
```

### 영화 정보
```
GET /api/releases/movies?year={year}&month={month}&day={day}
```

### 게임 정보
```
GET /api/releases/games?year={year}&month={month}&day={day}
```

### TV 프로그램 정보
```
GET /api/releases/tvshows?year={year}&month={month}&day={day}
```

## 🔧 주요 파일 설명

### Backend

- **`main.py`**: FastAPI 애플리케이션 초기화 및 라우터 등록
- **`models.py`**: SQLAlchemy 모델 정의 (Movie, Game, TVShow)
- **`config.py`**: 환경 변수 및 설정 관리
- **`startup_loader.py`**: 서버 시작 시 자동으로 데이터 로드
- **`routes/releases.py`**: API 엔드포인트 구현

### Frontend

- **`static/index.html`**: 단일 페이지 애플리케이션 HTML
- **`static/js/app.js`**: 캘린더 로직 및 API 통신
- **`static/css/styles.css`**: 메인 스타일시트
- **`static/css/loading.css`**: 로딩 애니메이션 스타일
- **`static/css/tab-styles.css`**: 탭 네비게이션 스타일

## 💡 사용 방법

1. **월 선택**: 상단의 년도/월 선택 드롭다운으로 원하는 시기 선택
2. **타입 선택**: 영화, 게임, TV 탭 중 하나 선택
3. **날짜 클릭**: 캘린더에서 날짜를 클릭하면 상세 정보 확인
4. **네비게이션**: 
   - 이전/다음 달 버튼으로 월 이동
   - "오늘" 버튼으로 현재 월로 이동
   - "뒤로" 버튼으로 캘린더 뷰로 복귀

## 🎨 주요 기능 개선

### 최근 업데이트
- ✅ 스크립트 로딩 방식 개선으로 초기 로딩 문제 해결
- ✅ 상세 페이지 전환 시 이전 데이터 클리어로 UX 개선
- ✅ 로딩 인디케이터 추가
- ✅ 반응형 디자인 개선

## 📝 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다.

## 🙏 감사의 말

- [TMDB](https://www.themoviedb.org/) - 영화 및 TV 프로그램 데이터 제공
- [IGDB](https://www.igdb.com/) - 게임 데이터 제공
- [FastAPI](https://fastapi.tiangolo.com/) - 웹 프레임워크
- [SQLAlchemy](https://www.sqlalchemy.org/) - ORM

## 📧 문의

프로젝트에 대한 문의사항이나 버그 리포트는 [GitHub Issues](https://github.com/EterSide/releasecalendar/issues)에 등록해주세요.

---

Made with ❤️ by EterSide
