---
trigger: always_on
description: K-MUM-T Portal 프로젝트 필수 운영·개발 규칙 (저장소 구조, 금지 표현, UI/디자인, 명칭, 홈/아카이브, 이중언어·캐시, 검증)
---

# K-MUM-T Portal 프로젝트 규칙

이 저장소(`FlightYouth/k-mum-t-portal`)의 코드, 데이터, 문서를 생성하거나 수정할 때는 아래 규칙을 예외 없이 준수합니다.

## 1. 저장소 구조

- `site/` — 포털 본문, 정적 자산, 데이터, 자동화 스크립트
  - `site/index.html`: 단일 페이지 포털 앱 (상단 탭 8개, 인라인 `<script>` 포함)
  - `site/manual.html`: 발표용 소개서 및 시연 매뉴얼 슬라이드 (`i18n_en.js` 연동)
  - `site/assets/`: 히어로 및 지도 이미지 (`hero_mumt_tridomain.jpg`, `ukraine_map.webp`, `world_map.png`, `world_map.webp`)
  - `site/data/`:
    - `master_archive.json`: 마스터 검증 아카이브 DB
    - `weekly_reports.json`: 주차별 위클리 리포트 데이터
    - `site_snapshot.json`: 집계 스냅샷 메타데이터
    - `archive_bundle.js`: 로컬 `file://` 미리보기용 자동 생성 폴백 번들
    - `i18n_en.js`: 한→영 UI 및 본문 번역 사전
    - `master_archive.csv`: `build_snapshot.py`가 생성하는 UTF-8-SIG CSV 미러
  - `site/scripts/`:
    - `auto_update_archive.py`: 무료 RSS(해외 전문매체·Google News RSS) 기반 일간 수집 및 KO/EN 필드 자동 생성
    - `generate_weekly_report.py`: `master_archive.json` 기반 KO/EN 위클리 리포트 생성 (`curated=True` 주차 보존)
    - `validate_archive.py`: 스키마·ID 연속성·중복·허용 값·금지어 무결성 검증
    - `build_snapshot.py`: `site_snapshot.json`, `archive_bundle.js`, `master_archive.csv` 재생성
- `.github/workflows/` — GitHub Actions 자동화 워크플로
  - `quarterly_update.yml`: 매일 UTC 23:23 (KST 08:23) 일간 RSS 자동 수집·검증·스냅샷 빌드·푸시
  - `weekly_report.yml`: 매주 일요일 UTC 23:37 (월요일 KST 08:37) 주간 KO/EN 리포트 생성·검증·스냅샷 빌드·푸시
  - `monthly_update.yml`: 매월 1일 UTC 00:00 아카이브 검증 및 스냅샷·번들 재생성·푸시

## 2. 금지 표현 및 심볼

- **`'모기(母機)'` 사용 금지**: 모든 텍스트·데이터·주석·UI에서 `'모기'` / `'모기(母機)'` 표현을 사용하지 않고 반드시 **`'유인 통제기'`**로 표기합니다.
  - `site/scripts/validate_archive.py`는 `'공모기간'` 예외를 제외한 `'모기'` 문자열 포함 여부를 자동 차단합니다.
- **북한 인공기 심볼 금지**: HTML, CSS, JS, SVG, JSON, 매뉴얼 등 저장소 전 영역에서 **북한 인공기 SVG** 및 **북한 인공기 이모지(U+1F1F0 U+1F1F5)**를 절대 사용하지 않습니다.

## 3. UI / 디자인 원칙

- **밝은 중립 고대비 라이트 베이스 (PC 기본)**: PC 화면(`>= 900px`)에서는 밝은 중립 배경(`#F8FAFC`)과 짙은 본문 텍스트(`#0F172A`), 절제된 포인트 컬러(`#1D4ED8`/`#1E3A8A`) 기반의 라이트 모드를 기본 고정하고 `#themeToggleBtn`을 숨깁니다.
- **다크/라이트 전환은 모바일 전용**: 테마 전환 버튼(`#themeToggleBtn`) 및 저장 키(`kmumt_mobile_theme_v2`) 동작은 모바일 뷰포트(`max-width: 899px`) 전용으로 유지합니다.
- **개방형 레이아웃 (외곽 박스 라인 제거)**: 페이지나 주요 섹션을 감싸는 무거운 외곽 테두리·프레임 박스를 두지 않고, 여백과 얇은 구분선(`1px solid var(--hair)`)으로 구분합니다. 내부 소카드·버튼만 가벼운 경계선을 유지합니다.
- **상단 전역 영역 필터 바 미사용**: 상단 주메뉴 아래 전체/공군/육군/해군/합동 필터 바(`.control-bar` / `#globalDomainPills`)를 두지 않고 주메뉴에서 바로 본문이 시작되도록 유지합니다.
- **전문가 모드 단일화**: `state.depth = "expert"` 단일 모드를 유지하며, 입문/전문가 전환 UI를 재도입하지 않습니다.
- **K 브랜드 배지 미사용**: 상단 `.brand` 영역에 K 배지 아이콘을 추가하지 않고 텍스트 타이틀(`K-MUM-T`)만 유지합니다.

## 4. 명칭 기준

- **카테고리 2번 명칭 고정**: `data-tab="domains"` 탭과 관련 링크·매뉴얼·위클리 리포트에서 카테고리 2번은 반드시 **`2. K-MUM-T 로드맵`**으로 표기합니다.
- **`'현주소'` 표기 금지**: 네비게이션, 홈 퀵카드, 매뉴얼, 위클리 리포트 연계 링크 등 전반에서 카테고리 2번 또는 로드맵 명칭으로 `'현주소'`를 사용하지 않습니다.

## 5. 홈 화면 및 7번 아카이브 구조

- **홈 화면(`#panel-home`) 필수 유지 요소**:
  - **기본 펼침형 Weekly Report 영역** (`#homeWeeklyStrip`, 초기 `state.weeklyReportOpen = true`, 필요 시 접기/펼치기 가능)
  - **인터랙티브 지식지도** (`#kmapSvg` 및 모바일용 `#kmapMobile`)
- **탭 7(`#panel-archive`) 하위 탭 순서 고정**:
  - 반드시 **`위클리 아카이브` > `전체 검증 DB` > `온톨로지 관계망`** (`data-arch-sub`: `weekly` → `db` → `onto`) 순서를 유지합니다.

## 6. 언어 정책 및 캐시 전략

- **UI 한국어 단일 모드**: 포털 화면(`site/index.html`, `site/manual.html`)은 한/영 전환 UI 및 영문 분기 없이 한국어 단일 모드로 유지합니다.
- **데이터 파이프라인 KO/EN 호환성 유지**: 자동 수집·리포트 스크립트가 생성하는 `master_archive.json`·`weekly_reports.json`의 기존 영문 필드(`title_en`, `summary_en`, `summary_easy_en`, `summary_easy_detail_en`, 최상위 `en` 객체)와 `site/data/i18n_en.js`는 데이터 호환성을 위해 유지합니다.
- **JSON `fetch` 캐시 무력화 유지**: `site/index.html`의 `loadData()` 등 JSON 데이터(`master_archive.json`, `site_snapshot.json`, `weekly_reports.json`)를 불러오는 `fetch` 호출에는 반드시 **`cache: "no-store"`** 옵션과 **`?v=` 캐시 버스팅 쿼리**를 유지합니다.

## 7. 수정 후 필수 검증

코드 또는 데이터 수정 후에는 반드시 아래 검증을 모두 통과해야 합니다.

1. **아카이브 무결성 검증**:
   ```bash
   python3 site/scripts/validate_archive.py
   ```
2. **스냅샷·번들·CSV 빌드 검증** (데이터 수정 시 동기화 포함):
   ```bash
   python3 site/scripts/build_snapshot.py
   ```
3. **JavaScript 구문 검사 (`node --check`)**:
   ```bash
   node --check site/data/archive_bundle.js && node --check site/data/i18n_en.js
   ```
   - `site/index.html` 또는 `site/manual.html`의 인라인 `<script>` 블록을 수정한 경우 해당 스크립트 본문을 추출해 `node --check`로 구문 검사를 수행합니다.
