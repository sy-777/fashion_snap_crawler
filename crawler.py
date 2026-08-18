"""패션 스냅 이미지 크롤러.

성별(M/F) × 계절(1~4) × 스타일(카테고리 코드) 조합별로 스냅 페이지를
스크롤하며 이미지 URL을 수집하고, 다운로드한 뒤 파일명·URL·카테고리를
메타데이터 CSV로 저장합니다.

크롤링 대상 사이트 주소는 .env 파일에서 불러옵니다 (.env.example 참고).
"""

from __future__ import annotations

import os
import time
from itertools import product

import pandas as pd
import requests
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

load_dotenv()

BASE_URL = os.getenv("BASE_URL")
SNAP_PATH = os.getenv("SNAP_PATH")

if not BASE_URL or not SNAP_PATH:
    raise RuntimeError(
        "BASE_URL / SNAP_PATH가 설정되지 않았습니다. "
        ".env.example을 참고하여 .env 파일을 만들어주세요."
    )

IMG_SELECTOR = "img.max-w-full.w-full.absolute"

IMAGE_FOLDER = "images"
METADATA_PATH = "snap_images.csv"
CATEGORY_RANGES_PATH = "snap_category_ranges.csv"

START_NUMBER = 1
TARGET_COUNT_PER_COMBO = 417  # 조합당 목표 이미지 수 (24개 조합 × 417 ≈ 10,008장)
MAX_SCROLL_ATTEMPTS = 300     # 417장을 채우려면 스크롤을 더 많이 시도해야 함
SCROLL_WAIT_SEC = 2.0
STALE_LIMIT = 3

# ==============================
# 코드 ↔ 라벨 매핑
# ==============================
GENDER_MAP = {"M": "남성", "F": "여성"}

SEASON_MAP = {
    "4": "봄",
    "3": "여름",
    "2": "가을",
    "1": "겨울",
}

# 스타일 카테고리 코드 (사이트 개편으로 일부 코드는 더 이상 유효하지 않을 수 있음)
STYLE_MAP = {
    "28": "데일리",
    "21": "데이트",
    "22": "캠퍼스",
}


def build_driver(headless: bool = True) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    return webdriver.Chrome(options=options)


def build_url(gender: str, season: str, style_code: str) -> str:
    return (
        f"{BASE_URL}{SNAP_PATH}"
        f"?seasons={season}&tpos={style_code}&types=USER_SNAP&gf={gender}"
    )


def collect_image_urls(
    driver: webdriver.Chrome,
    url: str,
    target_count: int,
) -> list[str]:
    """페이지를 스크롤하며 목표 수량만큼 이미지 URL을 모읍니다.

    연속으로 새 이미지가 로드되지 않는 스크롤이 STALE_LIMIT회 이어지면
    (더 로드할 콘텐츠가 없다는 뜻이므로) 조기 종료합니다.
    """
    driver.get(url)
    time.sleep(5)

    img_urls: set[str] = set()
    stale_rounds = 0

    for attempt in range(1, MAX_SCROLL_ATTEMPTS + 1):
        if len(img_urls) >= target_count:
            break

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_WAIT_SEC)

        before = len(img_urls)
        for img in driver.find_elements(By.CSS_SELECTOR, IMG_SELECTOR):
            src = img.get_attribute("src")
            if src and src.startswith("http"):
                img_urls.add(src)

        print(f"   스크롤 {attempt}/{MAX_SCROLL_ATTEMPTS} - 누적 {len(img_urls)}장")

        if len(img_urls) == before:
            stale_rounds += 1
            if stale_rounds >= STALE_LIMIT:
                print("   더 이상 새 이미지가 로드되지 않아 스크롤을 중단합니다.")
                break
        else:
            stale_rounds = 0

    return list(img_urls)[:target_count]


def download_images(
    img_urls: list[str],
    category: str,
    gender_label: str,
    season_label: str,
    style_label: str,
    start_number: int,
) -> tuple[list[dict], int]:
    os.makedirs(IMAGE_FOLDER, exist_ok=True)
    records: list[dict] = []
    number = start_number

    for img_url in img_urls:
        file_name = f"img_{number}.jpg"
        file_path = os.path.join(IMAGE_FOLDER, file_name)
        try:
            response = requests.get(img_url, timeout=10)
            response.raise_for_status()
            with open(file_path, "wb") as f:
                f.write(response.content)
            records.append(
                {
                    "img_url": img_url,
                    "file_name": file_name,
                    "category": category,
                    "gender": gender_label,
                    "season": season_label,
                    "style": style_label,
                }
            )
            number += 1
        except requests.exceptions.RequestException as e:
            print(f"   ⚠️ 다운로드 실패 ({img_url}): {e}")

    return records, number


def save_csv(rows: list[dict], path: str) -> None:
    df_new = pd.DataFrame(rows)
    if os.path.exists(path):
        df_existing = pd.read_csv(path, encoding="utf-8-sig")
        df_final = pd.concat([df_existing, df_new], ignore_index=True)
    else:
        df_final = df_new
    df_final.to_csv(path, index=False, encoding="utf-8-sig")


def crawl() -> None:
    genders = list(GENDER_MAP.keys())
    seasons = list(SEASON_MAP.keys())
    styles = list(STYLE_MAP.keys())

    combos = list(product(genders, seasons, styles))
    total_combos = len(combos)

    driver = build_driver(headless=True)
    all_records: list[dict] = []
    category_ranges: list[dict] = []
    number = START_NUMBER

    try:
        for idx, (gender, season, style_code) in enumerate(combos, start=1):
            gender_label = GENDER_MAP[gender]
            season_label = SEASON_MAP[season]
            style_label = STYLE_MAP[style_code]
            category = f"{gender}_{season}_USER_SNAP_{style_code}"
            url = build_url(gender, season, style_code)

            print(f"\n▶ [{idx}/{total_combos}] {gender_label}/{season_label}/{style_label} 수집 시작")

            img_urls = collect_image_urls(driver, url, TARGET_COUNT_PER_COMBO)
            print(f"   총 수집된 이미지: {len(img_urls)}")

            if not img_urls:
                print("   ⚠️ 이미지 없음, 다음 조합으로 이동")
                continue

            category_start = number
            records, number = download_images(
                img_urls, category, gender_label, season_label, style_label, number
            )
            all_records.extend(records)
            category_ranges.append(
                {
                    "category": category,
                    "gender": gender_label,
                    "season": season_label,
                    "style": style_label,
                    "start_number": category_start,
                    "end_number": number - 1,
                }
            )

            # 조합마다 중간 저장 (중단되어도 데이터 보존)
            save_csv(all_records, METADATA_PATH)
            save_csv(category_ranges, CATEGORY_RANGES_PATH)
    finally:
        driver.quit()

    print("\n📌 카테고리별 이미지 번호 범위:")
    for r in category_ranges:
        print(
            f"- {r['category']} ({r['gender']}/{r['season']}/{r['style']}): "
            f"img_{r['start_number']}.jpg ~ img_{r['end_number']}.jpg"
        )

    print(f"\n✅ 크롤링 완료 (총 {len(all_records)}장)")


if __name__ == "__main__":
    crawl()