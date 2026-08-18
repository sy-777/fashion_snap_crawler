# 패션 스냅 이미지 크롤러

패션 커머스 플랫폼의 스냅(SNAP) 게시판에서 성별·계절·스타일 조합별로 코디 이미지를 수집하는 크롤러입니다.

## 소개

스냅 게시판 페이지를 자동 스크롤하며 이미지 URL을 수집하고, 다운로드한 뒤 파일명·URL·카테고리(성별/계절/스타일)를 메타데이터 CSV로 저장합니다. 패션 이미지 분류/추천 모델 학습을 위한 데이터셋 구축을 목적으로 합니다.

## 주요 기능

- 🔍 성별 × 계절 × 스타일 전체 조합 자동 순회 크롤링
- 📜 무한 스크롤 페이지 자동 스크롤 및 이미지 URL 수집
- 🖼️ 이미지 다운로드 및 순차 파일명 부여
- 📊 카테고리별 메타데이터 CSV 저장 (재실행 시 기존 데이터에 이어붙임)
- ⏱️ 조합별 중간 저장으로 중단 시에도 데이터 손실 방지

## 수집 대상

| 구분 | 값 |
|---|---|
| 성별 | 남성(M), 여성(F) |
| 계절 | 봄, 여름, 가을, 겨울 |
| 스타일 | 데일리, 데이트, 캠퍼스 |

성별 × 계절 × 스타일 = 2 × 4 × 3 = **24개 조합**을 순회하며 수집합니다.

## 폴더 구조
```

fashion_snap_crawler/
├── crawler.py
├── requirements.txt
├── .env.example
└── README.md

```

## 설치 및 실행

```bash
# 1. 저장소 클론
git clone <repo-url>
cd fashion_snap_crawler

# 2. 패키지 설치
pip install -r requirements.txt

# 3. 환경변수 설정
cp .env.example .env
# .env를 열어 크롤링 대상 사이트의 BASE_URL, SNAP_PATH를 직접 입력하세요

# 4. Chrome WebDriver 준비
#    Chrome 브라우저와 버전에 맞는 chromedriver가 필요합니다.

# 5. 실행
python crawler.py
```

## 실행 결과

- `images/` 폴더에 `img_1.jpg`, `img_2.jpg`... 형태로 이미지 저장
- `snap_images.csv`에 각 이미지의 `img_url`, `file_name`, `category`, `gender`, `season`, `style` 기록
- `snap_category_ranges.csv`에 조합별 이미지 번호 범위(`start_number` ~ `end_number`) 기록

## 데이터 안내

용량 문제로 `images/` 폴더와 수집된 CSV 파일은 저장소에 포함되어 있지 않습니다.

⚠️ 이 크롤러는 특정 시점의 대상 사이트 구조(URL 파라미터, CSS 선택자)에 의존합니다. 대상 사이트가 이후 페이지를 개편하면서 일부 스타일 카테고리가 더 이상 지원되지 않아, `crawler.py`를 그대로 실행해도 원본과 동일한 데이터가 재현되지 않을 수 있습니다. 코드는 수집 방법론을 보여주기 위함입니다.

이 크롤러로 수집한 이미지에는 저작권이 있는 콘텐츠(사용자 업로드 사진)가 포함되어 있어, 원본 이미지 데이터는 별도로 공개하지 않습니다.

