import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import altair as alt
import math
import json
import requests
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN

st.set_page_config(page_title="장기요양 기관 수익·인력 통합 관리", page_icon="🏥", layout="wide")

st.markdown(
    """
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .stApp {
        background: linear-gradient(180deg, #0B1120 0%, #0F172A 100%);
        color: #F1F5F9;
    }

    header[data-testid="stHeader"] {
        background: rgba(11, 17, 32, 0.85) !important;
        backdrop-filter: blur(8px);
    }

    [data-testid="stSidebar"] {
        background: #0D1526;
        border-right: 1px solid rgba(148, 163, 184, 0.14);
    }

    .block-container {
        padding-top: 3.8rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 1280px;
    }

    h1 { font-size: 24px !important; padding: 0.25rem 0 !important; }
    h2, h3 { font-size: 17px !important; padding: 0.2rem 0 !important; color: #F8FAFC !important; font-weight: 600 !important; }
    [data-testid="stMetricValue"] { font-size: 24px !important; }
    [data-testid="stMetricLabel"] { font-size: 13px !important; }
    [data-testid="stMetric"] { padding: 0 !important; }
    [data-testid="stVerticalBlock"] { gap: 0.65rem !important; }
    hr { margin: 0.6rem 0 !important; border-color: rgba(148, 163, 184, 0.16) !important; }

    /* 중앙 메인 헤더 */
    .hero-header {
        text-align: center;
        padding: 14px 20px 18px 20px;
        margin-bottom: 10px;
        border-radius: 16px;
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.72) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(148, 163, 184, 0.18);
        box-shadow: 0 8px 24px rgba(2, 6, 23, 0.35);
    }
    .hero-title {
        font-size: 25px;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #F8FAFC;
        margin: 0 0 10px 0;
    }
    .hero-badges {
        display: inline-flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 8px;
    }
    .hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 12.5px;
        font-weight: 600;
        letter-spacing: -0.01em;
    }
    .badge-facility {
        background: rgba(59, 130, 246, 0.18);
        color: #93C5FD;
        border: 1px solid rgba(59, 130, 246, 0.38);
    }
    .badge-mode {
        background: rgba(16, 185, 129, 0.15);
        color: #6EE7B7;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }

    /* 모던 필(Pill) 탭 바 */
    [data-testid="stTabs"] [role="tablist"] {
        justify-content: center;
        gap: 10px;
        border-bottom: none !important;
        padding: 6px 0 14px 0;
        flex-wrap: wrap;
    }
    [data-testid="stTabs"] [role="tab"] {
        background: rgba(30, 41, 59, 0.72) !important;
        color: #CBD5E1 !important;
        border: 1px solid rgba(148, 163, 184, 0.2) !important;
        border-radius: 9999px !important;
        padding: 8px 20px !important;
        height: auto !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    [data-testid="stTabs"] [role="tab"]:hover {
        background: rgba(51, 65, 85, 0.88) !important;
        color: #F8FAFC !important;
        border-color: rgba(96, 165, 250, 0.45) !important;
    }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: #FFFFFF !important;
        border-color: rgba(96, 165, 250, 0.7) !important;
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35) !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"],
    [data-testid="stTabs"] [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* 섹션 카드 컨테이너 */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(30, 41, 59, 0.46) !important;
        border: 1px solid rgba(148, 163, 184, 0.18) !important;
        border-radius: 16px !important;
        padding: 18px 20px !important;
        box-shadow: 0 6px 20px rgba(2, 6, 23, 0.28) !important;
        margin-bottom: 12px !important;
    }
    .section-title {
        font-size: 16.5px;
        font-weight: 700;
        color: #F8FAFC;
        display: flex;
        align-items: center;
        gap: 8px;
        margin: 0 0 12px 0;
        padding-bottom: 10px;
        border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    }
    .section-num {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        border-radius: 7px;
        background: rgba(59, 130, 246, 0.2);
        color: #60A5FA;
        font-size: 13px;
        font-weight: 700;
    }

    /* 4열 손익 KPI 카드 그리드 */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-top: 4px;
    }
    @media (max-width: 960px) {
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    .kpi-card {
        background: rgba(15, 23, 42, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 3px solid #3B82F6;
        border-radius: 12px;
        padding: 14px 16px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 98px;
    }
    .kpi-card.kpi-revenue { border-top-color: #3B82F6; }
    .kpi-card.kpi-expense { border-top-color: #94A3B8; }
    .kpi-card.kpi-profit-pos {
        border-top-color: #10B981;
        background: linear-gradient(180deg, rgba(16, 185, 129, 0.12) 0%, rgba(15, 23, 42, 0.78) 100%);
        border-color: rgba(16, 185, 129, 0.35);
    }
    .kpi-card.kpi-profit-neg {
        border-top-color: #FB7185;
        background: linear-gradient(180deg, rgba(244, 63, 94, 0.13) 0%, rgba(15, 23, 42, 0.78) 100%);
        border-color: rgba(251, 113, 133, 0.38);
    }
    .kpi-card.kpi-ratio { border-top-color: #38BDF8; }
    .kpi-label {
        font-size: 12.5px;
        font-weight: 500;
        color: #94A3B8;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 22px;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        white-space: nowrap;
    }
    .kpi-profit-pos .kpi-value { color: #34D399; }
    .kpi-profit-neg .kpi-value { color: #FB7185; }
    .kpi-sub {
        margin-top: 6px;
        font-size: 12px;
        font-weight: 600;
        color: #94A3B8;
    }
    .kpi-profit-pos .kpi-sub { color: #6EE7B7; }
    .kpi-profit-neg .kpi-sub { color: #FDA4AF; }
    .chart-spacer {
        margin-top: 28px;
        margin-bottom: 6px;
        font-size: 13.5px;
        font-weight: 600;
        color: #CBD5E1;
    }
    .staff-status {
        display: inline-block;
        width: 100%;
        text-align: center;
        padding: 4px 10px;
        border-radius: 7px;
        font-size: 12px;
        font-weight: 600;
        margin-top: 2px;
        line-height: 1.3;
    }
    .status-ok {
        background: rgba(59, 130, 246, 0.14);
        color: #93C5FD;
        border: 1px solid rgba(59, 130, 246, 0.28);
    }
    .status-short {
        background: rgba(244, 63, 94, 0.15);
        color: #FDA4AF;
        border: 1px solid rgba(251, 113, 133, 0.34);
    }
    .status-extra {
        background: rgba(16, 185, 129, 0.15);
        color: #6EE7B7;
        border: 1px solid rgba(16, 185, 129, 0.32);
    }
    .sidebar-amt {
        margin-top: -6px;
        margin-bottom: 6px;
        text-align: right;
        font-size: 12px;
        font-weight: 600;
        color: #93C5FD;
        letter-spacing: -0.01em;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def round_half_up(value, digits=0):
    d = Decimal(str(value))
    fmt = '1' if digits == 0 else '0.' + '0' * digits
    return d.quantize(Decimal(fmt), rounding=ROUND_HALF_UP)

def truncate_2(value):
    d = Decimal(str(value))
    return d.quantize(Decimal('0.01'), rounding=ROUND_DOWN)

def generate_next_id(df, id_col, prefix):
    year_prefix = f"{prefix}{date.today().year}-"
    if df.empty or id_col not in df.columns:
        return f"{year_prefix}001"
    valid_ids = df[id_col].dropna().astype(str)
    nums = []
    for item in valid_ids:
        if item.startswith(year_prefix):
            try:
                nums.append(int(item.split("-")[-1]))
            except ValueError:
                pass
    next_num = max(nums) + 1 if nums else 1
    return f"{year_prefix}{next_num:03d}"

DEFAULT_SALARIES = {
    "시설장": 3500000, "사무국장": 3200000, "사회복지사": 2500000,
    "간호(조무)사": 2500000, "간호/물리치료사": 2500000, "물리치료사": 2500000,
    "요양보호사": 2300000, "영양사": 2500000, "조리원": 2200000,
}

CLOSING_COLUMNS = [
    "close_ym", "facility_type", "client_cnt", "total_revenue",
    "care_revenue", "non_covered_revenue", "bonus_revenue", "penalty_amount",
    "labor_cost", "fixed_cost", "var_cost", "total_expense",
    "net_profit", "labor_ratio", "saved_at", "memo"
]

def get_sample_data():
    df_fees = pd.DataFrame([
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "1등급", "service_unit": "1일", "unit_fee": 88000, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "2등급", "service_unit": "1일", "unit_fee": 81500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "3등급", "service_unit": "1일", "unit_fee": 75500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "4등급", "service_unit": "1일", "unit_fee": 75500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "1등급", "service_unit": "1일", "unit_fee": 91000, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "2등급", "service_unit": "1일", "unit_fee": 84500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "3등급", "service_unit": "1일", "unit_fee": 78500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "4등급", "service_unit": "1일", "unit_fee": 78500, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "주간보호", "grade": "1등급", "service_unit": "8~10시간", "unit_fee": 68000, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "2등급", "service_unit": "8~10시간", "unit_fee": 63000, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "3등급", "service_unit": "8~10시간", "unit_fee": 58000, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "4등급", "service_unit": "8~10시간", "unit_fee": 55000, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "방문요양", "grade": "1등급", "service_unit": "180분", "unit_fee": 64000, "nhis_rate": 0.85, "meal_fee": 0, "snack_fee": 0},
        {"year": 2026, "facility_type": "방문요양", "grade": "2등급", "service_unit": "180분", "unit_fee": 64000, "nhis_rate": 0.85, "meal_fee": 0, "snack_fee": 0},
        {"year": 2026, "facility_type": "방문요양", "grade": "3등급", "service_unit": "180분", "unit_fee": 64000, "nhis_rate": 0.85, "meal_fee": 0, "snack_fee": 0},
        {"year": 2026, "facility_type": "방문요양", "grade": "4등급", "service_unit": "180분", "unit_fee": 64000, "nhis_rate": 0.85, "meal_fee": 0, "snack_fee": 0},
    ])
    rates = {"employer_ins_rate": 0.105, "severance_rate": 0.0833, "night_rate": 1.5, "hourly_caregiver_ratio": 0.75}
    df_clients = pd.DataFrame([
        {"client_id": "C2026-001", "facility_type": "요양원", "name": "김*수", "grade": "1등급", "copay_rate": 0.20, "status": "이용중", "start_date": "2026-01-05", "end_date": "", "monthly_days": 30, "overnight_days": 0, "service_unit": "1일", "room_extra_fee": 300000},
        {"client_id": "C2026-002", "facility_type": "요양원", "name": "이*자", "grade": "2등급", "copay_rate": 0.12, "status": "이용중", "start_date": "2026-02-10", "end_date": "", "monthly_days": 30, "overnight_days": 2, "service_unit": "1일", "room_extra_fee": 0},
        {"client_id": "C2026-003", "facility_type": "주간보호", "name": "박*철", "grade": "3등급", "copay_rate": 0.15, "status": "이용중", "start_date": "2026-03-01", "end_date": "", "monthly_days": 22, "overnight_days": 0, "service_unit": "8~10시간", "room_extra_fee": 0},
        {"client_id": "C2026-004", "facility_type": "방문요양", "name": "최*순", "grade": "4등급", "copay_rate": 0.09, "status": "이용중", "start_date": "2026-03-15", "end_date": "", "monthly_days": 20, "overnight_days": 0, "service_unit": "180분", "room_extra_fee": 0},
    ])
    df_staff = pd.DataFrame([
        {"staff_id": "S2026-001", "facility_type": "요양원", "name": "홍길동", "role": "시설장", "emp_type": "정규직", "status": "재직", "hire_date": "2025-01-01", "work_hours": 160, "base_salary": 3800000, "fixed_allowance": 200000, "night_shifts": 0},
        {"staff_id": "S2026-002", "facility_type": "요양원", "name": "김영희", "role": "사회복지사", "emp_type": "정규직", "status": "재직", "hire_date": "2025-03-01", "work_hours": 160, "base_salary": 2500000, "fixed_allowance": 100000, "night_shifts": 0},
        {"staff_id": "S2026-003", "facility_type": "요양원", "name": "이민수", "role": "요양보호사", "emp_type": "정규직", "status": "재직", "hire_date": "2025-06-01", "work_hours": 160, "base_salary": 2300000, "fixed_allowance": 150000, "night_shifts": 6},
        {"staff_id": "S2026-004", "facility_type": "주간보호", "name": "박지은", "role": "간호조무사", "emp_type": "정규직", "status": "재직", "hire_date": "2026-01-02", "work_hours": 160, "base_salary": 2600000, "fixed_allowance": 100000, "night_shifts": 0},
        {"staff_id": "S2026-005", "facility_type": "방문요양", "name": "정수진", "role": "사회복지사", "emp_type": "정규직", "status": "재직", "hire_date": "2026-02-01", "work_hours": 160, "base_salary": 2500000, "fixed_allowance": 100000, "night_shifts": 0},
    ])
    df_costs = pd.DataFrame([
        {"cost_id": "F-001", "facility_type": "요양원", "category": "임대·금융", "item_name": "월 임대료", "cost_type": "고정비", "amount": 5000000, "payment_day": 25, "note": ""},
        {"cost_id": "F-002", "facility_type": "요양원", "category": "공과금", "item_name": "전기·수도·가스", "cost_type": "고정비", "amount": 1800000, "payment_day": 15, "note": ""},
        {"cost_id": "F-003", "facility_type": "요양원", "category": "식자재", "item_name": "1인 식자재비", "cost_type": "변동비", "amount": 250000, "payment_day": 10, "note": ""},
        {"cost_id": "F-004", "facility_type": "주간보호", "category": "차량·송영", "item_name": "송영차량 리스", "cost_type": "고정비", "amount": 1200000, "payment_day": 20, "note": ""},
        {"cost_id": "F-005", "facility_type": "방문요양", "category": "임대·금융", "item_name": "사무실 월세", "cost_type": "고정비", "amount": 800000, "payment_day": 25, "note": ""},
    ])
    df_closing = pd.DataFrame(columns=CLOSING_COLUMNS)
    return df_fees, rates, df_clients, df_staff, df_costs, df_closing

SHEET_NAMES = ["기준정보_수가", "기준정보_요율", "수급자", "종사자", "고정비", "월별마감"]

def get_apps_script_url():
    try:
        return str(st.secrets.get("APPS_SCRIPT_URL", "")).strip()
    except Exception:
        return ""

def is_gsheets_configured():
    return bool(get_apps_script_url())

@st.cache_data(ttl=30, show_spinner=False)
def fetch_all_sheets(url):
    resp = requests.get(url, params={"action": "all"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        raise RuntimeError("Apps Script 응답 형식 오류")
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data

def post_to_apps_script(payload):
    url = get_apps_script_url()
    if not url:
        raise RuntimeError("APPS_SCRIPT_URL이 설정되지 않았습니다.")
    resp = requests.post(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "text/plain;charset=utf-8"}, timeout=30)
    resp.raise_for_status()
    result = resp.json()
    if not result.get("ok"):
        raise RuntimeError(result.get("error", "Apps Script 저장 실패"))
    return result

def rows_to_df(rows, columns):
    if rows:
        return pd.DataFrame(rows).dropna(how="all")
    return pd.DataFrame(columns=columns)

def load_all_data():
    if not is_gsheets_configured():
        return (*get_sample_data(), False)
    try:
        data = fetch_all_sheets(get_apps_script_url())
        s_fees, _, s_clients, s_staff, s_costs, _ = get_sample_data()
        df_fees = rows_to_df(data.get("기준정보_수가"), s_fees.columns)
        df_rates_raw = rows_to_df(data.get("기준정보_요율"), ["item_key", "value"])
        df_clients = rows_to_df(data.get("수급자"), s_clients.columns)
        df_staff = rows_to_df(data.get("종사자"), s_staff.columns)
        df_costs = rows_to_df(data.get("고정비"), s_costs.columns)
        df_closing = rows_to_df(data.get("월별마감"), CLOSING_COLUMNS)
        if df_fees.empty or df_rates_raw.empty:
            raise ValueError("기준정보_수가 / 기준정보_요율 시트가 비어 있습니다.")
        if not df_closing.empty:
            df_closing["close_ym"] = df_closing["close_ym"].astype(str)
        rates = dict(zip(df_rates_raw["item_key"], df_rates_raw["value"]))
        return df_fees, rates, df_clients, df_staff, df_costs, df_closing, True
    except Exception as e:
        st.sidebar.warning(f"구글 시트 연결 실패(샘플 모드 전환): {e}")
        return (*get_sample_data(), False)

def append_row_to_sheet(worksheet_name, new_row_dict):
    post_to_apps_script({"action": "append", "sheet": worksheet_name, "row": new_row_dict})
    st.cache_data.clear()

def save_monthly_closing(record_dict, existing_closing_df):
    post_to_apps_script({"action": "upsert", "sheet": "월별마감", "keys": ["close_ym", "facility_type"], "row": record_dict})
    st.cache_data.clear()

def calc_legal_staff(facility_type, n):
    staff = {}
    if facility_type == "노인요양공동생활가정":
        staff["시설장"] = 1
        staff["간호/물리치료사"] = 1
        staff["요양보호사"] = max(1, int(round_half_up(n / 3))) if n > 0 else 0
    elif facility_type == "요양원":
        staff["시설장"] = 1
        staff["사무국장"] = 1 if n >= 50 else 0
        staff["사회복지사"] = 1 + math.floor((max(n, 1) - 1) / 100) if n >= 10 else 0
        staff["간호(조무)사"] = max(1, int(round_half_up(n / 25))) if n >= 10 else 0
        staff["물리치료사"] = (1 + math.floor((n - 30) / 100)) if n >= 30 else 0
        staff["요양보호사"] = int(round_half_up(n / 2.1)) if n > 0 else 0
        staff["영양사"] = 1 if n >= 50 else 0
        staff["조리원"] = max(1, math.ceil(n / 30)) if n > 0 else 0
    elif facility_type == "주간보호":
        staff["시설장"] = 1
        staff["사회복지사"] = 1 if n >= 10 else 0
        staff["간호/물리치료사"] = 1 if n >= 10 else 0
        staff["요양보호사"] = max(1, int(round_half_up(n / 7))) if n > 0 else 0
        staff["조리원"] = 1 if n >= 15 else 0
    elif facility_type == "방문요양":
        staff["시설장"] = 1
        staff["사회복지사"] = 1 if n >= 15 else 0
    return staff

def calc_bonus_penalty(facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate):
    shortage_alert = any(actual_staff.get(role, 0) < req for role, req in legal_staff.items())
    bonus_revenue = 0
    penalty_amount = 0
    status_msg = ""
    if current_n <= 0:
        return False, 0, 0, ""
    if shortage_alert:
        if facility_type in ["요양원", "주간보호", "노인요양공동생활가정"]:
            penalty_amount = int(round_half_up(total_care_revenue * 0.10, -1))
            status_msg = f"⚠️ 법정 인력 미달로 인한 예상 감산액 (10% 가정): -{penalty_amount:,}원"
        else:
            status_msg = "⚠️ 사회복지사 배치 미달 시 가산금 미지급 및 환수 리스크가 발생합니다."
    else:
        if facility_type == "주간보호" and actual_staff.get("요양보호사", 0) > legal_staff.get("요양보호사", 0):
            act_cg = actual_staff["요양보호사"]
            ratio = truncate_2(current_n / act_cg)
            if ratio < Decimal("6.40"):
                extra_cnt = act_cg - legal_staff["요양보호사"]
                score = min(extra_cnt * 1.2, 4.0)
                bonus_revenue = int(round_half_up(total_care_revenue * nhis_rate * (score / current_n) * 1.5, -1))
                status_msg = f"✅ 요양보호사 추가배치 가산 충족 (1인당 {ratio}명 < 6.40명) → 예상 가산금: +{bonus_revenue:,}원"
    return shortage_alert, bonus_revenue, penalty_amount, status_msg

def calc_operating_mode(facility_type, df_fees, rates, df_clients, df_staff, df_costs):
    c_df = df_clients[(df_clients["facility_type"] == facility_type) & (df_clients["status"].isin(["이용중", "입원중"]))].copy()
    current_n = len(c_df)
    avg_days = int(c_df["monthly_days"].mean()) if current_n > 0 else 0
    if current_n > 0:
        f_df = df_fees[df_fees["facility_type"] == facility_type]
        merged = c_df.merge(f_df, on=["facility_type", "grade", "service_unit"], how="left").fillna(0)
        merged["normal_days"] = (merged["monthly_days"] - merged["overnight_days"]).clip(lower=0)
        if facility_type in ["요양원", "노인요양공동생활가정"]:
            merged["care_rev"] = merged["normal_days"] * merged["unit_fee"] + merged["overnight_days"] * merged["unit_fee"] * 0.5
        else:
            merged["care_rev"] = merged["normal_days"] * merged["unit_fee"]
        merged["copay_amt"] = merged["care_rev"] * merged["copay_rate"]
        merged["nhis_amt"] = merged["care_rev"] - merged["copay_amt"]
        merged["non_covered"] = merged["normal_days"] * (merged["meal_fee"] + merged["snack_fee"]) + merged["room_extra_fee"]
        total_care_revenue = int(round_half_up(merged["care_rev"].sum(), -1))
        total_nhis_rev = int(round_half_up(merged["nhis_amt"].sum(), -1))
        total_copay_rev = int(round_half_up(merged["copay_amt"].sum(), -1))
        non_covered_revenue = int(merged["non_covered"].sum())
    else:
        merged = pd.DataFrame()
        total_care_revenue = total_nhis_rev = total_copay_rev = non_covered_revenue = 0

    s_df = df_staff[(df_staff["facility_type"] == facility_type) & (df_staff["status"] == "재직")].copy()
    ins_rate = float(rates.get("employer_ins_rate", 0.105))
    sev_rate = float(rates.get("severance_rate", 0.0833))
    actual_staff = {}
    total_labor_cost = 0
    if len(s_df) > 0:
        s_df["fte"] = (s_df["work_hours"] / 160.0).clip(upper=1.0)
        actual_staff = s_df.groupby("role")["fte"].sum().round(2).to_dict()
        if facility_type in ["주간보호", "노인요양공동생활가정"]:
            actual_staff["간호/물리치료사"] = round(actual_staff.get("간호사", 0) + actual_staff.get("간호조무사", 0) + actual_staff.get("물리치료사", 0), 2)
        elif facility_type == "요양원":
            actual_staff["간호(조무)사"] = round(actual_staff.get("간호사", 0) + actual_staff.get("간호조무사", 0), 2)
        s_df["night_pay"] = s_df["night_shifts"] * (s_df["base_salary"] / 209.0) * 8 * 0.5
        s_df["gross_pay"] = s_df["base_salary"] + s_df["fixed_allowance"] + s_df["night_pay"]
        s_df["total_cost"] = s_df["gross_pay"] * (1 + ins_rate + sev_rate)
        total_labor_cost = int(s_df["total_cost"].sum())

    if facility_type == "방문요양" and len(s_df[s_df["emp_type"] == "시급제"]) == 0:
        total_labor_cost += int(total_care_revenue * float(rates.get("hourly_caregiver_ratio", 0.75)))

    cost_df = df_costs[df_costs["facility_type"] == facility_type].copy()
    fixed_rent = int(cost_df[(cost_df["cost_type"] == "고정비") & (cost_df["category"] == "임대·금융")]["amount"].sum())
    fixed_util = int(cost_df[(cost_df["cost_type"] == "고정비") & (cost_df["category"] != "임대·금융")]["amount"].sum())
    total_var_cost = int(cost_df[cost_df["cost_type"] == "변동비"]["amount"].sum()) * current_n

    return {
        "current_n": current_n, "avg_days": avg_days, "total_care_revenue": total_care_revenue,
        "total_nhis_rev": total_nhis_rev, "total_copay_rev": total_copay_rev,
        "non_covered_revenue": non_covered_revenue, "actual_staff": actual_staff,
        "total_labor_cost": total_labor_cost, "fixed_rent": fixed_rent, "fixed_util": fixed_util,
        "total_var_cost": total_var_cost, "client_detail_df": merged, "staff_detail_df": s_df,
    }

def render_a4_report(
    facility_name, facility_type, current_n, avg_days, legal_staff, actual_staff, salaries, rates,
    total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
    total_labor_cost, fixed_rent, fixed_util, total_var_cost, total_expense, net_profit, labor_ratio, bw_mode=False
):
    today_str = date.today().strftime("%Y년 %m월 %d일")
    accent = "#222222" if bw_mode else "#1F4E78"
    sub_bg = "#F2F2F2" if bw_mode else "#EDF4FA"
    profit_color = "#000000" if bw_mode else ("#0B6E4F" if net_profit >= 0 else "#C0392B")
    profit_rate = (net_profit / total_revenue * 100) if total_revenue > 0 else 0
    ins_rate = float(rates.get("employer_ins_rate", 0.105))
    sev_rate = float(rates.get("severance_rate", 0.0833))

    staff_rows = ""
    for role, req_cnt in legal_staff.items():
        act_cnt = actual_staff.get(role, 0)
        status_txt = f"결원 (-{round(req_cnt - act_cnt, 2)})" if act_cnt < req_cnt else (f"추가 (+{round(act_cnt - req_cnt, 2)})" if act_cnt > req_cnt else "적정")
        role_total = int(act_cnt * salaries.get(role, 2500000) * (1 + ins_rate + sev_rate))
        staff_rows += f"<tr><td>{role}</td><td class='num'>{req_cnt}명</td><td class='num'>{act_cnt}명</td><td class='center'>{status_txt}</td><td class='num'>{role_total:,}원</td></tr>"
    if facility_type == "방문요양":
        hourly_cost = int(total_care_revenue * float(rates.get("hourly_caregiver_ratio", 0.75)))
        staff_rows += f"<tr><td>요양보호사 (시급제)</td><td class='num'>수급자 비례</td><td class='num'>매칭 운영</td><td class='center'>적정</td><td class='num'>{hourly_cost:,}원</td></tr>"

    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><style>
        @page {{ size: A4 portrait; margin: 12mm; }}
        body {{ font-family: 'Malgun Gothic', sans-serif; margin: 0; padding: 10px; background: #F5F6F8; color: #222; }}
        .no-print {{ text-align: right; max-width: 210mm; margin: 0 auto 12px auto; }}
        .print-btn {{ background: {accent}; color: #fff; border: none; padding: 10px 20px; font-size: 14px; font-weight: bold; border-radius: 6px; cursor: pointer; }}
        .a4-sheet {{ width: 190mm; min-height: 265mm; margin: 0 auto; background: #fff; padding: 14mm 12mm; box-sizing: border-box; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .doc-header {{ border-bottom: 2.5px solid {accent}; padding-bottom: 8px; margin-bottom: 14px; display: flex; justify-content: space-between; align-items: flex-end; }}
        .doc-title {{ font-size: 20px; font-weight: bold; color: {accent}; margin: 0; }}
        .doc-meta {{ font-size: 11px; color: #555; text-align: right; }}
        h3 {{ font-size: 13px; color: {accent}; margin: 14px 0 6px 0; border-left: 4px solid {accent}; padding-left: 6px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 11.5px; margin-bottom: 8px; }}
        th, td {{ border: 1px solid #CCC; padding: 5px 8px; }}
        th {{ background: {sub_bg}; font-weight: bold; text-align: center; }}
        .num {{ text-align: right; }} .center {{ text-align: center; }} .total-row {{ background: {sub_bg}; font-weight: bold; }}
        .profit-box {{ margin-top: 12px; border: 2px solid {accent}; border-radius: 6px; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center; background: {sub_bg}; }}
        .profit-label {{ font-size: 13px; font-weight: bold; }} .profit-val {{ font-size: 18px; font-weight: bold; color: {profit_color}; }}
        .footer-note {{ margin-top: 14px; font-size: 10px; color: #666; line-height: 1.5; }}
        @media print {{ body {{ background: #fff; padding: 0; }} .no-print {{ display: none; }} .a4-sheet {{ width: 100%; min-height: auto; padding: 0; box-shadow: none; }} }}
    </style></head><body>
        <div class="no-print"><button class="print-btn" onclick="window.print()">🖨️ A4 인쇄 / PDF 저장</button></div>
        <div class="a4-sheet">
            <div class="doc-header"><h1 class="doc-title">{facility_name} 월간 수지분석 리포트</h1><div class="doc-meta">작성일: {today_str}<br>적용기준: 2026년 장기요양급여 고시</div></div>
            <h3>1. 기관 개요 및 운영 기준</h3>
            <table><tr><th style="width:20%;">기관 유형</th><td class="center" style="width:30%;">{facility_type}</td><th style="width:20%;">기준 수급자(현원)</th><td class="center" style="width:30%;"><strong>{current_n}명</strong></td></tr>
            <tr><th>월 평균 이용일수</th><td class="center">{avg_days}일</td><th>인건비 비중</th><td class="center"><strong>{labor_ratio:.1f}%</strong> (총매출 대비)</td></tr></table>
            <h3>2. 종사자 배치 및 인건비 산출표</h3>
            <table><thead><tr><th>직종</th><th>법정 최소</th><th>실제 배치</th><th>충족 여부</th><th>월 예상 인건비</th></tr></thead>
            <tbody>{staff_rows}<tr class="total-row"><td colspan="4" class="center">종사자 총 인건비 합계</td><td class="num">{total_labor_cost:,}원</td></tr></tbody></table>
            <h3>3. 월간 예상 손익계산서 (P&amp;L)</h3>
            <table><thead><tr><th style="width:18%;">구분</th><th style="width:42%;">세부 항목</th><th style="width:25%;">금액 (원)</th><th style="width:15%;">비중 (%)</th></tr></thead><tbody>
                <tr><td rowspan="4" class="center"><strong>매출</strong></td><td>장기요양 급여매출</td><td class="num">{total_care_revenue:,}</td><td class="num">{(total_care_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                <tr><td>비급여 매출</td><td class="num">{non_covered_revenue:,}</td><td class="num">{(non_covered_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                <tr><td>인력 추가배치 가산금</td><td class="num">+{bonus_revenue:,}</td><td class="num">{(bonus_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                <tr><td>인력 미달 감산액</td><td class="num">-{penalty_amount:,}</td><td class="num">-{(penalty_amount/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                <tr class="total-row"><td colspan="2" class="center">월 총매출 합계 (A)</td><td class="num">{total_revenue:,}</td><td class="num">100.0%</td></tr>
                <tr><td rowspan="4" class="center"><strong>지출</strong></td><td>종사자 총 인건비</td><td class="num">{total_labor_cost:,}</td><td class="num">{(total_labor_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                <tr><td>임대료 및 금융비용</td><td class="num">{fixed_rent:,}</td><td class="num">{(fixed_rent/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                <tr><td>공과금·차량·기타 고정비</td><td class="num">{fixed_util:,}</td><td class="num">{(fixed_util/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                <tr><td>변동운영비 (식자재 등)</td><td class="num">{total_var_cost:,}</td><td class="num">{(total_var_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                <tr class="total-row"><td colspan="2" class="center">월 총지출 합계 (B)</td><td class="num">{total_expense:,}</td><td class="num">100.0%</td></tr>
            </tbody></table>
            <div class="profit-box"><div class="profit-label">월 예상 순수익 (A - B)</div><div class="profit-val">{net_profit:,}원 <span style="font-size:13px;">(수익률 {profit_rate:.1f}%)</span></div></div>
            <div class="footer-note">※ 본 리포트는 입력된 수급자 현원 및 2026년 기준정보를 바탕으로 산출된 결과입니다.</div>
        </div></body></html>"""

df_fees, rates, df_clients, df_staff, df_costs, df_closing, gsheets_connected = load_all_data()

st.sidebar.header("⚙️ 실행 모드 및 기관 설정")
if gsheets_connected:
    st.sidebar.success("🟢 구글 시트 실시간 연동 중")
else:
    st.sidebar.info("🟡 샘플 데이터 모드 (Secrets 미설정)")
app_mode = st.sidebar.radio("실행 모드", ["시뮬레이션 모드", "실제 운영 모드 (구글 시트)"])
facility_type = st.sidebar.radio("기관 유형 선택", ["노인요양공동생활가정", "요양원", "주간보호", "방문요양"])
if st.sidebar.button("🔄 구글 시트 최신 데이터 새로고침", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

fac_fees = df_fees[df_fees["facility_type"] == facility_type]
nhis_rate = float(fac_fees["nhis_rate"].iloc[0]) if not fac_fees.empty else 0.80

active_salaries = dict(DEFAULT_SALARIES)
owner_concurrent = False
hourly_ratio_pct = int(round(float(rates.get("hourly_caregiver_ratio", 0.75)) * 100))

if app_mode == "실제 운영 모드 (구글 시트)":
    res = calc_operating_mode(facility_type, df_fees, rates, df_clients, df_staff, df_costs)
    current_n, avg_days = res["current_n"], res["avg_days"]
    total_care_revenue, non_covered_revenue = res["total_care_revenue"], res["non_covered_revenue"]
    actual_staff, total_labor_cost = res["actual_staff"], res["total_labor_cost"]
    fixed_rent, fixed_util, total_var_cost = res["fixed_rent"], res["fixed_util"], res["total_var_cost"]
    legal_staff = calc_legal_staff(facility_type, current_n)
else:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🎛️ 시뮬레이션 조건")
    sim_defaults = {
        "노인요양공동생활가정": {"min": 1, "max": 9, "n": 9, "days": 30, "rent": 2000000, "util": 1000000, "var": 220000},
        "요양원": {"min": 5, "max": 100, "n": 29, "days": 30, "rent": 5000000, "util": 2500000, "var": 250000},
        "주간보호": {"min": 5, "max": 60, "n": 25, "days": 22, "rent": 5000000, "util": 2500000, "var": 120000},
        "방문요양": {"min": 5, "max": 100, "n": 22, "days": 22, "rent": 1000000, "util": 500000, "var": 20000},
    }
    dcfg = sim_defaults[facility_type]
    owner_concurrent = st.sidebar.checkbox(
        "대표자 시설장 겸직 (시설장 급여 제외)",
        value=(facility_type in ["방문요양", "노인요양공동생활가정"]),
        key=f"sim_owner_concurrent_{facility_type}",
    )
    current_n = st.sidebar.slider("현재 수급자 수 (현원)", dcfg["min"], dcfg["max"], dcfg["n"], 1, key=f"sim_n_{facility_type}")
    avg_days = st.sidebar.number_input("월 평균 이용일수", 1, 31, dcfg["days"], key=f"sim_days_{facility_type}")
    fixed_rent = st.sidebar.number_input("임대료 / 대출이자 (원)", min_value=0, value=dcfg["rent"], step=500000, key=f"sim_rent_{facility_type}")
    st.sidebar.markdown(f'<div class="sidebar-amt">{fixed_rent:,} 원</div>', unsafe_allow_html=True)
    fixed_util = st.sidebar.number_input("공과금 / 차량 / 기타고정비 (원)", min_value=0, value=dcfg["util"], step=100000, key=f"sim_util_{facility_type}")
    st.sidebar.markdown(f'<div class="sidebar-amt">{fixed_util:,} 원</div>', unsafe_allow_html=True)
    var_cost_per_n = st.sidebar.number_input("수급자 1인당 변동비 (원)", min_value=0, value=dcfg["var"], step=10000, key=f"sim_var_{facility_type}")
    st.sidebar.markdown(f'<div class="sidebar-amt">{var_cost_per_n:,} 원</div>', unsafe_allow_html=True)
    if facility_type == "방문요양":
        hourly_ratio_pct = st.sidebar.slider("시급제 요양보호사 인건비 비율 (%)", 60, 80, 68, 1, key="sim_hourly_ratio_pct")
    with st.sidebar.expander("💰 직종별 월 급여 단가 설정", expanded=False):
        st.caption("※ 입력한 월 기본급에 4대보험·퇴직금(18.83%)이 자동 가산됩니다.")
        sal_director = st.number_input("시설장 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["시설장"], step=100000, key="sal_director")
        st.markdown(f'<div class="sidebar-amt">{sal_director:,} 원</div>', unsafe_allow_html=True)
        sal_sw = st.number_input("사회복지사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["사회복지사"], step=100000, key="sal_sw")
        st.markdown(f'<div class="sidebar-amt">{sal_sw:,} 원</div>', unsafe_allow_html=True)
        sal_nurse = st.number_input("간호/물리치료사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["간호/물리치료사"], step=100000, key="sal_nurse")
        st.markdown(f'<div class="sidebar-amt">{sal_nurse:,} 원</div>', unsafe_allow_html=True)
        sal_cg = st.number_input("요양보호사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["요양보호사"], step=100000, key="sal_cg")
        st.markdown(f'<div class="sidebar-amt">{sal_cg:,} 원</div>', unsafe_allow_html=True)
        active_salaries["시설장"] = sal_director
        active_salaries["사회복지사"] = sal_sw
        active_salaries["간호/물리치료사"] = sal_nurse
        active_salaries["간호(조무)사"] = sal_nurse
        active_salaries["물리치료사"] = sal_nurse
        active_salaries["요양보호사"] = sal_cg
    total_var_cost = current_n * var_cost_per_n
    avg_unit_fee = fac_fees["unit_fee"].mean() if not fac_fees.empty else 70000
    avg_non_covered_daily = (fac_fees["meal_fee"].iloc[0] + fac_fees["snack_fee"].iloc[0]) if not fac_fees.empty else 0
    total_care_revenue = int(round_half_up(current_n * avg_unit_fee * avg_days, -1))
    non_covered_revenue = int(current_n * avg_non_covered_daily * avg_days)
    legal_staff = calc_legal_staff(facility_type, current_n)
    actual_staff, total_labor_cost = {}, 0

st.markdown(
    f"""
    <div class="hero-header">
        <div class="hero-title">🏥 장기요양기관 수익·인력 통합 관리</div>
        <div class="hero-badges">
            <span class="hero-badge badge-facility">기관 유형 · {facility_type}</span>
            <span class="hero-badge badge-mode">실행 모드 · {app_mode}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
tab1, tab2, tab3, tab4 = st.tabs(["📊 손익 대시보드", "🖨️ A4 수지분석 리포트", "➕ 수급자·종사자 등록/수정", "📈 월별 마감 및 추이"])

with tab1:
    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">1</span> 규모 연동 종사자 배치 및 인건비</div>', unsafe_allow_html=True)
        if app_mode == "시뮬레이션 모드":
            ins_rate = float(rates.get("employer_ins_rate", 0.105))
            sev_rate = float(rates.get("severance_rate", 0.0833))
            for idx, (role, req_cnt) in enumerate(legal_staff.items()):
                if idx % 4 == 0:
                    cols = st.columns(4)
                with cols[idx % 4]:
                    act_cnt = st.number_input(f"{role}\n(법정 {req_cnt}명)", 0, 50, req_cnt, key=f"sim_{facility_type}_{role}")
                    actual_staff[role] = act_cnt
                    if act_cnt < req_cnt:
                        st.markdown(f'<div class="staff-status status-short">결원 {req_cnt - act_cnt}명</div>', unsafe_allow_html=True)
                    elif act_cnt > req_cnt:
                        st.markdown(f'<div class="staff-status status-extra">+{act_cnt - req_cnt}명 추가</div>', unsafe_allow_html=True)
                    else:
                        badge_txt = "법정 적정 · 겸직(급여 제외)" if (role == "시설장" and owner_concurrent) else "법정 적정"
                        st.markdown(f'<div class="staff-status status-ok">{badge_txt}</div>', unsafe_allow_html=True)
                    role_sal = 0 if (role == "시설장" and owner_concurrent) else active_salaries.get(role, 2500000)
                    total_labor_cost += int(act_cnt * role_sal * (1 + ins_rate + sev_rate))
            if facility_type == "방문요양":
                hourly_cost = int(total_care_revenue * (hourly_ratio_pct / 100.0))
                total_labor_cost += hourly_cost
                st.caption(f"※ 방문요양 시급제 요양보호사 인건비(급여매출의 {hourly_ratio_pct}%): **{hourly_cost:,}원** 자동 합산")
        else:
            st.caption(f"구글 시트 연동 현원 **{current_n}명** | 공단부담금 **{res['total_nhis_rev']:,}원** + 본인부담금 **{res['total_copay_rev']:,}원**")
            for idx, (role, req_cnt) in enumerate(legal_staff.items()):
                if idx % 4 == 0:
                    cols = st.columns(4)
                with cols[idx % 4]:
                    act_cnt = actual_staff.get(role, 0)
                    st.metric(f"{role} (법정 {req_cnt}명)", f"{act_cnt}명", delta=f"{round(act_cnt - req_cnt, 2):+g}명")

        shortage_alert, bonus_revenue, penalty_amount, status_msg = calc_bonus_penalty(facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate)
        if status_msg:
            if shortage_alert:
                st.error(status_msg)
            else:
                st.success(status_msg)

    total_revenue = total_care_revenue + non_covered_revenue + bonus_revenue - penalty_amount
    total_expense = total_labor_cost + fixed_rent + fixed_util + total_var_cost
    net_profit = total_revenue - total_expense
    labor_ratio = (total_labor_cost / total_revenue * 100) if total_revenue > 0 else 0
    profit_rate = (net_profit / total_revenue * 100) if total_revenue > 0 else 0.0
    profit_cls = "kpi-profit-pos" if net_profit >= 0 else "kpi-profit-neg"
    profit_tag = "흑자" if net_profit >= 0 else "적자"

    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">2</span> 월간 예상 손익(P&amp;L) 요약</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="kpi-grid">
                <div class="kpi-card kpi-revenue">
                    <div class="kpi-label">월 총매출 (비급여·가산 포함)</div>
                    <div class="kpi-value">{total_revenue:,.0f} 원</div>
                    <div class="kpi-sub">급여 {total_care_revenue:,.0f}원 · 비급여 {non_covered_revenue:,.0f}원</div>
                </div>
                <div class="kpi-card kpi-expense">
                    <div class="kpi-label">월 총지출</div>
                    <div class="kpi-value">{total_expense:,.0f} 원</div>
                    <div class="kpi-sub">인건비 {total_labor_cost:,.0f}원</div>
                </div>
                <div class="kpi-card {profit_cls}">
                    <div class="kpi-label">월 예상 순수익 ({profit_tag})</div>
                    <div class="kpi-value">{net_profit:,.0f} 원</div>
                    <div class="kpi-sub">수익률 {profit_rate:+.1f}%</div>
                </div>
                <div class="kpi-card kpi-ratio">
                    <div class="kpi-label">매출 대비 인건비 비중</div>
                    <div class="kpi-value">{labor_ratio:.1f} %</div>
                    <div class="kpi-sub">현원 {current_n}명 · 평균 {avg_days}일 기준</div>
                </div>
            </div>
            <div class="chart-spacer">항목별 월간 매출·지출 구성 (단위: 원)</div>
            """,
            unsafe_allow_html=True,
        )

        chart_plot_df = pd.DataFrame({
            "항목": ["급여매출", "비급여·가산", "종사자 인건비", "임대·고정비", "변동비"],
            "금액(원)": [total_care_revenue - penalty_amount, non_covered_revenue + bonus_revenue, total_labor_cost, fixed_rent + fixed_util, total_var_cost],
            "색상": ["#3B82F6", "#10B981", "#FB7185", "#64748B", "#94A3B8"],
        })
        max_val = max(chart_plot_df["금액(원)"].max(), 1)
        base_chart = alt.Chart(chart_plot_df).encode(
            x=alt.X(
                "항목:N",
                sort=None,
                axis=alt.Axis(labelAngle=0, title=None, labelColor="#E2E8F0", labelFontSize=12.5, labelPadding=8, domainColor="rgba(148,163,184,0.25)", tickColor="rgba(148,163,184,0.25)"),
            ),
            y=alt.Y(
                "금액(원):Q",
                scale=alt.Scale(domain=[0, max_val * 1.16]),
                axis=alt.Axis(format=",.0f", title=None, labelColor="#94A3B8", labelFontSize=11, gridColor="rgba(148,163,184,0.12)", domain=False, tickSize=0),
            ),
        ).properties(height=295)
        bars = base_chart.mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=48).encode(
            color=alt.Color("색상:N", scale=None, legend=None),
            tooltip=[alt.Tooltip("항목:N", title="항목"), alt.Tooltip("금액(원):Q", title="금액(원)", format=",.0f")],
        )
        labels = base_chart.mark_text(dy=-10, fontSize=12.5, fontWeight="bold", color="#F8FAFC").encode(
            text=alt.Text("금액(원):Q", format=",.0f")
        )
        final_chart = (bars + labels).configure_view(strokeWidth=0).configure(background="transparent")
        st.altair_chart(final_chart, use_container_width=True)

with tab2:
    c1, c2 = st.columns([3, 1])
    with c1:
        facility_name = st.text_input("리포트 상단 기관명", value=f"행복 {facility_type}")
    with c2:
        bw_mode = st.checkbox("흑백 인쇄 모드", value=False)
    report_salaries = {**active_salaries, "시설장": 0} if (app_mode == "시뮬레이션 모드" and owner_concurrent) else active_salaries
    report_rates = {**rates, "hourly_caregiver_ratio": hourly_ratio_pct / 100.0} if (app_mode == "시뮬레이션 모드" and facility_type == "방문요양") else rates
    components.html(render_a4_report(
        facility_name, facility_type, current_n, avg_days, legal_staff, actual_staff, report_salaries, report_rates,
        total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
        total_labor_cost, fixed_rent, fixed_util, total_var_cost, total_expense, net_profit, labor_ratio, bw_mode
    ), height=1120, scrolling=True)

with tab3:
    if not gsheets_connected:
        st.warning("⚠️ 구글 시트 Secrets 연결 후 등록/수정 저장 기능이 활성화됩니다.")
    reg_tab1, reg_tab2 = st.tabs(["👴 수급자 신규 등록", "👩‍⚕️ 종사자 신규 등록"])
    with reg_tab1:
        default_unit = "1일" if facility_type in ["요양원", "노인요양공동생활가정"] else ("8~10시간" if facility_type == "주간보호" else "180분")
        default_days = 30 if facility_type in ["요양원", "노인요양공동생활가정"] else (22 if facility_type == "주간보호" else 20)
        with st.form("form_add_client", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                c_name = st.text_input("수급자 성명*")
                c_grade = st.selectbox("장기요양등급*", ["1등급", "2등급", "3등급", "4등급", "5등급", "인지지원"])
                c_copay = st.selectbox("본인부담률*", [0.20, 0.15, 0.12, 0.09, 0.06, 0.00], format_func=lambda x: f"{int(x*100)}%")
            with c2:
                c_status = st.selectbox("이용상태", ["이용중", "입원중", "대기", "퇴소"])
                c_start = st.date_input("입소/이용 개시일", value=date.today())
                c_unit = st.text_input("주 이용단위", value=default_unit)
            with c3:
                c_days = st.number_input("월 이용일수", 1, 31, default_days)
                c_overnight = st.number_input("외박/입원일수", 0, 31, 0)
                c_room_fee = st.number_input("월 상급침실료 (원)", min_value=0, step=50000, value=0)
            if st.form_submit_button("💾 수급자 저장", use_container_width=True, disabled=not gsheets_connected):
                if c_name.strip():
                    new_id = generate_next_id(df_clients, "client_id", "C")
                    append_row_to_sheet("수급자", {"client_id": new_id, "facility_type": facility_type, "name": c_name.strip(), "grade": c_grade, "copay_rate": c_copay, "status": c_status, "start_date": c_start.strftime("%Y-%m-%d"), "end_date": "", "monthly_days": int(c_days), "overnight_days": int(c_overnight), "service_unit": c_unit.strip(), "room_extra_fee": int(c_room_fee)})
                    st.success(f"✅ [{new_id}] 저장 완료")
                    st.rerun()
    with reg_tab2:
        with st.form("form_add_staff", clear_on_submit=True):
            s1, s2, s3 = st.columns(3)
            with s1:
                s_name = st.text_input("종사자 성명*")
                s_role = st.selectbox("직종*", ["시설장", "사무국장", "사회복지사", "간호사", "간호조무사", "물리치료사", "요양보호사", "영양사", "조리원"])
                s_emp_type = st.selectbox("고용형태", ["정규직", "계약직", "시급제"])
            with s2:
                s_status = st.selectbox("재직상태", ["재직", "휴직", "퇴사"])
                s_hire = st.date_input("입사일", value=date.today())
                s_hours = st.number_input("월 소정근로시간", 1, 250, 160)
            with s3:
                s_base = st.number_input("기본급 / 시급 (원)", min_value=0, step=100000, value=2400000)
                s_allow = st.number_input("고정수당 (원)", min_value=0, step=50000, value=100000)
                s_night = st.number_input("월 야간근무 횟수", 0, 20, 0)
            if st.form_submit_button("💾 종사자 저장", use_container_width=True, disabled=not gsheets_connected):
                if s_name.strip():
                    new_id = generate_next_id(df_staff, "staff_id", "S")
                    append_row_to_sheet("종사자", {"staff_id": new_id, "facility_type": facility_type, "name": s_name.strip(), "role": s_role, "emp_type": s_emp_type, "status": s_status, "hire_date": s_hire.strftime("%Y-%m-%d"), "work_hours": int(s_hours), "base_salary": int(s_base), "fixed_allowance": int(s_allow), "night_shifts": int(s_night)})
                    st.success(f"✅ [{new_id}] 저장 완료")
                    st.rerun()

with tab4:
    st.subheader(f"🗓️ {facility_type} 월별 실적 마감 저장")
    with st.form("form_monthly_close"):
        c1, c2 = st.columns([1, 2])
        with c1:
            close_ym = st.text_input("마감 년월 (YYYY-MM)", value=date.today().strftime("%Y-%m"))
        with c2:
            close_memo = st.text_input("마감 메모")
        if st.form_submit_button("💾 월별 마감 데이터 저장", use_container_width=True, disabled=not gsheets_connected):
            save_monthly_closing({
                "close_ym": close_ym.strip(), "facility_type": facility_type, "client_cnt": int(current_n),
                "total_revenue": int(total_revenue), "care_revenue": int(total_care_revenue),
                "non_covered_revenue": int(non_covered_revenue), "bonus_revenue": int(bonus_revenue),
                "penalty_amount": int(penalty_amount), "labor_cost": int(total_labor_cost),
                "fixed_cost": int(fixed_rent + fixed_util), "var_cost": int(total_var_cost),
                "total_expense": int(total_expense), "net_profit": int(net_profit),
                "labor_ratio": round(float(labor_ratio), 1), "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "memo": close_memo.strip(),
            }, df_closing)
            st.success(f"✅ {close_ym} 마감 저장 완료")
            st.rerun()

    fac_close = df_closing[df_closing["facility_type"] == facility_type].sort_values("close_ym") if not df_closing.empty else pd.DataFrame()
    if fac_close.empty:
        st.info("아직 저장된 월별 마감 데이터가 없습니다.")
    else:
        st.line_chart(fac_close.set_index("close_ym")[["total_revenue", "labor_cost", "net_profit"]].rename(columns={"total_revenue": "총매출", "labor_cost": "인건비", "net_profit": "순수익"}))
