# -*- coding: utf-8 -*-
"""대한민국 벤처투자 데이터 모듈 - API 연동 및 샘플 데이터"""

import pandas as pd
from typing import Optional

# KVIC API 베이스 URL
KVIC_API_BASE = "https://www.kvic.or.kr/api"


def get_sample_investment_by_year() -> pd.DataFrame:
    """연도별 벤처투자 규모 (조원) - 공식 발표치 기반 샘플"""
    return pd.DataFrame({
        "연도": [2019, 2020, 2021, 2022, 2023, 2024],
        "투자액_조원": [8.2, 9.8, 12.4, 11.2, 10.8, 11.9],
        "투자건수": [3200, 3500, 4200, 4100, 4300, 4697],
        "펀드결성_조원": [7.1, 8.5, 14.2, 12.8, 13.0, 10.6],
    })


def get_sample_investment_by_sector() -> pd.DataFrame:
    """업종별 벤처투자 (2024년 기준, 조원)"""
    return pd.DataFrame({
        "업종": [
            "ICT/소프트웨어",
            "바이오/헬스케어",
            "반도체/전자",
            "콘텐츠/미디어",
            "핀테크",
            "커머스/유통",
            "제조/로봇",
            "에너지/환경",
            "기타",
        ],
        "투자액_조원": [4.2, 2.1, 1.5, 1.0, 0.9, 0.8, 0.6, 0.4, 0.4],
        "전년대비_변동률": [38.0, 12.0, 8.0, -23.7, 5.0, -3.0, 15.0, 22.0, -5.0],
    })


def get_sample_investment_by_stage() -> pd.DataFrame:
    """기업 성장단계별 투자 (2024년, 조원)"""
    return pd.DataFrame({
        "단계": ["초기(3년 이하)", "성장기(3~7년)", "후기(7년 초과)"],
        "투자액_조원": [2.22, 3.36, 6.37],
        "전년대비_변동률": [-17.0, 9.3, 23.3],
    })


def get_sample_regional() -> pd.DataFrame:
    """지역별 신규투자 실적 (한국모태펀드 스타일, 억원)"""
    return pd.DataFrame({
        "지역": [
            "서울", "경기", "인천", "대전", "세종", "충청", "광주", "전라",
            "대구", "경북", "부산", "경남", "강원", "제주",
        ],
        "투자액_억원": [4200, 2800, 450, 320, 180, 290, 210, 180, 250, 190, 380, 270, 95, 85],
    })


def get_sample_quarterly() -> pd.DataFrame:
    """2024년 분기별 벤처투자 (조원)"""
    return pd.DataFrame({
        "분기": ["1분기", "2분기", "3분기", "4분기"],
        "투자액_조원": [2.4, 2.9, 3.3, 3.3],
    })


def fetch_kvic_fund_type(api_key: str, year: Optional[int] = None, fund_type: str = "00") -> Optional[pd.DataFrame]:
    """
    KVIC 펀드현황 API 호출.
    API 키는 공공데이터포털 또는 한국벤처투자에서 발급.
    """
    import requests
    params = {"fundType": fund_type, "of": "1", "key": api_key}
    if year:
        params["year"] = str(year)
    try:
        r = requests.get(f"{KVIC_API_BASE}/fundType", params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return pd.DataFrame(data)
        if isinstance(data, dict) and "data" in data:
            return pd.DataFrame(data["data"])
        return pd.DataFrame(data) if data else None
    except Exception:
        return None


def fetch_kvic_business_type(api_key: str, b_type: str = "0") -> Optional[pd.DataFrame]:
    """KVIC 사업유형 API 호출."""
    import requests
    params = {"bType": b_type, "of": "1", "key": api_key}
    try:
        r = requests.get(f"{KVIC_API_BASE}/businessType", params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return pd.DataFrame(data)
        if isinstance(data, dict) and "data" in data:
            return pd.DataFrame(data["data"])
        return pd.DataFrame(data) if data else None
    except Exception:
        return None
