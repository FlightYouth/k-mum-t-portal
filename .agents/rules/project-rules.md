---
trigger: always_on
description: K-MUM-T Portal 프로젝트 필수 운영·개발 규칙 (저장소 구조, 금지 표현, NASA 디자인 시스템, 명칭, 홈/아카이브, ISO 8601·캐시, 검증)
---

# K-MUM-T Portal 프로젝트 규칙

이 저장소(`FlightYouth/k-mum-t-portal`)의 코드, 데이터, 문서를 생성하거나 수정할 때는 아래 규칙을 예외 없이 준수합니다.

## 1. 저장소 구조

- `site/` — 포털 본문, 정적 자산, 데이터, 자동화 스크립트
  - `site/index.html`: 단일 페이지 포털 앱 (NASA 스타일 `86px` 블랙 헤더 + 태극 스웜 로고 + `탐색 ▾` 메가메뉴 + 상시 아카이브 드로어 버튼 + 섹션별 동적 `65.99deg` 히어로 + 독립 `전략 제언` 페이지 + 본문 탭 + 글로벌 푸터)
  - `site/favicon.ico`, `site/favicon.png`, `site/favicon-16.png`, `site/apple-touch-icon.png`: 태극 스웜 로고 기반 파비콘·터치 아이콘 세트
  - `site/assets/`: 로고(`logo-kmumt.png`), 히어로·지도 이미지 (`hero_mumt_tridomain.jpg`, `ukraine_map.webp`, `world_map.png`, `world_map.webp`) 및 외부 차단 이미지 로컬 미러링 자산 (`site/assets/media/*.webp`)
  - `site/data/`:
    - `master_archive.json`: 마스터 검증 아카이브 DB
    - `weekly_reports.json`: ISO 8601 주차별 위클리 리포트 데이터
    - `site_snapshot.json`: 집계 스냅샷 메타데이터
    - `archive_bundle.js`: 로컬 `file://` 미리보기용 자동 생성 폴백 번들
    - `i18n_en.js`: 자동화 파이프라인 데이터 호환용 사전 (UI 미사용)
    - `master_archive.csv`: `build_snapshot.py`가 생성하는 UTF-8-SIG CSV 미러
  - `site/scripts/`:
    - `auto_update_archive.py`: 무료 RSS(해외 전문매체·Google News RSS) 기반 일간 수집, 제외 패턴/단어 경계 관련성 필터, KO/EN 필드 자동 생성
    - `generate_weekly_report.py`: `master_archive.json` 기반 ISO 8601 KO/EN 위클리 리포트 생성 (`curated=True` 주차 보존, 관련성 랭킹·단어 경계 말줄임, `--self-test` 경계 테스트 포함)
    - `validate_archive.py`: 스키마·ID 연속성·중복·허용 값·금지어 무결성 검증
    - `build_snapshot.py`: `site_snapshot.json`, `archive_bundle.js`, `master_archive.csv` 재생성
- `.github/workflows/` — GitHub Actions 자동화 워크플로
  - `quarterly_update.yml`: 매일 UTC 23:23 (KST 08:23) 일간 RSS 자동 수집·검증·스냅샷 빌드·JS 구문 검사·푸시
  - `weekly_report.yml`: 매주 일요일 UTC 23:37 (월요일 KST 08:37) ISO 8601 경계 자가 테스트·주간 리포트 생성·검증·스냅샷 빌드·JS 구문 검사·푸시
  - `monthly_update.yml`: 매월 1일 UTC 00:00 아카이브 검증 및 스냅샷·번들 재생성·푸시

## 2. 금지 표현·심볼 및 제거된 요소

- **`'모기(母機)'` 사용 금지**: 모든 텍스트·데이터·주석·UI에서 `'모기'` / `'모기(母機)'` 표현을 사용하지 않고 반드시 **`'유인 통제기'`**로 표기합니다.
  - `site/scripts/validate_archive.py`는 `'공모기간'` 예외를 제외한 `'모기'` 문자열 포함 여부를 자동 차단합니다.
- **북한 인공기 심볼 금지**: HTML, CSS, JS, SVG, JSON 등 저장소 전 영역에서 **북한 인공기 SVG** 및 **북한 인공기 이모지(U+1F1F0 U+1F1F5)**를 절대 사용하지 않습니다.
- **발표용 매뉴얼 완전 제거 유지**: `site/manual.html`, `#manualOverlay`, `.manual-btn`, 매뉴얼 PDF/문서 링크를 재도입하지 않습니다.
- **상단 전역 영역 필터 바 및 헤더 검색 란 미사용**: 주메뉴 아래 전역 필터 바(`.control-bar` / `#globalDomainPills`)와 상단 헤더 검색 폼(`#headerSearchForm`)을 두지 않습니다.
- **우측 플로팅 아카이브 탭 미사용**: 콘텐츠 겹침 방지를 위해 `#drawerReopenTab` 플로팅 탭 대신 **상단 헤더 우측 `#headerDrawerBtn`**으로 아카이브 드로어를 상시 제공합니다.
- **K 브랜드 배지 미사용**: 상단 `.brand` 영역에는 K 배지 대신 **`./assets/logo-kmumt.png` 태극 스웜 심볼**과 **`한국형 MUM-T`** 텍스트 타이틀만 사용합니다.

## 3. NASA 스타일 디자인 시스템 원칙

- **헤더(`86px`, `#000000`)**: 태극 스웜 로고 + `한국형 MUM-T` 타이틀 + 풀와이드 **`탐색 ▾`** 메가메뉴 토글(`#megaMenuToggleBtn` / `#nasaMegaMenu`) + 한 줄 주요 메뉴(`홈 · 한국형 MUM-T 로드맵 · 핵심 기술 · 주요기종 · 전략 제언 · 아카이브`) + 우측 상시 **`◂ 아카이브 드로어`** 버튼(`#headerDrawerBtn`).
- **무테두리·직각(`0px`)**: 모든 섹션·카드·버튼·입력창의 `border-radius`는 `0px`로 통일하고, 중첩 외곽 박스·그림자를 배제한 풀블리드 오픈 레이아웃과 `1px` 헤어라인으로 구분합니다.
- **홈 명도 교차 리듬 + 독립 섹션 동적 히어로**:
  - 홈(`#panel-home`): 검정(`#000000` 히어로) → 흰색(Weekly Report 기본 펼침 + 오픈 표) → 차콜(`#17171b` 3군·핵심 기술 + 지식지도) → 흰색(주요기종 스포트라이트) → 연회색(`#f6f6f6` 정책·해외 동향 그리드) → 딥슬레이트(`#0d131c` `전략 제언` 페이지 진입 티저) → 검정(`#000000` 푸터).
  - 비-홈 8개 패널(`concept`, `domains`, `tech`, `policy`, `global`, `platforms`, `insight`, `archive`): 기존 `./assets/` 로컬 이미지를 재사용하는 `65.99deg` 방향성 다크 스크림 동적 히어로(`.nasa-sec-hero`)와 `<h1>` 타이틀을 상단에 배치합니다.
- **타이포그래피**: `Pretendard Variable`(`--ff-sans`) + `JetBrains Mono`(`--ff-mono`, 날짜·주차·건수·메타). 데스크톱 기준 Display `h1` `72px` : 본문 `16px`(4.5×). 모노 아이브로우는 최소 `12px`.
- **전문가 모드 단일화**: `state.depth = "expert"` 단일 모드를 유지합니다.

## 4. 브랜드·명칭 기준

- **브랜드명 통일**: 모든 UI·헤더·푸터·`<title>`·메타태그·위클리 KO 필드는 **`한국형 MUM-T`**로 통일합니다(저장소 URL `k-mum-t-portal`, 자산 파일명, 내부 JS 식별자 예외).
- **카테고리 넘버링 제거 & 메뉴↔`<h1>` 1:1 일치**: 헤더, `탐색 ▾` 메가메뉴, 각 페이지 `<h1>`, 푸터에서 `1.`~`7.` 및 `1-1`~`1-7` 번호를 제거하고 `탐색 ▾` 제목과 페이지 `<h1>`을 1:1로 정확히 일치시킵니다.
- **로드맵 탭 명칭 고정**: `data-tab="domains"` 탭과 관련 링크·위클리 리포트에서 로드맵 명칭은 **`한국형 MUM-T 로드맵`**으로 표기합니다.
- **`'현주소'` 표기 금지(로드맵 명칭)**: 네비게이션, 홈 카드, 메가메뉴, 푸터에서 로드맵 탭 명칭으로 `'현주소'`를 사용하지 않습니다(단, `전략 제언` 내 분석 소제목 `현주소 대조`는 허용).

## 5. 홈 화면·전략 제언·아카이브·단일 건수 & ISO 8601 주차

- **홈 화면(`#panel-home`) 필수 유지 요소**:
  - **기본 펼침형 Weekly Report** (`#homeWeeklyStrip`, 초기 `state.weeklyReportOpen = true`, ISO 8601 메타 바 모바일 `<=720px`에서도 항상 노출)
  - **인터랙티브 지식지도** (`#kmapSvg` 및 모바일용 `#kmapMobile`)
- **독립 `전략 제언` 페이지(`#panel-insight`)**:
  - 5개 토픽 에디토리얼 밴드(좌우 교차 `./assets/` 로컬 이미지, 제안형 문체) + 상단 토픽 흐름 바 + 각주(`#NNN`) 클릭 시 **우측 `#evidenceDrawer` 즉시 열기·필터링**.
- **주요기종 비교표**: `#pcatCompareBox` 헤더의 각 기종 사진·명칭은 스크롤 시 `position: sticky`로 상단에 고정 유지합니다.
- **아카이브(`#panel-archive`) 하위 탭 순서 고정**:
  - 반드시 **`위클리 아카이브` > `전체 검증 DB` > `온톨로지 관계망`** (`data-arch-sub`: `weekly` → `db` → `onto`) 순서를 유지합니다.
- **아카이브 건수 단일 기준**: 모든 UI 건수는 `state.archive.length` (또는 `site_snapshot.json` `total_items`) 기반 `.js-archive-count` / `updateDynamicCounts()`로 자동 동기화합니다(`361`/`369`/`217`/`453` 하드코딩 금지).
- **외부 차단 이미지 로컬 미러링**: `media.defense.gov`, `defence.gov.au`, `armyupress.army.mil`, `s.bizhankook.com` 등 차단·불안정 외부 이미지는 `site/assets/media/*.webp` 로컬 자산으로 미러링해 참조합니다.
- **ISO 8601 주차 규칙**: 월~일 수집 기준 · 차주 월요일 발행(`weekCode`, `periodStart`, `periodEnd`, `publishedAt`). 경계 검증 기준: `2026-12-28` → `2026-W52`, `2027-01-04` → `2026-W53`, `2027-01-11` → `2027-W01`.

## 6. 언어 정책 및 캐시 전략

- **UI 한국어 단일 모드**: 포털 화면(`site/index.html`)은 한/영 전환 UI 및 영문 분기 없이 한국어 단일 모드로 유지합니다.
- **데이터 파이프라인 KO/EN 호환성 유지**: `master_archive.json`·`weekly_reports.json`의 기존 영문 필드와 `site/data/i18n_en.js`는 파이프라인 호환을 위해 보존합니다.
- **JSON `fetch` 캐시 무력화 유지**: `loadData()` 등 JSON `fetch` 호출에는 반드시 **`cache: "no-store"`** 옵션과 **`?v=` 캐시 버스팅 쿼리**를 유지합니다.

## 7. 수정 후 필수 검증

코드 또는 데이터 수정 후에는 반드시 아래 검증을 모두 통과해야 합니다.

1. **ISO 8601 경계 테스트 & 아카이브 무결성 검증**:
   ```bash
   python3 site/scripts/generate_weekly_report.py --self-test && python3 site/scripts/validate_archive.py
   ```
2. **스냅샷·번들·CSV 빌드 검증**:
   ```bash
   python3 site/scripts/build_snapshot.py
   ```
3. **JavaScript 구문 검사 (`node --check`)**:
   ```bash
   node --check site/data/archive_bundle.js && node --check site/data/i18n_en.js
   ```
   - `site/index.html` 인라인 `<script>` 블록을 수정한 경우 본문을 추출해 `node --check`로 구문 검사를 수행합니다.
