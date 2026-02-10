// 전역 상태
let currentYear = new Date().getFullYear();
let currentMonth = new Date().getMonth() + 1;
let currentType = 'movie'; // 현재 타입 (movie, game, tv)
let currentView = 'calendar'; // 'calendar' 또는 'detail'
let selectedDate = null; // 선택된 날짜 (YYYY-MM-DD)
let isLoading = false; // 로딩 상태

// Placeholder 이미지 (SVG)
const PLACEHOLDER_IMAGE = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="500" height="750"%3E%3Crect width="500" height="750" fill="%23333"/%3E%3Ctext x="50%25" y="50%25" font-family="Arial" font-size="24" fill="%23666" text-anchor="middle" dominant-baseline="middle"%3ENo Image%3C/text%3E%3C/svg%3E';

// HTML 이스케이프 함수 (XSS 방지 및 문법 오류 방지)
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// DOM 로드 후 초기화
document.addEventListener('DOMContentLoaded', () => {
    initializeYearSelect();
    initializeEventListeners();
    initializeRouting();

    // 현재 월로 초기화
    document.getElementById('month-select').value = currentMonth;

    loadCalendar();
});

// 년도 선택 초기화
function initializeYearSelect() {
    const yearSelect = document.getElementById('year-select');
    const startYear = currentYear;
    const endYear = currentYear + 3;

    for (let year = startYear; year <= endYear; year++) {
        const option = document.createElement('option');
        option.value = year;
        option.textContent = `${year}년`;
        if (year === currentYear) {
            option.selected = true;
        }
        yearSelect.appendChild(option);
    }
}

// 이벤트 리스너 초기화
function initializeEventListeners() {
    // 년월 선택
    document.getElementById('year-select').addEventListener('change', (e) => {
        currentYear = parseInt(e.target.value);
        loadCalendar();
    });

    document.getElementById('month-select').addEventListener('change', (e) => {
        currentMonth = parseInt(e.target.value);
        loadCalendar();
    });

    // 이전/다음 달
    document.getElementById('prev-month').addEventListener('click', () => {
        // 2026년 1월 이전으로 못 가게 제한
        if (currentYear === 2026 && currentMonth === 1) {
            return; // 더 이상 뒤로 갈 수 없음
        }

        currentMonth--;
        if (currentMonth < 1) {
            currentMonth = 12;
            currentYear--;
        }
        updateMonthSelect();
        loadCalendar();
    });

    document.getElementById('next-month').addEventListener('click', () => {
        currentMonth++;
        if (currentMonth > 12) {
            currentMonth = 1;
            currentYear++;
        }
        updateMonthSelect();
        loadCalendar();
    });

    // 오늘 버튼
    document.getElementById('today-btn').addEventListener('click', () => {
        const today = new Date();
        currentYear = today.getFullYear();
        currentMonth = today.getMonth() + 1;
        updateMonthSelect();
        loadCalendar();
    });

    // 캘린더 탭 전환
    document.querySelectorAll('.tab-btn').forEach(tab => {
        tab.addEventListener('click', (e) => {
            currentType = e.target.dataset.type;
            document.querySelectorAll('.tab-btn').forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            loadCalendar();
        });
    });

    // 상세 페이지 탭 전환
    document.querySelectorAll('.tab-detail').forEach(tab => {
        tab.addEventListener('click', (e) => {
            currentType = e.target.dataset.type;
            document.querySelectorAll('.tab-detail').forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            loadDateDetail(selectedDate);
        });
    });

    // 뒤로가기 버튼
    document.getElementById('back-btn').addEventListener('click', () => {
        showView('calendar');
    });
}

// 라우팅 초기화
function initializeRouting() {
    window.addEventListener('hashchange', handleRoute);
    handleRoute();
}

// URL 라우팅 처리
function handleRoute() {
    const hash = window.location.hash.slice(1);

    if (hash.startsWith('date/')) {
        const date = hash.replace('date/', '');
        selectedDate = date;
        showView('detail');
        syncDetailTabs(); // 탭 동기화
        loadDateDetail(date);
    } else {
        showView('calendar');
    }
}

// 뷰 전환
function showView(view) {
    currentView = view;

    if (view === 'calendar') {
        document.getElementById('calendar-view').style.display = 'block';
        document.getElementById('date-detail-view').style.display = 'none';
        window.location.hash = '';
    } else {
        document.getElementById('calendar-view').style.display = 'none';
        document.getElementById('date-detail-view').style.display = 'block';
    }
}

// 월 선택 업데이트
function updateMonthSelect() {
    document.getElementById('year-select').value = currentYear;
    document.getElementById('month-select').value = currentMonth;
}

// 캘린더 로드
async function loadCalendar() {
    const loadingEl = document.getElementById('loading-indicator');
    if (loadingEl) loadingEl.style.display = 'flex';

    try {
        // 캘린더 데이터 가져오기
        const response = await fetch(`/api/releases/calendar?year=${currentYear}&month=${currentMonth}&type=${currentType}`);

        if (!response.ok) {
            throw new Error('캘린더 데이터를 가져오는데 실패했습니다');
        }

        const data = await response.json();
        renderCalendar(data.dates);
        renderTBASection(data.tba_count, data.tba_preview);
    } catch (error) {
        showError(error.message);
    } finally {
        if (loadingEl) loadingEl.style.display = 'none';
    }
}

// 캘린더 렌더링
function renderCalendar(dateCounts) {
    const calendarDays = document.getElementById('calendar-days');
    calendarDays.innerHTML = '';

    // 해당 월의 첫 날과 마지막 날
    const firstDay = new Date(currentYear, currentMonth - 1, 1);
    const lastDay = new Date(currentYear, currentMonth, 0);
    const daysInMonth = lastDay.getDate();
    const startDayOfWeek = firstDay.getDay(); // 0 = 일요일

    // 이전 달 빈 칸
    for (let i = 0; i < startDayOfWeek; i++) {
        const emptyDay = document.createElement('div');
        emptyDay.className = 'calendar-day other-month';
        calendarDays.appendChild(emptyDay);
    }

    // 오늘 날짜
    const today = new Date();
    const isCurrentMonth = today.getFullYear() === currentYear && today.getMonth() + 1 === currentMonth;
    const todayDate = today.getDate();

    // 해당 월의 날짜들
    for (let day = 1; day <= daysInMonth; day++) {
        const dayElement = document.createElement('div');
        dayElement.className = 'calendar-day';

        const count = dateCounts[day] || 0;
        const hasReleases = count > 0;

        if (hasReleases) {
            dayElement.classList.add('has-releases');
        }

        if (isCurrentMonth && day === todayDate) {
            dayElement.classList.add('today');
        }

        // 날짜 번호
        const dayNumber = document.createElement('div');
        dayNumber.className = 'day-number';
        dayNumber.textContent = day;
        dayElement.appendChild(dayNumber);

        // 출시 개수
        if (hasReleases) {
            const releases = document.createElement('div');
            releases.className = 'day-releases';

            const countSpan = document.createElement('span');
            countSpan.className = 'release-count has-items';
            countSpan.textContent = currentType === 'movie' ? `🎬 ${count}개` : currentType === 'tv' ? `📺 ${count}개` : `🎮 ${count}개`;
            releases.appendChild(countSpan);

            dayElement.appendChild(releases);
        }

        // 클릭 이벤트
        if (hasReleases) {
            dayElement.addEventListener('click', () => {
                const dateStr = `${currentYear}-${String(currentMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
                window.location.hash = `date/${dateStr}`;
            });
        }

        calendarDays.appendChild(dayElement);
    }
}

// TBA 섹션 렌더링
function renderTBASection(tbaCount, tbaPreview) {
    const tbaSection = document.getElementById('calendar-tba');
    const tbaCountEl = document.getElementById('tba-count');
    const tbaItemsEl = document.getElementById('tba-items');

    if (tbaCount > 0) {
        tbaSection.style.display = 'block';
        tbaCountEl.textContent = tbaCount;

        // TBA 항목 미리보기 (최대 5개)
        const items = tbaPreview.map(item => {
            const title = escapeHtml(item.title || item.name);
            const poster = item.poster_path || item.cover_url || PLACEHOLDER_IMAGE;
            return `
                <div class="tba-item">
                    <img src="${poster}" alt="${title}" class="tba-thumb" onerror="this.src='${PLACEHOLDER_IMAGE}'">
                    <span class="tba-item-title">${title}</span>
                </div>
            `;
        }).join('');


        // "더 보기" 버튼 추가
        const moreButton = tbaCount > 5 ? `
            <div class="tba-item tba-more" onclick="showTBAModal()">
                <div class="tba-more-content">
                    <span class="tba-more-icon">+</span>
                    <span class="tba-more-text">${tbaCount - 5}개 더보기</span>
                </div>
            </div>
        ` : '';

        tbaItemsEl.innerHTML = items + moreButton;
    } else {
        tbaSection.style.display = 'none';
    }
}

// TBA 모달 표시 (추후 구현)
function showTBAModal() {
    alert('TBA 상세 페이지는 추후 구현 예정입니다');
}

// 날짜 상세 페이지 로드
async function loadDateDetail(date) {
    // 즉시 기존 데이터를 지우고 로딩 시작
    clearDetailData();
    showLoading(true);
    hideError();

    try {
        // 날짜 파싱
        const [year, month, day] = date.split('-').map(Number);

        // 제목 설정
        document.getElementById('detail-date').textContent = `${year}년 ${month}월 ${day}일 출시작`;

        // 영화 데이터 로드
        const moviesResponse = await fetch(`/api/releases/movies?year=${year}&month=${month}&day=${day}`);
        const moviesData = await moviesResponse.json();

        // 게임 데이터 로드
        const gamesResponse = await fetch(`/api/releases/games?year=${year}&month=${month}&day=${day}`);
        const gamesData = await gamesResponse.json();

        // TV 프로그램 데이터 로드
        const tvResponse = await fetch(`/api/releases/tvshows?year=${year}&month=${month}&day=${day}`);
        const tvData = await tvResponse.json();

        // 렌더링
        renderDetailMovies(moviesData.movies || []);
        renderDetailGames(gamesData.games || []);
        renderDetailTV(tvData.tvshows || []);

        // 현재 탭에 맞게 표시
        updateDetailTab();
    } catch (error) {
        showError(error.message);
    } finally {
        showLoading(false);
    }
}

// 상세 페이지 데이터 클리어
function clearDetailData() {
    document.getElementById('detail-movies-grid').innerHTML = '';
    document.getElementById('detail-games-grid').innerHTML = '';
    document.getElementById('detail-tv-grid').innerHTML = '';

    // empty 메시지도 숨김
    document.getElementById('detail-movies-empty').style.display = 'none';
    document.getElementById('detail-games-empty').style.display = 'none';
    document.getElementById('detail-tv-empty').style.display = 'none';
}

// 상세 페이지 영화 렌더링
function renderDetailMovies(movies) {
    const grid = document.getElementById('detail-movies-grid');
    const empty = document.getElementById('detail-movies-empty');

    if (movies.length > 0) {
        grid.innerHTML = movies.map(movie => createMovieCard(movie)).join('');
        grid.style.display = 'grid';
        empty.style.display = 'none';
    } else {
        grid.style.display = 'none';
        empty.style.display = 'block';
    }
}

// 상세 페이지 게임 렌더링
function renderDetailGames(games) {
    const grid = document.getElementById('detail-games-grid');
    const empty = document.getElementById('detail-games-empty');

    if (games.length > 0) {
        grid.innerHTML = games.map(game => createGameCard(game)).join('');
        grid.style.display = 'grid';
        empty.style.display = 'none';
    } else {
        grid.style.display = 'none';
        empty.style.display = 'block';
    }
}

// 상세 페이지 TV 프로그램 렌더링
function renderDetailTV(tvshows) {
    const grid = document.getElementById('detail-tv-grid');
    const empty = document.getElementById('detail-tv-empty');

    if (tvshows.length > 0) {
        grid.innerHTML = tvshows.map(tv => createTVCard(tv)).join('');
        grid.style.display = 'grid';
        empty.style.display = 'none';
    } else {
        grid.style.display = 'none';
        empty.style.display = 'block';
    }
}

// 상세 페이지 탭 업데이트
function updateDetailTab() {
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });

    if (currentType === 'movie') {
        document.getElementById('detail-movies-content').classList.add('active');
    } else if (currentType === 'tv') {
        document.getElementById('detail-tv-content').classList.add('active');
    } else {
        document.getElementById('detail-games-content').classList.add('active');
    }
}

// 상세 페이지 탭 버튼 동기화
function syncDetailTabs() {
    document.querySelectorAll('.tab-detail').forEach(tab => {
        if (tab.dataset.type === currentType) {
            tab.classList.add('active');
        } else {
            tab.classList.remove('active');
        }
    });
    updateDetailTab();
}

// 영화 카드 생성
function createMovieCard(movie) {
    const posterUrl = movie.poster_path || PLACEHOLDER_IMAGE;
    const releaseDate = movie.release_date || '미정';
    const rating = movie.vote_average ? movie.vote_average.toFixed(1) : 'N/A';
    const overview = escapeHtml(movie.overview) || '설명이 없습니다.';
    const title = escapeHtml(movie.title);

    return `
        <div class="card">
            <img class="card-image" src="${posterUrl}" alt="${title}" 
                 onerror="this.src='${PLACEHOLDER_IMAGE}'">
            <div class="card-content">
                <h3 class="card-title">${title}</h3>
                <div class="card-meta">
                    <span class="card-date">📅 ${releaseDate}</span>
                    <span class="card-rating">⭐ ${rating}</span>
                </div>
                <p class="card-overview">${overview}</p>
            </div>
        </div>
    `;
}

// 게임 카드 생성
function createGameCard(game) {
    const coverUrl = game.cover_url || PLACEHOLDER_IMAGE;
    const releaseDate = game.release_date || '미정';
    const rating = game.rating ? game.rating.toFixed(1) : 'N/A';
    const summary = escapeHtml(game.summary) || '설명이 없습니다.';
    const name = escapeHtml(game.name);
    const platforms = game.platforms || [];

    const platformBadges = platforms.slice(0, 3).map(platform =>
        `<span class="platform-badge">${escapeHtml(platform)}</span>`
    ).join('');

    return `
        <div class="card">
            <img class="card-image" src="${coverUrl}" alt="${name}"
                 onerror="this.src='${PLACEHOLDER_IMAGE}'">
            <div class="card-content">
                <h3 class="card-title">${name}</h3>
                <div class="card-meta">
                    <span class="card-date">📅 ${releaseDate}</span>
                    <span class="card-rating">⭐ ${rating}</span>
                </div>
                <p class="card-overview">${summary}</p>
                ${platformBadges ? `<div class="card-platforms">${platformBadges}</div>` : ''}
            </div>
        </div>
    `;
}

// TV 프로그램 카드 생성
function createTVCard(tvshow) {
    const posterUrl = tvshow.poster_path || PLACEHOLDER_IMAGE;
    const airDate = tvshow.first_air_date || '미정';
    const rating = tvshow.vote_average ? tvshow.vote_average.toFixed(1) : 'N/A';
    const overview = escapeHtml(tvshow.overview) || '설명이 없습니다.';
    const name = escapeHtml(tvshow.name);

    return `
        <div class="card">
            <img class="card-image" src="${posterUrl}" alt="${name}" 
                 onerror="this.src='${PLACEHOLDER_IMAGE}'">
            <div class="card-content">
                <h3 class="card-title">${name}</h3>
                <div class="card-meta">
                    <span class="card-date">📅 ${airDate}</span>
                    <span class="card-rating">⭐ ${rating}</span>
                </div>
                <p class="card-overview">${overview}</p>
            </div>
        </div>
    `;
}

// 로딩 표시
function showLoading(show) {
    document.getElementById('loading').style.display = show ? 'flex' : 'none';
}

// 에러 표시
function showError(message) {
    const errorEl = document.getElementById('error');
    errorEl.textContent = message;
    errorEl.style.display = 'block';
}

// 에러 숨기기
function hideError() {
    document.getElementById('error').style.display = 'none';
}
