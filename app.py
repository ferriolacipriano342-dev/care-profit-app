import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import altair as alt
import math
import json
import re
import html
import requests
import uuid
import os
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN

_DESKTOP_ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "care_insight_desktop.ico")
st.set_page_config(
    page_title="장기요양 기관 수익·인력 통합 관리",
    page_icon=_DESKTOP_ICON_PATH if os.path.exists(_DESKTOP_ICON_PATH) else "🏥",
    layout="wide",
)

# 전 양식 미리보기 공통 확대·축소(Zoom) 컨트롤 바 (60%~160%, 10% 단위, PC+모바일 공통 · 인쇄 시 100% 고정)
A4_MOBILE_ZOOM_BAR_HTML = (
    '<style>'
    '.a4-zoom-bar { display: flex !important; justify-content: flex-end; align-items: center; gap: 6px; max-width: 210mm; margin: 0 auto 8px auto; padding: 6px 10px; background: linear-gradient(135deg, #0F172A 0%, #172033 100%); border: 1px solid rgba(52, 211, 153, 0.35); border-radius: 9px; box-shadow: 0 3px 10px rgba(2,6,23,0.22); }'
    '.a4-zoom-bar .az-lbl { margin-right: auto; font-size: 11.5px; font-weight: 700; color: #94A3B8; white-space: nowrap; }'
    '.a4-zoom-bar .mz-btn { background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 7px; padding: 5px 12px; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap; transition: all 0.15s ease; }'
    '.a4-zoom-bar .mz-btn:hover { background: #334155; border-color: #6EE7B7; }'
    '.a4-zoom-bar .mz-reset { background: #0F3D3E; border-color: #10B981; color: #A7F3D0; min-width: 66px; text-align: center; }'
    '.a4-preview-wrapper { overflow-x: auto !important; max-width: 100% !important; -webkit-overflow-scrolling: touch; }'
    '@media screen and (max-width: 768px) { .a4-zoom-bar { justify-content: center; position: sticky; top: 0; z-index: 999; } .a4-zoom-bar .az-lbl { display: none; } .a4-zoom-bar .mz-btn { flex: 1; padding: 7px 6px; } }'
    '@media print { .a4-zoom-bar, .mobile-zoom-bar, .mobile-zoom-hint { display: none !important; } .a4-preview-wrapper, .a4-zoom-stage, .a4-sheet { zoom: 100% !important; transform: none !important; width: 100% !important; margin-bottom: 0 !important; overflow: visible !important; } }'
    '</style>'
    '<div class="a4-zoom-bar mobile-zoom-bar no-print">'
    '<span class="az-lbl">🔎 화면 배율 조절 (60% ~ 160% · 인쇄 시 100% 자동 고정)</span>'
    '<button type="button" class="mz-btn" data-mz="out">🔍- 축소</button>'
    '<button type="button" class="mz-btn mz-reset" data-mz="reset">100%</button>'
    '<button type="button" class="mz-btn" data-mz="in">🔍+ 확대</button>'
    '</div>'
    '<div class="mobile-zoom-hint no-print">📱 두 손가락으로 확대·축소하거나 상단 버튼으로 글씨 크기를 조절한 뒤 좌우로 밀어 확인하세요.</div>'
)

A4_MOBILE_ZOOM_SCRIPT = """
<script>
(function() {
    if (window.__a4PinchZoomReady) return;
    window.__a4PinchZoomReady = true;
    var MIN_S = 0.6, MAX_S = 1.6, STEP = 0.1;
    var curScale = 1.0, startDist = 0, startScale = 1.0, pinching = false;
    var wrap = document.querySelector('.a4-preview-wrapper');
    var stage = document.querySelector('.a4-zoom-stage') || document.querySelector('.a4-sheet');
    var resetBtn = document.querySelector('.a4-zoom-bar [data-mz="reset"]') || document.querySelector('.mobile-zoom-bar [data-mz="reset"]');

    function clamp(v) { return Math.min(MAX_S, Math.max(MIN_S, Math.round(v * 100) / 100)); }
    function applyZoom(nextS) {
        curScale = clamp(nextS);
        if (stage) {
            if (Math.abs(curScale - 1.0) < 0.005) {
                stage.style.zoom = '';
                stage.style.transform = '';
                stage.style.transformOrigin = 'top left';
                stage.style.width = '';
                stage.style.marginBottom = '';
            } else {
                stage.style.transformOrigin = 'top left';
                stage.style.transform = 'scale(' + curScale + ')';
                stage.style.width = curScale < 1 ? (100 / curScale) + '%' : '100%';
                var baseH = stage.offsetHeight || 0;
                stage.style.marginBottom = curScale > 1 ? Math.round(baseH * (curScale - 1)) + 'px' : '';
            }
        }
        if (wrap) {
            wrap.style.overflowX = 'auto';
            wrap.style.maxWidth = '100%';
            wrap.style.webkitOverflowScrolling = 'touch';
        }
        if (resetBtn) {
            resetBtn.textContent = Math.round(curScale * 100) + '%';
        }
    }

    document.querySelectorAll('.a4-zoom-bar [data-mz], .mobile-zoom-bar [data-mz]').forEach(function(btn) {
        btn.addEventListener('click', function() {
            var act = btn.getAttribute('data-mz');
            if (act === 'in') applyZoom(curScale + STEP);
            else if (act === 'out') applyZoom(curScale - STEP);
            else applyZoom(1.0);
        });
    });

    function dist(touches) {
        var dx = touches[0].clientX - touches[1].clientX;
        var dy = touches[0].clientY - touches[1].clientY;
        return Math.hypot ? Math.hypot(dx, dy) : Math.sqrt(dx * dx + dy * dy);
    }

    var targetEl = wrap || document.body;
    if (targetEl) {
        targetEl.addEventListener('touchstart', function(e) {
            if (e.touches && e.touches.length === 2) {
                pinching = true;
                startDist = dist(e.touches) || 1;
                startScale = curScale;
            }
        }, { passive: true });
        targetEl.addEventListener('touchmove', function(e) {
            if (pinching && e.touches && e.touches.length === 2) {
                e.preventDefault();
                var curDist = dist(e.touches);
                if (startDist > 0) applyZoom(startScale * (curDist / startDist));
            }
        }, { passive: false });
        targetEl.addEventListener('touchend', function(e) {
            if (!e.touches || e.touches.length < 2) pinching = false;
        }, { passive: true });
    }

    window.addEventListener('beforeprint', function() {
        if (stage) {
            stage.style.zoom = '100%';
            stage.style.transform = '';
            stage.style.width = '';
            stage.style.marginBottom = '';
        }
    });
    window.addEventListener('afterprint', function() { applyZoom(curScale); });
})();
</script>
"""

# 스마트폰(iOS Safari / Android Chrome) 뷰포트 잠금 해제 + 부모 문서 2손가락 터치 핀치 줌 컨트롤러
components.html(
    """
    <script>
    (function() {
        var TARGET_CONTENT = "width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes";
        function unlockViewport(doc) {
            if (!doc || !doc.head) return;
            var meta = doc.querySelector('meta[name="viewport"]');
            if (!meta) {
                meta = doc.createElement('meta');
                meta.setAttribute('name', 'viewport');
                doc.head.appendChild(meta);
            }
            if (meta.getAttribute('content') !== TARGET_CONTENT) {
                meta.setAttribute('content', TARGET_CONTENT);
            }
        }
        function installParentPinchZoom(pWin, pDoc) {
            if (!pWin || !pDoc || pWin.__careParentPinchZoomInstalled) return;
            pWin.__careParentPinchZoomInstalled = true;
            var MIN_S = 0.6, MAX_S = 2.5;
            var activeEl = null, startDist = 0, startScale = 1.0, pinching = false;

            function dist(ts) {
                var dx = ts[0].clientX - ts[1].clientX;
                var dy = ts[0].clientY - ts[1].clientY;
                return Math.hypot ? Math.hypot(dx, dy) : Math.sqrt(dx * dx + dy * dy);
            }
            function pickTarget(node) {
                if (node && node.closest) {
                    var hit = node.closest('.a4-preview-wrapper, .a4-sheet, .stDataFrame, [data-testid="stTable"], [data-testid="stExpanderDetails"]');
                    if (hit) return hit;
                }
                return pDoc.querySelector('[data-testid="stMain"] .block-container') || pDoc.body;
            }
            pDoc.addEventListener('touchstart', function(e) {
                if (e.touches && e.touches.length === 2) {
                    activeEl = pickTarget(e.target);
                    if (!activeEl) return;
                    pinching = true;
                    startDist = dist(e.touches) || 1;
                    startScale = parseFloat(activeEl.getAttribute('data-pinch-scale') || '1') || 1.0;
                }
            }, { passive: true });
            pDoc.addEventListener('touchmove', function(e) {
                if (pinching && activeEl && e.touches && e.touches.length === 2) {
                    e.preventDefault();
                    var s = Math.min(MAX_S, Math.max(MIN_S, Math.round(startScale * (dist(e.touches) / startDist) * 100) / 100));
                    activeEl.setAttribute('data-pinch-scale', String(s));
                    if (Math.abs(s - 1.0) < 0.02) {
                        activeEl.style.transform = '';
                        activeEl.style.transformOrigin = 'top left';
                    } else {
                        activeEl.style.transformOrigin = 'top left';
                        activeEl.style.transform = 'scale(' + s + ')';
                        if (activeEl.parentElement) {
                            activeEl.parentElement.style.overflow = 'auto';
                            activeEl.parentElement.style.webkitOverflowScrolling = 'touch';
                        }
                    }
                }
            }, { passive: false });
            pDoc.addEventListener('touchend', function(e) {
                if (!e.touches || e.touches.length < 2) pinching = false;
            }, { passive: true });
        }
        function applyAll() {
            try {
                unlockViewport(window.parent.document);
                installParentPinchZoom(window.parent, window.parent.document);
            } catch (e) {}
            try { unlockViewport(document); } catch (e) {}
        }
        applyAll();
        setTimeout(applyAll, 400);
        setTimeout(applyAll, 1500);
    })();
    </script>
    """,
    height=0,
)

st.markdown(
    """
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Pretendard', 'Noto Sans KR', -apple-system, BlinkMacSystemFont, sans-serif !important;
        touch-action: pan-x pan-y pinch-zoom !important;
    }

    [data-testid="stAppViewContainer"], [data-testid="stMain"], iframe, .a4-preview-wrapper, .a4-sheet, .print-container {
        touch-action: pan-x pan-y pinch-zoom !important;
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
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 0.75rem !important;
        padding-bottom: 1rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.45rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: #161b26 !important;
        border: 1px solid #2a3447 !important;
        border-radius: 10px !important;
        margin-bottom: 2px !important;
        overflow: hidden;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] details {
        background: #161b26 !important;
        border: none !important;
        border-radius: 10px !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        padding: 0.52rem 0.72rem !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #F1F5F9 !important;
        white-space: nowrap !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        white-space: nowrap !important;
        font-size: 13.5px !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
        background: rgba(59, 130, 246, 0.12) !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
        padding: 0.35rem 0.7rem 0.7rem 0.7rem !important;
        border-top: 1px solid rgba(42, 52, 71, 0.85) !important;
    }
    /* 사이드바 전역 한글 단어 잘림 방지 (keep-all) 및 균형 타이포그래피 */
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] [data-testid="stExpander"] summary,
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        word-break: keep-all !important;
        overflow-wrap: break-word !important;
        line-height: 1.4 !important;
    }
    [data-testid="stSidebar"] button {
        font-size: 13.8px !important;
        font-weight: 700 !important;
        padding: 7px 8px !important;
    }
    /* 사이드바 고시인성 기관 유형 선택 카드 (#0f172a + 1.5px #10b981) */
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
        background: #0f172a !important;
        border: 1.5px solid #10b981 !important;
        border-radius: 12px !important;
        padding: 12px 11px !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.42) !important;
        margin: 4px 0 !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] button {
        min-height: 38px !important;
        padding: 7px 12px !important;
        justify-content: center !important;
        text-align: center !important;
        white-space: nowrap !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] button p {
        font-size: 14px !important;
        font-weight: 700 !important;
        color: #E2E8F0 !important;
        line-height: 1.35 !important;
        margin: 0 !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] button[data-testid="stBaseButton-primary"] {
        background: rgba(16, 185, 129, 0.22) !important;
        border: 1.5px solid #10b981 !important;
        box-shadow: 0 0 12px rgba(16, 185, 129, 0.25) !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] button[data-testid="stBaseButton-primary"] p {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] > div[role="radiogroup"] {
        gap: 5px !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        background: rgba(15, 23, 42, 0.55) !important;
        border: 1px solid rgba(148, 163, 184, 0.16) !important;
        border-radius: 8px !important;
        padding: 7px 10px !important;
        margin: 0 !important;
        width: 100% !important;
        transition: all 0.15s ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label p {
        font-size: 12.6px !important;
        line-height: 1.4 !important;
        color: #CBD5E1 !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background: rgba(16, 185, 129, 0.15) !important;
        border-color: #10b981 !important;
        box-shadow: 0 0 0 1px rgba(16, 185, 129, 0.25) !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
        color: #10b981 !important;
        font-weight: 700 !important;
    }
    /* 사이드바 2단 숫자 입력칸 반듯한 대칭 정렬 */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label p {
        font-size: 12.4px !important;
        font-weight: 600 !important;
        color: #CBD5E1 !important;
        white-space: nowrap !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInput"] input {
        font-size: 13px !important;
        height: 36px !important;
    }

    .block-container {
        padding-top: 3.8rem !important;
        padding-bottom: 1.5rem !important;
        max-width: 1400px;
    }

    h1 { font-size: 24px !important; padding: 0.25rem 0 !important; }
    h2, h3 { font-size: 17px !important; padding: 0.2rem 0 !important; color: #F8FAFC !important; font-weight: 600 !important; }
    [data-testid="stMetricValue"] { font-size: 24px !important; }
    [data-testid="stMetricLabel"] { font-size: 13px !important; }
    [data-testid="stMetric"] { padding: 0 !important; }
    [data-testid="stVerticalBlock"] { gap: 0.65rem !important; }
    hr { margin: 0.6rem 0 !important; border-color: rgba(148, 163, 184, 0.16) !important; }

    /* 메인 내비게이션 탭 잘림 방지 (반응형 균등·줄바꿈 허용 + 통일된 규격) */
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        display: flex !important;
        flex-wrap: wrap !important;
        justify-content: center !important;
        gap: 6px 8px !important;
        overflow-x: visible !important;
        border-bottom: 1px solid rgba(148, 163, 184, 0.18) !important;
        padding: 4px 0 8px 0 !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"] {
        height: 36px !important;
        min-height: 36px !important;
        padding: 6px 11px !important;
        font-size: 12.8px !important;
        font-weight: 600 !important;
        color: #CBD5E1 !important;
        background: #141b26 !important;
        border: 1px solid #243044 !important;
        border-radius: 8px !important;
        white-space: nowrap !important;
        letter-spacing: -0.01em !important;
        transition: all 0.15s ease !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"]:hover {
        border-color: rgba(52, 211, 153, 0.55) !important;
        color: #F8FAFC !important;
        background: #1a2434 !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, #0f3d3e 0%, #134e4a 100%) !important;
        border-color: #10b981 !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 10px rgba(16, 185, 129, 0.22) !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        display: none !important;
    }
    /* 프리미엄 B2B 중앙 메인 헤더 */
    .hero-header {
        text-align: center;
        padding: 18px 22px 18px 22px;
        margin-bottom: 12px;
        border-radius: 16px;
        background: radial-gradient(circle at top center, rgba(16, 185, 129, 0.14) 0%, rgba(15, 23, 42, 0.94) 62%), linear-gradient(135deg, #111827 0%, #0B1220 100%);
        border: 1px solid rgba(52, 211, 153, 0.28);
        box-shadow: 0 10px 28px rgba(2, 6, 23, 0.45);
    }
    .hero-sublabel {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.18em;
        color: #34D399;
        text-transform: uppercase;
        margin-bottom: 6px;
    }
    .hero-status-bar {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        align-items: center;
        gap: 8px;
        margin-top: 12px;
    }
    .hero-pill-gold {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        color: #FDE68A;
        background: linear-gradient(135deg, rgba(180, 83, 9, 0.30) 0%, rgba(120, 53, 15, 0.25) 100%);
        border: 1px solid rgba(251, 191, 36, 0.48);
    }
    .hero-pill-emerald {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 13px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        color: #A7F3D0;
        background: rgba(16, 185, 129, 0.16);
        border: 1px solid rgba(52, 211, 153, 0.45);
        backdrop-filter: blur(8px);
    }
    .hero-facility-glass {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        margin-top: 12px;
        padding: 9px 24px;
        border-radius: 999px;
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.16), rgba(6, 182, 212, 0.12));
        border: 1px solid rgba(52, 211, 153, 0.45);
        box-shadow: 0 4px 20px rgba(16, 185, 129, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        backdrop-filter: blur(10px);
        color: #F0FDF4;
        font-size: 17px;
        font-weight: 700;
        letter-spacing: -0.015em;
    }
    .hero-facility-glass .sep {
        color: rgba(52, 211, 153, 0.65);
        font-weight: 400;
    }
    .hero-facility-glass .ftype {
        color: #6EE7B7;
        font-weight: 700;
    }
    /* 프리미엄 딥 슬레이트 & 에메랄드-네이비 슬림 버튼 통일 (원색 빨강 제거) */
    button[data-testid="stBaseButton-secondary"],
    button[data-testid="stBaseButton-secondaryFormSubmit"] {
        background: #141b26 !important;
        border: 1px solid #263142 !important;
        color: #cbd5e1 !important;
        min-height: 38px !important;
        padding: 6px 12px !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        transition: all 0.15s ease !important;
    }
    button[data-testid="stBaseButton-secondary"]:hover,
    button[data-testid="stBaseButton-secondaryFormSubmit"]:hover {
        background: #1b2535 !important;
        border-color: #10b981 !important;
        color: #f8fafc !important;
    }
    button[data-testid="stBaseButton-primary"],
    button[data-testid="stBaseButton-primaryFormSubmit"] {
        background: linear-gradient(135deg, #0f3d3e 0%, #134e4a 100%) !important;
        border: 1px solid #10b981 !important;
        color: #ffffff !important;
        min-height: 38px !important;
        padding: 6px 12px !important;
        font-size: 13.5px !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
        box-shadow: 0 3px 12px rgba(16, 185, 129, 0.22) !important;
        transition: all 0.15s ease !important;
    }
    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
        background: linear-gradient(135deg, #115e59 0%, #0f766e 100%) !important;
        border-color: #34d399 !important;
        color: #ffffff !important;
    }
    .forms-mini-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        padding: 7px 12px;
        margin: 0 0 10px 0;
        border-radius: 8px;
        background: #141b26;
        border: 1px solid #263142;
        font-size: 12.5px;
        color: #cbd5e1;
        line-height: 1.35;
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
    .hero-header {
        position: relative;
        padding: 18px 20px 30px 20px;
    }
    .hero-title { margin: 0 0 12px 0; }
    .hero-facility {
        display: inline-block;
        font-size: 22px;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #FFFFFF;
        padding: 9px 30px;
        border-radius: 9999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        box-shadow: 0 6px 22px rgba(2, 6, 23, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.25);
        text-shadow: 0 1px 2px rgba(2, 6, 23, 0.35);
    }
    .hero-facility-label {
        display: block;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.14em;
        color: #94A3B8;
        margin-bottom: 6px;
    }
    .hero-brand {
        position: absolute;
        left: 16px;
        bottom: 9px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 11.5px;
        font-weight: 600;
        color: #E2C779;
        padding: 2px 11px;
        border-radius: 9999px;
        background: rgba(15, 23, 42, 0.72);
        border: 1px solid rgba(234, 179, 8, 0.32);
        letter-spacing: -0.01em;
    }
    .hero-mode {
        position: absolute;
        right: 16px;
        bottom: 9px;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 11.5px;
        font-weight: 600;
        color: #94A3B8;
        padding: 2px 10px;
        border-radius: 9999px;
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(148, 163, 184, 0.2);
    }
    .hero-mode-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #10B981;
        display: inline-block;
    }
    .section-title-flat {
        font-size: 16.5px;
        font-weight: 700;
        color: #F8FAFC;
        display: flex;
        align-items: center;
        gap: 8px;
        margin: 6px 0 0 0;
    }
    .section-divider {
        height: 1px;
        background: rgba(148, 163, 184, 0.14);
        margin: 2px 0 10px 0;
    }
    .status-opt {
        background: rgba(148, 163, 184, 0.12);
        color: #CBD5E1;
        border: 1px solid rgba(148, 163, 184, 0.28);
    }
    .bonus-bar {
        margin-top: 12px;
        padding: 10px 14px;
        border-radius: 10px;
        font-size: 13.5px;
        font-weight: 600;
        line-height: 1.45;
    }
    .bonus-ok {
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.16) 0%, rgba(59, 130, 246, 0.14) 100%);
        color: #6EE7B7;
        border: 1px solid rgba(16, 185, 129, 0.38);
    }
    .bonus-none {
        background: rgba(15, 23, 42, 0.58);
        color: #CBD5E1;
        border: 1px solid rgba(148, 163, 184, 0.22);
    }
    .bonus-blocked {
        background: rgba(244, 63, 94, 0.14);
        color: #FDA4AF;
        border: 1px solid rgba(251, 113, 133, 0.36);
    }
    .grade-dark-tbl {
        width: 100%;
        border-collapse: collapse;
        font-size: 12px;
        margin-top: 4px;
    }
    .grade-dark-tbl th, .grade-dark-tbl td {
        border: 1px solid rgba(148, 163, 184, 0.2);
        padding: 7px 8px;
        line-height: 1.4;
        vertical-align: middle;
    }
    .grade-dark-tbl th {
        background: rgba(15, 23, 42, 0.85);
        color: #CBD5E1;
        font-weight: 700;
        text-align: center;
    }
    .grade-dark-tbl td { color: #E2E8F0; }
    .grade-dark-tbl .g-grade { text-align: center; font-weight: 700; color: #93C5FD; white-space: nowrap; }
    .grade-dark-tbl .g-rng { text-align: center; white-space: nowrap; font-weight: 600; }
    .grade-dark-tbl .g-desc { color: #CBD5E1; font-size: 11.5px; }
    .grade-dark-tbl .g-elig { text-align: center; white-space: nowrap; }
    .g-pill { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .g-pill-ok { background: rgba(16, 185, 129, 0.18); color: #6EE7B7; border: 1px solid rgba(16, 185, 129, 0.38); }
    .g-pill-warn { background: rgba(245, 158, 11, 0.18); color: #FCD34D; border: 1px solid rgba(245, 158, 11, 0.38); }
    .g-pill-no { background: rgba(244, 63, 94, 0.16); color: #FDA4AF; border: 1px solid rgba(251, 113, 133, 0.36); }
    .step-flow {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 4px;
        margin: 4px 0 12px 0;
        flex-wrap: wrap;
    }
    .step-chip {
        flex: 1;
        min-width: 96px;
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(96, 165, 250, 0.28);
        border-radius: 9px;
        padding: 7px 6px;
        text-align: center;
    }
    .step-chip span { display: block; font-size: 11.5px; font-weight: 700; color: #93C5FD; }
    .step-chip small { display: block; font-size: 10.5px; color: #94A3B8; margin-top: 2px; }
    .step-arrow { color: #64748B; font-weight: 700; font-size: 13px; }
    @page { size: A4 portrait; margin: 14mm 14mm 15mm 14mm; }
    @media print {
        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main, .block-container {
            overflow: visible !important;
            height: auto !important;
            max-height: none !important;
            padding-top: 0 !important;
            margin-top: 0 !important;
        }
        [data-testid="stSidebar"], [data-testid="stHeader"], .stDeployButton { display: none !important; }
        .print-box, tr, .official-footer { break-inside: avoid !important; page-break-inside: avoid !important; }
        h1, h2, h3, .section-header { break-after: avoid !important; page-break-after: avoid !important; }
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
    "시설장": 3500000, "사무국장": 3000000, "사회복지사": 2700000,
    "간호(조무)사": 2700000, "간호/물리치료사": 2700000, "물리치료사": 2900000,
    "요양보호사": 2450000, "영양사": 2800000, "조리원": 2400000,
    "촉탁의사": 1000000, "기타 실무 인력": 2450000,
}

FACILITY_DIRECTOR_SALARIES = {
    "노인요양공동생활가정": 3200000,
    "요양원": 3500000,
    "주간보호": 3500000,
    "방문요양": 3200000,
}

CLOSING_COLUMNS = [
    "close_ym", "facility_type", "client_cnt", "total_revenue",
    "care_revenue", "non_covered_revenue", "bonus_revenue", "penalty_amount",
    "labor_cost", "fixed_cost", "var_cost", "total_expense",
    "net_profit", "labor_ratio", "saved_at", "memo"
]

def get_sample_data():
    df_fees = pd.DataFrame([
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "1등급", "service_unit": "1일", "unit_fee": 83460, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "2등급", "service_unit": "1일", "unit_fee": 77420, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "3등급", "service_unit": "1일", "unit_fee": 73120, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "4등급", "service_unit": "1일", "unit_fee": 73120, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "5등급", "service_unit": "1일", "unit_fee": 73120, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "노인요양공동생활가정", "grade": "인지지원등급", "service_unit": "1일", "unit_fee": 73120, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "1등급", "service_unit": "1일", "unit_fee": 93070, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "2등급", "service_unit": "1일", "unit_fee": 86340, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "3등급", "service_unit": "1일", "unit_fee": 81540, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "4등급", "service_unit": "1일", "unit_fee": 81540, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "5등급", "service_unit": "1일", "unit_fee": 81540, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "요양원", "grade": "인지지원등급", "service_unit": "1일", "unit_fee": 81540, "nhis_rate": 0.80, "meal_fee": 12000, "snack_fee": 3000},
        {"year": 2026, "facility_type": "주간보호", "grade": "1등급", "service_unit": "8~10시간", "unit_fee": 65010, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "2등급", "service_unit": "8~10시간", "unit_fee": 60210, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "3등급", "service_unit": "8~10시간", "unit_fee": 55580, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "4등급", "service_unit": "8~10시간", "unit_fee": 53930, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "5등급", "service_unit": "8~10시간", "unit_fee": 52260, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
        {"year": 2026, "facility_type": "주간보호", "grade": "인지지원등급", "service_unit": "8~10시간", "unit_fee": 52260, "nhis_rate": 0.85, "meal_fee": 5000, "snack_fee": 2000},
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

SHEET_NAMES = ["수급자_관리", "종사자_관리", "월별_마감", "서식_저장내역"]

LEGAL_DISCLAIMER_TEXT = "※ 본 프로그램의 산출 결과 및 서식은 경영·행정 참고용이며, 최종 법령 해석 및 행정·세무 신고 책임은 해당 기관에 있습니다."

def _get_admin_credentials():
    code = "CAREADMIN"
    pin = "571013"
    try:
        adm = st.secrets.get("admin", None)
        if adm:
            code = str(adm.get("code", code)).strip() or code
            pin = str(adm.get("pin", pin)).strip() or pin
    except Exception:
        pass
    rt_pin = str(st.session_state.get("runtime_admin_pin", "")).strip()
    if rt_pin:
        pin = rt_pin
    return code.upper(), pin

def _try_update_local_admin_pin(adm_code, new_pin):
    """로컬 실행 환경(.streamlit/secrets.toml 존재 시)의 관리자 PIN을 자동 갱신."""
    import os
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".streamlit", "secrets.toml"),
        os.path.join(os.getcwd(), ".streamlit", "secrets.toml"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    txt = f.read()
                if "[admin]" in txt:
                    new_txt = re.sub(
                        r'(\[admin\][^\[]*?pin\s*=\s*)"[^"]*"',
                        rf'\g<1>"{new_pin}"',
                        txt,
                        count=1,
                        flags=re.DOTALL,
                    )
                else:
                    new_txt = txt.rstrip() + f'\n\n[admin]\ncode = "{adm_code}"\npin = "{new_pin}"\n'
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_txt)
                return True
            except Exception:
                return False
    return False

def _get_configured_clients():
    """st.secrets['clients']에서 등록된 고객사 목록을 {CODE: {pin, name, type, url}} 형태로 반환."""
    clients = {}
    try:
        raw = st.secrets.get("clients", None)
        if raw:
            for k, v in dict(raw).items():
                if not isinstance(v, (dict,)) and not hasattr(v, "get"):
                    continue
                code = str(k).strip().upper()
                clients[code] = {
                    "code": code,
                    "pin": str(v.get("pin", "")).strip(),
                    "name": str(v.get("name", code)).strip() or code,
                    "type": str(v.get("type", "노인요양공동생활가정")).strip() or "노인요양공동생활가정",
                    "url": str(v.get("url", "")).strip(),
                }
    except Exception:
        pass
    return clients

def _get_secrets_apps_script_url():
    try:
        for k in ("APPS_SCRIPT_URL", "WEB_APP_URL", "GSHEET_URL"):
            val = str(st.secrets.get(k, "")).strip()
            if val:
                return val
    except Exception:
        pass
    return ""

def get_apps_script_url():
    auth = st.session_state.get("auth_state")
    if isinstance(auth, dict):
        role = auth.get("role")
        if role == "demo":
            return ""
        if role == "client":
            # 일반 고객사는 오직 본인 전용 구글 시트 URL만 사용 (완전 격리)
            return str(auth.get("url", "")).strip()
        if role == "admin":
            custom = str(st.session_state.get("custom_apps_script_url", "")).strip()
            if custom:
                return custom
            sel_client_code = str(st.session_state.get("admin_selected_client_code", "")).strip()
            if sel_client_code and sel_client_code != "__DEFAULT__":
                cfg = _get_configured_clients().get(sel_client_code)
                if cfg and cfg.get("url"):
                    return cfg["url"]
            return _get_secrets_apps_script_url()
    custom = str(st.session_state.get("custom_apps_script_url", "")).strip()
    if custom:
        return custom
    return _get_secrets_apps_script_url()

@st.dialog("📖 원장님 사용 가이드 (FAQ)", width="large")
def show_user_guide_faq_dialog():
    st.caption("케어인사이트(Care Insight) 컨설팅 · 대표 신동근 | 장기요양기관 수익·인력 통합 관리 시스템 안내")
    with st.expander("Q1. 처음 접속했을 때 초기 데이터(기관 정보·수급자·종사자)는 어떻게 입력하나요?", expanded=True):
        st.markdown(
            "1. 좌측 사이드바 **`🏢 기관 기본 정보 설정`**을 열어 기관명, 기관기호, 시설장 성명, 전화번호, 주소를 입력합니다. (모든 A4 서식·리포트 하단 공식 푸터에 자동 반영됩니다.)\n"
            "2. 상단 **`➕ 수급자·종사자 등록/수정`** 탭에서 수급자와 종사자를 차례로 등록합니다.\n"
            "3. 등록된 인원은 하단 다크 카드 목록에서 **`✏️ 수정`**(기존 행 덮어쓰기) 또는 **`🗑️ 삭제`** 버튼으로 즉시 관리할 수 있으며, 좌측 실행 모드를 **`실제 운영 모드 (구글 시트)`**로 전환하면 실제 명단 기준으로 손익이 자동 계산됩니다."
        )
    with st.expander("Q2. 법정 인건비 의무비율과 '기타전출금' 경고는 어떻게 해석하나요?"):
        st.markdown(
            "- 보건복지부 고시에 따라 장기요양급여비용 대비 직접인건비 지출비율(노인요양공동생활가정 64.9%, 요양원 62.6%, 주간보호 49.4%, 방문요양 86.6% 등)을 충족해야 합니다.\n"
            "- 의무비율이 **미달**인 상태에서 기타전출금을 집행하면 지자체 지도점검 시 행정처분 위험이 있으므로, 품의서 상단에 붉은색 주의 경고가 자동 표시됩니다.\n"
            "- 비급여 식재료비·후원금·퇴직적립금은 기타전출금 재원에서 반드시 제외하고, 운영위원회 사전 보고 후 회의록을 함께 보관하시기 바랍니다."
        )
    with st.expander("Q3. A4 서식·리포트 인쇄 시 여백이나 글씨 크기가 잘릴 때는 어떻게 설정하나요?"):
        st.markdown(
            "1. 미리보기 상단의 **`🖨️ A4 인쇄 / PDF 저장`** 버튼을 클릭합니다.\n"
            "2. 브라우저 인쇄 창에서 **용지 크기: A4**, **배율: 기본값(100%)**, **여백: 기본값 또는 최소**, **배경 그래픽: 체크(권장)**으로 설정하시면 표 테두리와 색상이 가장 선명하게 출력됩니다.\n"
            "3. `[서식 3] 기타전출금 지출 품의서 · 운영위원회 보고서`는 2종 일괄 출력 시 자동으로 A4 2페이지로 깔끔하게 분리 인쇄됩니다."
        )
    with st.expander("Q4. 기관코드·접속 비밀번호(PIN) 변경이나 전용 구글 시트 연동은 어떻게 문의하나요?"):
        st.markdown(
            "- 고객사별 전용 구글 시트 URL 및 기관코드·PIN은 보안 설정(`Secrets`)으로 안전하게 격리 관리됩니다.\n"
            "- 비밀번호 변경, 신규 지점(기관) 추가, 전용 구글 시트 개설 및 회계·인력 맞춤 컨설팅은 **케어인사이트(Care Insight) 컨설팅(대표 신동근)**으로 문의해 주시면 즉시 반영해 드립니다."
        )
    with st.expander("Q5. 무료 체험(시뮬레이션) 모드와 정식 기관 로그인의 차이는 무엇인가요?"):
        st.markdown(
            "- **무료 체험 모드**: 구글 시트 연결 없이 브라우저 임시 세션에서만 동작하며, 모든 수익 시뮬레이션·A4 서식 미리보기·52항목 등급판정 시뮬레이터를 자유롭게 체험할 수 있습니다. (브라우저 새로고침 시 임시 데이터 초기화)\n"
            "- **정식 기관 로그인**: 부여받은 `기관코드`와 `PIN`으로 접속 시 해당 기관 전용 구글 시트에만 단독 연결되어 데이터가 영구 보관되며, 타 기관과 완벽히 격리됩니다."
        )
    st.markdown(
        f'<div style="margin-top:12px; padding:8px 12px; border-radius:6px; background:rgba(15,23,42,0.6); border:1px solid rgba(148,163,184,0.25); font-size:11.5px; color:#94A3B8; text-align:center;">{LEGAL_DISCLAIMER_TEXT}</div>',
        unsafe_allow_html=True,
    )

def render_auth_gate():
    """미인증 시 첫 화면 중앙에 모던 다크 카드 인증 게이트를 렌더링하고 st.stop() 호출."""
    if st.session_state.get("auth_state"):
        return
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] { display: none; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    _, mid_col, _ = st.columns([1.0, 1.45, 1.0])
    with mid_col:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                """
                <div style="text-align:center; padding:8px 6px 14px 6px; border-bottom:1px solid rgba(148,163,184,0.2); margin-bottom:16px;">
                    <div style="font-size:12px; font-weight:700; color:#60A5FA; letter-spacing:0.12em; margin-bottom:6px;">CARE INSIGHT CONSULTING</div>
                    <div style="font-size:22px; font-weight:800; color:#F8FAFC; line-height:1.35;">🔐 케어인사이트(Care Insight)<br>통합 관리 시스템 인증</div>
                    <div style="font-size:12.5px; color:#94A3B8; margin-top:8px;">✦ 케어인사이트(Care Insight) 컨설팅 · 대표 신동근</div>
                    <div style="font-size:11.8px; color:#64748B; margin-top:4px;">고객사별 고유 기관코드·PIN 인증으로 전용 구글 시트가 안전하게 격리 연결됩니다.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("auth_login_form", clear_on_submit=False):
                in_code = st.text_input("기관코드 (ID)", placeholder="예: HAPPY2026 또는 CAREADMIN")
                in_pin = st.text_input("접속 비밀번호 (PIN)", type="password", placeholder="부여받은 접속 비밀번호 입력")
                login_btn = st.form_submit_button("🚀 시스템 접속", type="primary", use_container_width=True)

            if login_btn:
                code_clean = in_code.strip().upper()
                pin_clean = in_pin.strip()
                adm_code, adm_pin = _get_admin_credentials()
                clients_map = _get_configured_clients()
                if not code_clean or not pin_clean:
                    st.error("기관코드(ID)와 접속 비밀번호(PIN)를 모두 입력해 주세요.")
                elif code_clean == adm_code and pin_clean == adm_pin:
                    st.session_state["auth_state"] = {
                        "role": "admin",
                        "code": adm_code,
                        "name": "통합 관리자",
                        "type": "노인요양공동생활가정",
                        "url": _get_secrets_apps_script_url(),
                    }
                    st.session_state["admin_selected_client_code"] = "__DEFAULT__"
                    st.cache_data.clear()
                    st.rerun()
                elif code_clean in clients_map and clients_map[code_clean]["pin"] == pin_clean:
                    cinfo = clients_map[code_clean]
                    st.session_state["auth_state"] = {
                        "role": "client",
                        "code": cinfo["code"],
                        "name": cinfo["name"],
                        "type": cinfo["type"],
                        "url": cinfo["url"],
                    }
                    st.session_state["sidebar_facility_type"] = cinfo["type"]
                    st.session_state[f"org_name_{cinfo['type']}"] = cinfo["name"]
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error("기관코드 또는 비밀번호(PIN)가 올바르지 않습니다. 담당 컨설턴트에게 확인해 주세요.")

            st.markdown("<div style='text-align:center; color:#64748B; font-size:12px; margin:10px 0 8px 0;'>— 또는 상담 · 시연용 체험 —</div>", unsafe_allow_html=True)
            if st.button("👀 무료 체험(시뮬레이션) 모드로 둘러보기", key="btn_demo_enter", use_container_width=True):
                st.session_state["auth_state"] = {
                    "role": "demo",
                    "code": "DEMO",
                    "name": "무료 체험 기관",
                    "type": "노인요양공동생활가정",
                    "url": "",
                }
                st.cache_data.clear()
                st.rerun()

            st.markdown(
                f'<div style="margin-top:14px; padding-top:10px; border-top:1px solid rgba(148,163,184,0.18); font-size:11px; color:#64748B; text-align:center; line-height:1.5;">{LEGAL_DISCLAIMER_TEXT}</div>',
                unsafe_allow_html=True,
            )
    st.stop()

def is_gsheets_configured():
    return bool(get_apps_script_url())

def _ensure_temp_db():
    if "temp_db" not in st.session_state or not isinstance(st.session_state["temp_db"], dict):
        st.session_state["temp_db"] = {
            "beneficiaries": [],
            "staff": [],
            "closings": [],
            "forms": [],
        }
    for k in ("beneficiaries", "staff", "closings", "forms"):
        st.session_state["temp_db"].setdefault(k, [])
    return st.session_state["temp_db"]

@st.cache_data(ttl=30, show_spinner=False)
def fetch_all_sheets(url):
    resp = requests.get(url, params={"action": "getAll"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        raise RuntimeError("Apps Script 응답 형식 오류")
    if data.get("status") == "error" or data.get("error"):
        raise RuntimeError(data.get("message") or data.get("error") or "Apps Script 조회 실패")
    return data

def post_to_apps_script(payload):
    url = get_apps_script_url()
    if not url:
        raise RuntimeError("APPS_SCRIPT_URL이 설정되지 않았습니다.")
    resp = requests.post(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "text/plain;charset=utf-8"},
        timeout=30,
    )
    resp.raise_for_status()
    result = resp.json()
    if not (result.get("status") == "success" or result.get("ok")):
        raise RuntimeError(result.get("message") or result.get("error") or "Apps Script 저장 실패")
    return result

def rows_to_df(rows, columns):
    if rows:
        return pd.DataFrame(rows).dropna(how="all")
    return pd.DataFrame(columns=columns)

def _safe_float(val, default=0.0):
    try:
        s = str(val).strip().replace("%", "").replace(",", "")
        if not s:
            return default
        f = float(s)
        if "%" in str(val) and f > 1.0:
            return f / 100.0
        return f
    except Exception:
        return default

def _safe_int(val, default=0):
    try:
        s = str(val).strip().replace(",", "")
        return int(float(s)) if s else default
    except Exception:
        return default

def filter_records_by_org(records, org_name, facility_type):
    oname = str(org_name or "").strip()
    ftype = str(facility_type or "").strip()
    out = []
    for r in (records or []):
        if not isinstance(r, dict):
            continue
        r_org = str(r.get("기관명", "")).strip()
        r_fac = str(r.get("기관유형", "")).strip()
        if r_org == oname and r_fac == ftype:
            out.append(r)
    return out

def format_korean_phone(raw):
    """숫자만 입력해도 한국 표준 전화번호·팩스 하이픈(-) 서식으로 자동 변환."""
    text = str(raw or "").strip()
    if not text:
        return ""
    digits = re.sub(r"\D", "", text)
    if not digits:
        return text
    # 서울 지역번호 (02)
    if digits.startswith("02"):
        if len(digits) == 9:
            return f"{digits[:2]}-{digits[2:5]}-{digits[5:]}"
        if len(digits) == 10:
            return f"{digits[:2]}-{digits[2:6]}-{digits[6:]}"
        return text
    # 대표번호 (1588, 1577, 1644 등 8자리)
    if len(digits) == 8 and digits.startswith("1"):
        return f"{digits[:4]}-{digits[4:]}"
    # 휴대폰(010 등) 및 일반 지역번호(031, 032, 070 등)
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    if len(digits) == 11:
        return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
    if len(digits) == 12:
        return f"{digits[:4]}-{digits[4:8]}-{digits[8:]}"
    return text


def format_ltc_org_code(raw):
    """장기요양기관기호 11자리 숫자를 X-XXXXX-XXXXX 표준 형식으로 자동 변환."""
    text = str(raw or "").strip()
    if not text:
        return ""
    digits = re.sub(r"\D", "", text)
    if len(digits) == 11:
        return f"{digits[0]}-{digits[1:6]}-{digits[6:11]}"
    return text


CLIENT_PROFILE_FORM_TYPE = "기관프로필"


def extract_saved_clients_registry(op_db):
    """모든 시트/세션 데이터에서 저장된 거래처(기관명 + 기관유형) 목록과 기관 기본정보를 추출."""
    registry = {}
    for tbl in ("beneficiaries", "staff", "closings", "forms"):
        rows = list(op_db.get(tbl) or [])
        if tbl == "forms":
            rows.sort(key=lambda x: str((x or {}).get("저장일시", "")))
        for r in rows:
            if not isinstance(r, dict):
                continue
            oname = str(r.get("기관명", "")).strip()
            ftype = str(r.get("기관유형", "")).strip()
            if not oname or ftype not in ["노인요양공동생활가정", "요양원", "주간보호", "방문요양"]:
                continue
            key = (oname, ftype)
            if key not in registry:
                registry[key] = {
                    "기관명": oname,
                    "기관유형": ftype,
                    "기관기호": "",
                    "시설장성명": "",
                    "기관전화": "",
                    "기관팩스": "",
                    "기관주소": "",
                    "profile_id": "",
                    "doc_no": "",
                }
            for field in ("기관기호", "시설장성명", "기관전화", "기관팩스", "기관주소"):
                val = str(r.get(field, "")).strip()
                if val:
                    registry[key][field] = val
            if tbl == "forms" and str(r.get("서식종류", "")).strip() == CLIENT_PROFILE_FORM_TYPE:
                raw_json = str(r.get("상세JSON") or r.get("상세JSON데이터") or "").strip()
                try:
                    parsed = json.loads(raw_json) if raw_json else {}
                except Exception:
                    parsed = {}
                prof = parsed.get("profile") if isinstance(parsed, dict) else {}
                if isinstance(prof, dict):
                    for field in ("기관기호", "시설장성명", "기관전화", "기관팩스", "기관주소"):
                        if field in prof:
                            registry[key][field] = str(prof.get(field, "") or "").strip()
                if r.get("ID"):
                    registry[key]["profile_id"] = str(r.get("ID"))
                if r.get("문서번호"):
                    registry[key]["doc_no"] = str(r.get("문서번호"))
    return registry


def save_client_profile_record(
    gsheets_connected, facility_type, org_name, org_code, org_rep, org_tel, org_fax, org_addr,
    existing_profile_id=None, existing_doc_no=None, as_new=False
):
    """거래처(기관) 기본정보를 구글 시트(서식_저장내역) 또는 세션에 영구 저장/수정."""
    clean_name = str(org_name or "").strip() or f"행복 {facility_type}"
    clean_code = format_ltc_org_code(org_code)
    clean_rep = str(org_rep or "").strip()
    clean_tel = format_korean_phone(org_tel)
    clean_fax = format_korean_phone(org_fax)
    clean_addr = str(org_addr or "").strip()

    rec_id = str(uuid.uuid4()) if (as_new or not existing_profile_id) else str(existing_profile_id)
    doc_no = generate_doc_number("ORG") if (as_new or not existing_doc_no) else str(existing_doc_no)
    profile_payload = {
        "profile": {
            "기관명": clean_name,
            "기관유형": facility_type,
            "기관기호": clean_code,
            "시설장성명": clean_rep,
            "기관전화": clean_tel,
            "기관팩스": clean_fax,
            "기관주소": clean_addr,
        }
    }
    record = {
        "ID": rec_id,
        "저장일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "문서번호": doc_no,
        "기관명": clean_name,
        "기관유형": facility_type,
        "서식종류": CLIENT_PROFILE_FORM_TYPE,
        "대상자_제목": f"{clean_name} ({facility_type})",
        "주요금액요약": f"대표 {clean_rep or '-'} · {clean_tel or '-'}",
        "상세JSON": json.dumps(profile_payload, ensure_ascii=False),
        "기관기호": clean_code,
        "시설장성명": clean_rep,
        "기관전화": clean_tel,
        "기관팩스": clean_fax,
        "기관주소": clean_addr,
    }
    try:
        saved_id, saved_to_sheet = save_record_unified(gsheets_connected, "forms", "saveForm", record)
    except Exception:
        saved_id, saved_to_sheet = save_record_unified(False, "forms", "saveForm", record)
    return saved_id, doc_no, saved_to_sheet

def save_record_unified(gsheets_connected, table_key, action_name, item_dict):
    rec = dict(item_dict)
    if not rec.get("ID"):
        rec["ID"] = str(uuid.uuid4())
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rec.setdefault("등록일시", now_str)
    rec.setdefault("저장일시", now_str)

    if gsheets_connected:
        res = post_to_apps_script({"action": action_name, "data": rec})
        if res.get("id"):
            rec["ID"] = str(res["id"])
        st.cache_data.clear()
        return rec["ID"], True

    db = _ensure_temp_db()
    rows = db[table_key]
    replaced = False
    for idx, existing in enumerate(rows):
        if str(existing.get("ID", "")) == str(rec["ID"]):
            rows[idx] = rec
            replaced = True
            break
    if not replaced:
        rows.append(rec)
    return rec["ID"], False

def delete_record_unified(gsheets_connected, table_key, action_name, record_id):
    rid = str(record_id or "").strip()
    if not rid:
        return False
    if gsheets_connected:
        post_to_apps_script({"action": action_name, "id": rid})
        st.cache_data.clear()
        return True
    db = _ensure_temp_db()
    db[table_key] = [r for r in db[table_key] if str(r.get("ID", "")) != rid]
    return False

def beneficiaries_to_clients_df(records, fallback_cols):
    mapped = []
    for r in (records or []):
        mapped.append({
            "client_id": str(r.get("ID", "")),
            "facility_type": str(r.get("기관유형", "")),
            "name": str(r.get("수급자성명", "")),
            "grade": str(r.get("장기요양등급", "3등급")),
            "copay_rate": _safe_float(r.get("본인부담률", 0.20), 0.20),
            "status": str(r.get("이용상태", "이용중")),
            "start_date": str(r.get("입소개시일", "")),
            "end_date": "",
            "monthly_days": _safe_int(r.get("월이용일수", 30), 30),
            "overnight_days": _safe_int(r.get("외박입원일수", 0), 0),
            "service_unit": str(r.get("주이용단위", "1일")),
            "room_extra_fee": _safe_int(r.get("상급침실료", 0), 0),
        })
    if not mapped:
        return pd.DataFrame(columns=fallback_cols)
    return pd.DataFrame(mapped)

def staff_to_staff_df(records, fallback_cols):
    mapped = []
    for r in (records or []):
        emp_type = str(r.get("근무형태", "정규직"))
        wk_hrs = _safe_float(r.get("주근무시간", 40.0), 40.0)
        monthly_hrs = round(wk_hrs * 4.345, 1)
        base_val = _safe_int(r.get("기준급여_시급", 0), 0)
        if emp_type == "시급제" and base_val < 100000:
            monthly_base = int(round(base_val * monthly_hrs))
        else:
            monthly_base = base_val
        mapped.append({
            "staff_id": str(r.get("ID", "")),
            "facility_type": str(r.get("기관유형", "")),
            "name": str(r.get("성명", "")),
            "role": str(r.get("직종", "요양보호사")),
            "emp_type": emp_type,
            "status": str(r.get("재직상태", "재직")),
            "hire_date": str(r.get("입사일", "")),
            "work_hours": monthly_hrs,
            "base_salary": monthly_base,
            "fixed_allowance": 0,
            "night_shifts": 0,
        })
    if not mapped:
        return pd.DataFrame(columns=fallback_cols)
    return pd.DataFrame(mapped)

def load_all_data():
    s_fees, s_rates, s_clients, s_staff, s_costs, s_closing = get_sample_data()
    temp_db = _ensure_temp_db()
    if not is_gsheets_configured():
        return s_fees, s_rates, s_costs, temp_db, False
    try:
        data = fetch_all_sheets(get_apps_script_url())
        op_db = {
            "beneficiaries": data.get("beneficiaries") if isinstance(data.get("beneficiaries"), list) else [],
            "staff": data.get("staff") if isinstance(data.get("staff"), list) else [],
            "closings": data.get("closings") if isinstance(data.get("closings"), list) else [],
            "forms": data.get("forms") if isinstance(data.get("forms"), list) else [],
        }
        return s_fees, s_rates, s_costs, op_db, True
    except Exception as e:
        st.sidebar.warning(f"구글 시트 연결 실패(임시 저장 모드 전환): {e}")
        return s_fees, s_rates, s_costs, temp_db, False

def calc_legal_staff(facility_type, n):
    staff = {}
    if facility_type == "노인요양공동생활가정":
        staff["시설장"] = 1
        staff["간호/물리치료사"] = 1
        staff["요양보호사"] = max(1, int(round_half_up(n / 3))) if n > 0 else 0
        staff["조리원"] = 0
        staff["촉탁의사"] = 0
    elif facility_type == "요양원":
        cap_n = 29 if (10 <= n <= 29) else n
        staff["시설장"] = 1
        staff["사무국장"] = 1 if n >= 50 else 0
        staff["사회복지사"] = 1 + math.floor((max(n, 1) - 1) / 100) if n >= 10 else 0
        staff["간호(조무)사"] = max(1, int(round_half_up(n / 25))) if n >= 10 else 0
        staff["물리치료사"] = (1 + math.floor((n - 30) / 100)) if n >= 30 else 0
        staff["요양보호사"] = math.ceil(cap_n / 2.1) if cap_n > 0 else 0
        staff["영양사"] = 1 if n >= 50 else 0
        staff["조리원"] = max(1, math.ceil(cap_n / 30)) if cap_n > 0 else 0
        staff["촉탁의사"] = 1 if n >= 10 else 0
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

DIRECT_SERVICE_ROLES = {
    "사회복지사", "간호사", "간호조무사", "간호(조무)사",
    "간호/물리치료사", "물리치료사", "요양보호사",
}

FACILITY_DEFAULT_GRADES = {
    "노인요양공동생활가정": {"1등급": 0, "2등급": 2, "3등급": 3, "4등급": 2, "5등급": 1, "인지지원등급": 0},
    "요양원": {"1등급": 2, "2등급": 4, "3등급": 9, "4등급": 9, "5등급": 3, "인지지원등급": 0},
    "주간보호": {"1등급": 1, "2등급": 3, "3등급": 6, "4등급": 8, "5등급": 5, "인지지원등급": 2},
    "방문요양": {"1등급": 1, "2등급": 2, "3등급": 6, "4등급": 8, "5등급": 4, "인지지원등급": 1},
}

FACILITY_FULL_GRADES = {
    "노인요양공동생활가정": {"1등급": 0, "2등급": 2, "3등급": 3, "4등급": 3, "5등급": 1, "인지지원등급": 0},
    "요양원": {"1등급": 2, "2등급": 5, "3등급": 10, "4등급": 9, "5등급": 3, "인지지원등급": 0},
    "주간보호": {"1등급": 1, "2등급": 3, "3등급": 7, "4등급": 9, "5등급": 5, "인지지원등급": 2},
    "방문요양": {"1등급": 1, "2등급": 3, "3등급": 6, "4등급": 8, "5등급": 5, "인지지원등급": 1},
}

FACILITY_DEFAULT_UNIT_FEES = {
    "노인요양공동생활가정": {"1등급": 83460, "2등급": 77420, "3등급": 73120, "4등급": 73120, "5등급": 73120, "인지지원등급": 73120},
    "요양원": {"1등급": 93070, "2등급": 86340, "3등급": 81540, "4등급": 81540, "5등급": 81540, "인지지원등급": 81540},
    "주간보호": {"1등급": 65010, "2등급": 60210, "3등급": 55580, "4등급": 53930, "5등급": 52260, "인지지원등급": 52260},
}

def calc_facility_grade_simulation(facility_type, grade_counts, avg_days, fac_fees):
    fee_map = {}
    if not fac_fees.empty:
        for _, r in fac_fees.iterrows():
            g = str(r.get("grade", "")).strip()
            if g:
                fee_map[g] = float(r.get("unit_fee", 0))
                if g == "인지지원":
                    fee_map["인지지원등급"] = float(r.get("unit_fee", 0))
    fallback = FACILITY_DEFAULT_UNIT_FEES.get(facility_type, {})
    rows = []
    total_n = 0
    total_rev = 0
    for grade, cnt in grade_counts.items():
        cnt = int(cnt)
        if cnt <= 0:
            continue
        unit_fee = int(round(fee_map.get(grade, fallback.get(grade, 70000))))
        per_client_rev = int(round_half_up(unit_fee * avg_days, -1))
        grade_rev = int(round_half_up(unit_fee * avg_days * cnt, -1))
        total_n += cnt
        total_rev += grade_rev
        rows.append({
            "등급": grade,
            "인원": cnt,
            "1일 수가": unit_fee,
            "월 이용일수": avg_days,
            "1인 월 매출": per_client_rev,
            "등급 합계 매출": grade_rev,
        })
    return {
        "facility_type": facility_type,
        "total_n": total_n,
        "avg_days": avg_days,
        "total_care_revenue": total_rev,
        "rows": rows,
    }

ENTITY_TYPE_OPTIONS = ["개인사업자 운영", "영리법인 운영", "사회복지법인·비영리법인 운영"]


DIRECTOR_MODES = [
    "별도 시설장 채용 (가족·전문인력 유급)",
    "대표자 본인 유급 겸직",
    "대표자 본인 무급 겸직 (순수익 전액 귀속)",
]

def _resolve_director_mode(director_mode, owner_concurrent):
    if director_mode in DIRECTOR_MODES:
        return director_mode
    return DIRECTOR_MODES[1] if owner_concurrent else DIRECTOR_MODES[2]

def _build_entity_accounting_guide_html(
    entity_type, net_profit, director_gross_pay, owner_concurrent, direct_ratio, mandatory_ratio_pct,
    sub_bg="#EDF4FA", accent="#1F4E78", director_mode=None
):
    """운영주체(개인사업자 / 영리법인 / 사회복지·비영리법인), 시설장 배치 3단계 및 흑자·적자 상태에 따른 회계처리 가이드 HTML 자동 분기."""
    ent = str(entity_type or "개인사업자 운영").strip()
    d_mode = _resolve_director_mode(director_mode, owner_concurrent)
    is_hired_dir = (d_mode == DIRECTOR_MODES[0])
    is_paid_dir = (d_mode != DIRECTOR_MODES[2])
    hired_caution_html = (
        "<br>• <strong>[특수관계인·가족 시설장 채용 유의]</strong> 주 40시간 상근 근무 입증(출퇴근 기록·업무일지), "
        "보수일람표 등재 및 지자체 예산 보고 필수, 법정 직접인건비 의무비율(64.9%/62.6%) 분자 제외."
        if is_hired_dir else ""
    )
    ratio_ok_txt = (
        f"충족 ({direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}%)"
        if direct_ratio >= mandatory_ratio_pct else
        f"미달 주의 ({direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}%)"
    )

    # 1. 적자 상태: 전출·배당 절차 숨김
    if int(net_profit) < 0:
        return (
            f"<div class='page2-guide-box' style='margin-top:8px; padding:11px 14px; border:1.2px solid #FCA5A5; border-left:4px solid #C0392B; border-radius:6px; background:#FEF2F2; font-size:11.2px; line-height:1.62;'>"
            f"<div style='font-size:12.2px; font-weight:800; color:#991B1B; margin-bottom:4px;'>⚠️ 운영주체({html.escape(ent)}) 회계처리 안내 — 월 순손실 발생</div>"
            f"• <strong>현재 시뮬레이션 조건에서는 월 순손실({int(net_profit):,}원)이 발생하므로 전출·배당 대상 이익이 없습니다.</strong><br>"
            f"• 가동률 제고(손익분기 재원 확보) 및 인력·고정비 구조 조정이 우선이며, 법정 인건비 의무비율({ratio_ok_txt}) 및 퇴직적립금 전용계좌 적립 의무를 우선 점검하십시오."
            f"{hired_caution_html}"
            f"</div>"
        )

    # 2. 개인사업자 + 흑자
    if ent == "개인사업자 운영":
        dir_tax_line = (
            f"• <strong>[별도 시설장 급여 처리]</strong> 별도 채용 시설장(가족·전문인력) 급여(월 {int(director_gross_pay):,}원)는 근로계약서·4대보험·원천징수 이행 및 실제 상근 근무 입증 시 인건비 경비 처리되며, 대표자 몫은 기관 순수익(월 {int(net_profit):,}원) 기준 종합소득세로 신고·납부합니다."
            if is_hired_dir else
            f"• <strong>[세무 원칙] 대표자 본인 시설장 급여</strong>: 소득세법상 개인사업자 대표 본인의 급여({f'월 {int(director_gross_pay):,}원' if is_paid_dir else '무급 겸직 · 별도 미지급'})는 필요경비로 인정되지 않으며, 기관 순수익(월 {int(net_profit):,}원)과 합산하여 대표자 <strong>종합소득세</strong>로 신고·납부합니다."
        )
        return (
            f"<div class='page2-guide-box' style='margin-top:8px; padding:11px 14px; border:1.2px solid #94A3B8; border-left:4px solid {accent}; border-radius:6px; background:{sub_bg}; font-size:11.2px; line-height:1.62;'>"
            f"<div style='font-size:12.2px; font-weight:800; color:{accent}; margin-bottom:5px;'>🏛️ 대표자 수익 회계처리 가이드 (개인사업자 운영 · {html.escape(d_mode)})</div>"
            f"{dir_tax_line}<br>"
            f"• <strong>[자금 관리 원칙]</strong>: 별도 지자체 전출 승인 절차가 아닌 <strong>사업용 계좌 완전 분리 · 가사경비 혼용 금지</strong>를 준수하고, <strong>비급여 식재료비 · 퇴직적립금 · 법정 인건비 의무비율({ratio_ok_txt}) 충족분</strong>은 어떠한 경우에도 인출·유용할 수 없습니다.<br>"
            f"• <strong>[결산·보관]</strong>: 희망이음(W4C) 현금출납부와 실제 운영통장 잔액을 매월 1원 단위까지 일치시키고, 세출예산 잉여 범위 내에서만 적법하게 정산하십시오."
            f"{hired_caution_html}"
            f"</div>"
        )

    # 3. 사회복지법인·비영리법인 + 흑자
    if ent == "사회복지법인·비영리법인 운영":
        return (
            f"<div class='page2-guide-box' style='margin-top:8px; padding:11px 14px; border:1.2px solid #94A3B8; border-left:4px solid {accent}; border-radius:6px; background:{sub_bg}; font-size:11.2px; line-height:1.62;'>"
            f"<div style='font-size:12.2px; font-weight:800; color:{accent}; margin-bottom:5px;'>🏛️ 기관 잉여금 회계처리 가이드 (사회복지법인·비영리법인 운영 · {html.escape(d_mode)})</div>"
            f"• <strong>[개인 귀속 절대 불가]</strong>: 사회복지법인·비영리법인은 기관 순수익(월 {int(net_profit):,}원)을 대표자 개인에게 귀속·배당할 수 없으며, 시설장 보수({f'월 {int(director_gross_pay):,}원' if is_paid_dir else '무보수'})만 임직원 보수일람표에 따라 정규 지급합니다.<br>"
            f"• <strong>[법인회계 전출 4단계 절차]</strong>: 법인 고유목적사업을 위한 법인전출금은 반드시 <strong>① 세출예산(또는 추경) 편성 → ② 운영위원회 보고 및 회의록 비치 → ③ 관할 지자체 승인 → ④ 지출결의서 작성</strong> 절차를 거쳐야 합니다.<br>"
            f"• <strong>[필수 점검]</strong>: 법정 인건비 의무비율 {ratio_ok_txt} 선(先)충족 및 후원금·보조금·비급여 식재료비·퇴직적립금 전출 절대 금지."
            f"{hired_caution_html}"
            f"</div>"
        )

    # 4. 영리법인 + 흑자
    return (
        f"<div class='page2-guide-box' style='margin-top:8px; padding:11px 14px; border:1.2px solid #94A3B8; border-left:4px solid {accent}; border-radius:6px; background:{sub_bg}; font-size:11.2px; line-height:1.62;'>"
        f"<div style='font-size:12.2px; font-weight:800; color:{accent}; margin-bottom:5px;'>🏛️ 대표자 수익 회계처리 가이드 (영리법인 운영 · {html.escape(d_mode)})</div>"
        f"• <strong>[임원·시설장 보수]</strong>: {'별도 채용 시설장' if is_hired_dir else '대표이사(시설장 겸직)'} 보수({f'월 {int(director_gross_pay):,}원' if is_paid_dir else '무급 겸직 · 별도 미지급'})는 정관·주주총회 결의 또는 임직원 보수일람표 범위 내에서 매월 정규 급여(원천징수)로 지급합니다.<br>"
        f"• <strong>[이익배당 절차]</strong>: 기관 순수익(월 {int(net_profit):,}원)은 법인 회계 결산 및 <strong>법인세 납부 후 상법상 주주총회 결의를 통한 이익배당</strong> 절차로만 배분하며, 가지급금·임의 인출을 금지합니다.<br>"
        f"• <strong>[필수 점검]</strong>: 법정 인건비 의무비율 {ratio_ok_txt} 충족 및 비급여 식재료비·퇴직적립금·후원금의 타 용도 전용 금지."
        f"{hired_caution_html}"
        f"</div>"
    )


def render_legal_accounting_guide(net_profit, director_gross_pay, owner_concurrent, direct_ratio, mandatory_ratio_pct, entity_type="개인사업자 운영", director_mode=None):
    with st.expander(f"🏛️ 대표자 수익 회계처리 가이드 ({entity_type})", expanded=False):
        st.markdown(
            _build_entity_accounting_guide_html(
                entity_type, net_profit, director_gross_pay, owner_concurrent, direct_ratio, mandatory_ratio_pct,
                sub_bg="rgba(15,23,42,0.72)", accent="#10B981", director_mode=director_mode
            ).replace("color:#0F172A;", "color:#E2E8F0;").replace("background:#FEF2F2;", "background:rgba(127,29,29,0.28);").replace("color:#991B1B;", "color:#FCA5A5;"),
            unsafe_allow_html=True,
        )

MANDATORY_LABOR_RATIOS = {
    "방문요양": 86.6,
    "노인요양공동생활가정": 64.9,
    "요양원": 62.6,
    "주간보호": 49.4,
}

AUDIT_COMMON_ITEMS = [
    "기관 운영계좌·퇴직적립금 전용계좌·후원금 계좌 분리 관리",
    "희망이음(W4C) 현금출납부 잔액과 실제 통장 잔액 1원 단위 일치 확인",
    "수입·지출결의서 날짜별·계정 목별 분리 작성 및 영수증 5년 보관",
    "본인부담금 현금 수납 시 익일 통장 입금 및 영수증 발행·미수금 관리",
    "전문인 배상책임보험 유효기간 및 종사자 가입 여부 확인",
]

AUDIT_FACILITY_ITEMS = {
    "요양원": [
        "식재료비(비급여) 급식 목적 외 사용 금지 확인",
        "잉여금(전출금) 임의 인출 여부 점검",
        "매월 퇴직적립금(1/12) 별도 계좌 이체 완료",
        "촉탁의사 진료기록 및 보수 지급 증빙 확인",
    ],
    "노인요양공동생활가정": [
        "대표자 개인 자금·개인 카드 혼용 금지 확인",
        "본인 소유 건물 임차료 부당 계상 여부 점검",
        "소액 소모품 건별 영수증·결의서 구비",
        "정원(9인 이하) 초과 여부 확인",
    ],
    "주간보호": [
        "송영 차량 유류비·수리비 지출 시 차량운행일지 비치 확인",
        "프로그램 재료비 영수증과 운영일지·사진 날짜 일치 확인",
        "실제 이용일수 기준 비급여 식대 정산 확인",
    ],
    "방문요양": [
        "급여비용 대비 직접인건비 의무 지출 비율(86.6%) 달성 확인",
        "월 60시간 이상 근무 요양보호사 4대보험 가입 및 퇴직금 적립 확인",
        "가산 적용 사회복지사 상근 출퇴근 기록 및 수급자 가정방문 업무수행일지 구비",
    ],
}

def render_mandatory_labor_alert(
    direct_labor_cost,
    total_care_revenue,
    mandatory_ratio_pct,
    total_labor_ratio=0.0,
    owner_concurrent=False,
    total_revenue=None,
    non_covered_revenue=0,
    total_labor_cost=None,
    director_gross_pay=0,
    facility_type="노인요양공동생활가정",
    actual_staff=None,
    burden_mult=1.1883,
):
    if total_care_revenue <= 0:
        st.markdown(
            f'<div class="bonus-bar bonus-none">⚖️ 법정 인건비 의무비율 점검: 장기요양급여매출이 없어 산정 불가 (기준 {mandatory_ratio_pct:.1f}%)</div>',
            unsafe_allow_html=True,
        )
        return 0.0

    direct_ratio = (direct_labor_cost / total_care_revenue) * 100.0
    required_amt = int(round_half_up(total_care_revenue * (mandatory_ratio_pct / 100.0)))
    shortfall = max(0, required_amt - direct_labor_cost)
    surplus = max(0, direct_labor_cost - required_amt)
    diff_pp = direct_ratio - mandatory_ratio_pct
    tot_rev = int(total_revenue) if total_revenue is not None else int(total_care_revenue + non_covered_revenue)
    non_cov = int(non_covered_revenue or 0)
    tot_lab = int(total_labor_cost) if total_labor_cost is not None else int(direct_labor_cost)
    excluded_lab = max(0, tot_lab - int(direct_labor_cost))
    dir_pay = int(director_gross_pay or 0)
    b_mult = float(burden_mult or 1.1883)
    staff_map = actual_staff or {}
    direct_staff_cnt = sum(float(staff_map.get(r, 0) or 0) for r in DIRECT_SERVICE_ROLES)

    if direct_ratio >= mandatory_ratio_pct:
        st.markdown(
            f'<div class="bonus-bar bonus-ok">✅ 법정 인건비 의무비율 충족: 현재 <b>{direct_ratio:.1f}%</b> (법정 기준 <b>{mandatory_ratio_pct:.1f}%</b> 이상 달성)</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="bonus-bar bonus-blocked">🚨 법정 인건비 의무비율 미달: 현재 <b>{direct_ratio:.1f}%</b> (법정 기준 <b>{mandatory_ratio_pct:.1f}%</b> 대비 <b>{diff_pp:.1f}%p</b>) | 부족액: <b>{shortfall:,}원</b></div>',
            unsafe_allow_html=True,
        )

    with st.expander("📘 법정 인건비 의무비율 산출 근거 및 미달 해결 방법", expanded=False):
        # [0] 최상단: 산출 근거 명세 + 실시간 처방/충족 배너
        if shortfall > 0:
            base_pay_needed = int(round_half_up(shortfall / b_mult))
            per_person_needed = int(round_half_up(base_pay_needed / direct_staff_cnt)) if direct_staff_cnt > 0 else base_pay_needed
            rx_banner_html = (
                f"<div style='background:rgba(245,158,11,0.14); border:1.5px solid rgba(245,158,11,0.55); border-radius:10px; padding:12px 15px; margin-bottom:12px; color:#FEF3C7; font-size:13px; line-height:1.65;'>"
                f"<b>💡 해결 처방:</b> 직접인건비 인정 직종(요양보호사·간호조무사·사회복지사)의 월 기본급 합계를 "
                f"총 <b style='color:#FDE047;'>{base_pay_needed:,}원</b>"
                f"(인당 월 평균 <b style='color:#FDE047;'>{per_person_needed:,}원</b>"
                f"{f' · 인정 {direct_staff_cnt:g}명 기준' if direct_staff_cnt > 0 else ''}) 상향하거나, "
                f"조리원 단시간(0.5명) 전환 후 절감액을 요양보호사 수당·추가배치로 전환하면 환수 기준(64.9%/62.6%)을 충족합니다."
                f"<div style='font-size:11.8px; color:#FCD34D; margin-top:4px;'>※ 산식: 부족액 {shortfall:,}원 ÷ {b_mult:.4f}(4대보험·퇴직적립금 포함) = 기본급 증액 필요분 {base_pay_needed:,}원</div>"
                f"</div>"
            )
        else:
            rx_banner_html = (
                f"<div style='background:rgba(16,185,129,0.14); border:1.5px solid rgba(52,211,153,0.55); border-radius:10px; padding:12px 15px; margin-bottom:12px; color:#D1FAE5; font-size:13px; line-height:1.6;'>"
                f"<b>✅ 현재 법정 직접인건비 의무비율을 안정적으로 충족하고 있습니다. (여유액: 월 {surplus:,}원)</b>"
                f"</div>"
            )

        st.markdown(
            f"""
            <div style="background:linear-gradient(145deg,#0f172a,#162033); border:1px solid rgba(148,163,184,0.35); border-radius:10px; padding:11px 15px; margin-bottom:10px; font-size:12.6px; color:#E2E8F0; line-height:1.68;">
                <div style="font-size:13px; font-weight:800; color:#93C5FD; margin-bottom:4px;">📌 산출 근거 명세 (고시 제11조의2 실시간 반영)</div>
                • <b>분모(장기요양 급여매출):</b> <span style="color:#F8FAFC; font-weight:700;">{int(total_care_revenue):,}원</span> &nbsp;|&nbsp;
                <b>분자(직접인건비 인정 4직종 합계 · {b_mult:.4f} 포함):</b> <span style="color:#6EE7B7; font-weight:700;">{int(direct_labor_cost):,}원</span><br>
                • <b>제외 직종:</b> <span style="color:#FCA5A5; font-weight:700;">시설장·조리원·촉탁의사</span> <span style="color:#94A3B8;">(총지출에는 포함되나 법정 의무비율 분자에서는 제외)</span>
            </div>
            {rx_banner_html}
            """,
            unsafe_allow_html=True,
        )

        # [1] 상단: 좌우 2단 비교 브리핑 카드
        status_color = "#34D399" if direct_ratio >= mandatory_ratio_pct else "#F87171"
        judge_html = (
            f"<span style='color:#34D399; font-weight:800;'>✅ 충족 (여유액 +{surplus:,}원)</span> <span style='color:#94A3B8; font-size:12px;'>(의무 기준액 {required_amt:,}원)</span>"
            if direct_ratio >= mandatory_ratio_pct
            else f"<span style='color:#F87171; font-weight:800;'>🚨 미달 (부족액 -{shortfall:,}원)</span> <span style='color:#94A3B8; font-size:12px;'>(의무 기준액 {required_amt:,}원)</span>"
        )
        st.markdown(
            f"""
            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(290px, 1fr)); gap:12px; margin-bottom:14px;">
                <div style="background:linear-gradient(145deg,#0f172a,#172033); border:1px solid rgba(96,165,250,0.35); border-radius:12px; padding:14px 16px;">
                    <div style="font-size:13.5px; font-weight:800; color:#93C5FD; margin-bottom:6px;">📊 원장님 장부 기준 <span style="float:right; color:#F8FAFC; font-size:15px;">{total_labor_ratio:.1f}%</span></div>
                    <div style="font-size:12px; color:#CBD5E1; background:rgba(30,41,59,0.75); border-radius:7px; padding:7px 10px; margin-bottom:8px;">
                        <b>계산식:</b> 기관 전체 총인건비 ÷ 월 총매출(급여 + 비급여 + 가산)
                    </div>
                    <div style="font-size:12.3px; color:#CBD5E1; line-height:1.6;">
                        • 식대·간식비 등 <b>비급여 수입 포함</b><br>
                        • <b>대표자(또는 자녀) 시설장 급여까지 모두 포함</b>하여 실제 통장에서 나가는 전체 인건비 부담률을 보여줍니다.
                    </div>
                </div>
                <div style="background:linear-gradient(145deg,#0f172a,#14262b); border:1px solid rgba(52,211,153,0.42); border-radius:12px; padding:14px 16px;">
                    <div style="font-size:13.5px; font-weight:800; color:#6EE7B7; margin-bottom:6px;">⚖️ 건강보험공단 감사 기준 <span style="float:right; color:{status_color}; font-size:15px;">{direct_ratio:.1f}%</span></div>
                    <div style="font-size:12px; color:#CBD5E1; background:rgba(15,61,62,0.55); border-radius:7px; padding:7px 10px; margin-bottom:8px;">
                        <b>계산식:</b> 고시 인정 장기요양요원 인건비 ÷ 순수 장기요양급여매출(비급여 제외)
                    </div>
                    <div style="display:flex; flex-direction:column; gap:6px; font-size:12px; line-height:1.55;">
                        <div style="background:rgba(245,158,11,0.12); border:1px solid rgba(245,158,11,0.35); border-radius:7px; padding:6px 9px; color:#FDE68A;">
                            <b>① 비급여(식대·간식비) 제외:</b> 보호자 실비 성격인 비급여 수입(<b>{non_cov:,}원</b>)은 분모에서 제외.
                        </div>
                        <div style="background:rgba(248,113,113,0.12); border:1px solid rgba(248,113,113,0.35); border-radius:7px; padding:6px 9px; color:#FECACA;">
                            <b>② 시설장·조리원·촉탁의사 급여 제외:</b> 「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제11조의2에 따라 <b>기관장(시설장) 급여({dir_pay:,}원)</b> 및 조리원·촉탁의사는 법정 인건비 실적에서 제외되며, 직접인건비 인정 4개 직종(요양보호사·간호(조무)사·사회복지사·물리치료사) 인건비만 인정.
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # [2] 중단: 현재 기관의 실시간 산출 내역 4행 비교 대입표
        st.markdown(
            f"""
            <div style="font-size:13.5px; font-weight:800; color:#F5D08A; margin:6px 0 8px 0;">📑 현재 기관 실시간 산출 근거 비교표 (원장님 브리핑용)</div>
            <table style="width:100%; border-collapse:collapse; font-size:12.5px; background:#0f172a; border:1px solid #334155; border-radius:8px; overflow:hidden; margin-bottom:14px;">
                <thead>
                    <tr style="background:#1e293b; color:#93C5FD;">
                        <th style="padding:8px 10px; border:1px solid #334155; text-align:center; width:19%;">구분</th>
                        <th style="padding:8px 10px; border:1px solid #334155; text-align:center; width:27%;">📊 원장님 장부 기준</th>
                        <th style="padding:8px 10px; border:1px solid #334155; text-align:center; width:27%;">⚖️ 공단 감사 기준</th>
                        <th style="padding:8px 10px; border:1px solid #334155; text-align:center; width:27%;">차이 및 산출 근거</th>
                    </tr>
                </thead>
                <tbody style="color:#E2E8F0;">
                    <tr>
                        <td style="padding:8px 10px; border:1px solid #334155; font-weight:700; text-align:center;">기준 매출 (분모)</td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">총매출 <b>{tot_rev:,}원</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">급여매출 <b>{int(total_care_revenue):,}원</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; color:#94A3B8;">차액: 비급여 <b>{non_cov:,}원</b> 등 제외</td>
                    </tr>
                    <tr>
                        <td style="padding:8px 10px; border:1px solid #334155; font-weight:700; text-align:center;">인정 인건비 (분자)</td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">전체 인건비 <b>{tot_lab:,}원</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">인정 종사자 <b>{int(direct_labor_cost):,}원</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; color:#94A3B8;">차액: 시설장 급여 등 <b>{excluded_lab:,}원</b> 제외</td>
                    </tr>
                    <tr>
                        <td style="padding:8px 10px; border:1px solid #334155; font-weight:700; text-align:center;">산출 비율 비교</td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">장부상 비중 <b>{total_labor_ratio:.1f}%</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; text-align:right;">공단 판정 <b style="color:{status_color};">{direct_ratio:.1f}%</b></td>
                        <td style="padding:8px 10px; border:1px solid #334155; color:#CBD5E1;">법정 의무기준 <b>{mandatory_ratio_pct:.1f}%</b> 대비 <b>{diff_pp:+.1f}%p</b></td>
                    </tr>
                    <tr style="background:rgba(30,41,59,0.55);">
                        <td style="padding:8px 10px; border:1px solid #334155; font-weight:700; text-align:center;">과부족 판정 금액</td>
                        <td colspan="3" style="padding:8px 10px; border:1px solid #334155;">{judge_html}</td>
                    </tr>
                </tbody>
            </table>
            """,
            unsafe_allow_html=True,
        )

        # [3] 하단: 4대 기관유형별 맞춤 미달 해결 방법 (현재 선택 기관 최상단 강조)
        TYPE_GUIDES = [
            (
                "노인요양공동생활가정",
                "노인요양공동생활가정 (의무비율 64.9%)",
                "• 요양보호사·간호(조무)사 처우개선 수당(명절상여금·장기근속장려금 외 기관 자체 수당·직무수당) 편성 및 퇴직적립금·4대보험 기관부담금 누락분 반영.<br>"
                "• 시설장이 요양보호사·간호조무사를 적법하게 겸직하는 경우 겸직 인정 요건 및 출퇴근·업무일지 증빙 필수.",
            ),
            (
                "요양원",
                "요양원 · 노인요양시설 (의무비율 62.6%)",
                "• 야간·휴일 초과근로수당, 연차미사용수당, 종사자 복리후생성 수당(급식비·교통비 등 과세 급여성 수당) 적법 지급 및 추가인력 가산 직종(요양보호사·사회복지사·간호사 등) 배치 검토.",
            ),
            (
                "주간보호",
                "주·야간보호센터 (의무비율 49.4%)",
                "• 사회복지사·요양보호사·간호(조무)사·물리치료사 및 조리원·운전원(송영 인력) 등 고시 인정 직종 인건비 합산 점검 및 시간외·처우개선 수당 보완.",
            ),
            (
                "방문요양",
                "방문요양 · 재가복지센터 (의무비율 86.6%)",
                "• 방문요양보호사 시급 인상, 주휴수당·연차수당·퇴직적립금·4대보험료 정산 반영 및 사회복지사(관리책임자) 인건비 포함 여부 확인.",
            ),
        ]
        ordered_guides = sorted(TYPE_GUIDES, key=lambda x: 0 if x[0] == facility_type else 1)
        guide_cards_html = ""
        for g_key, g_title, g_body in ordered_guides:
            is_cur = (g_key == facility_type)
            border_css = "1.5px solid #10B981" if is_cur else "1px solid #334155"
            bg_css = "linear-gradient(145deg,#0f292a,#132b34)" if is_cur else "#0f172a"
            badge_html = " <span style='background:#059669; color:#ECFDF5; font-size:11px; padding:2px 8px; border-radius:999px; margin-left:6px; font-weight:700;'>⭐ 현재 선택 기관</span>" if is_cur else ""
            title_col = "#6EE7B7" if is_cur else "#93C5FD"
            guide_cards_html += (
                f"<div style='background:{bg_css}; border:{border_css}; border-radius:10px; padding:11px 14px; margin-bottom:8px;'>"
                f"<div style='font-size:13px; font-weight:800; color:{title_col}; margin-bottom:4px;'>{g_title}{badge_html}</div>"
                f"<div style='font-size:12.2px; color:#CBD5E1; line-height:1.6;'>{g_body}</div>"
                f"</div>"
            )

        st.markdown(
            f"""
            <div style="font-size:13.5px; font-weight:800; color:#F5D08A; margin:6px 0 8px 0;">🧭 4대 기관유형별 맞춤 미달 해결 방법 (2026년 고시 기준)</div>
            {guide_cards_html}
            <div style="background:linear-gradient(145deg,#1e1b2e,#172033); border:1.5px solid rgba(245,158,11,0.5); border-radius:11px; padding:12px 15px; margin-top:10px;">
                <div style="font-size:13.2px; font-weight:800; color:#FDE68A; margin-bottom:6px;">📌 공통 핵심 브리핑 — [자녀·가족을 시설장 또는 직원으로 채용할 경우 실무 기준]</div>
                <div style="font-size:12.3px; color:#E2E8F0; line-height:1.68;">
                    <b>① 자녀가 '시설장'만 맡는 경우:</b> 대표자 본인과 마찬가지로 시설장 직책 급여는 법정 인건비 의무비율 실적에 <span style="color:#FCA5A5; font-weight:700;">불인정</span>됩니다. (단, 4대보험 가입 및 기관 비용 처리는 가능)<br>
                    <b>② 자녀가 '요양보호사·사회복지사·간호조무사'로 근무하는 경우:</b> 일반 종사자와 동일하게 <span style="color:#6EE7B7; font-weight:700;">100% 법정 인건비로 인정</span>되나, 특수관계인(자녀·배우자)은 공단 현지조사 1순위 점검 대상이므로 <b>지문·비콘 출퇴근 기록, 일일 업무수행일지, 급여 계좌이체 증빙</b>을 철저히 구비해야 환수를 예방할 수 있습니다.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    return direct_ratio

def build_audit_a4_html(facility_type, check_ym, common_records, facility_records, direct_ratio, mandatory_ratio_pct, agency_info=None):
    today_str = date.today().strftime("%Y년 %m월 %d일")
    all_recs = common_records + facility_records
    done_cnt = sum(1 for r in all_recs if r["checked"])
    total_cnt = len(all_recs)
    pct = (done_cnt / total_cnt * 100.0) if total_cnt else 0.0

    def rows_html(recs):
        out = ""
        for idx, r in enumerate(recs, 1):
            mark = "✅ 완료" if r["checked"] else "⬜ 미완료"
            cls = "ok" if r["checked"] else "pending"
            memo = html.escape(r["memo"]) if r["memo"] else "-"
            out += f"<tr><td class='center'>{idx}</td><td>{html.escape(r['item'])}</td><td class='center {cls}'>{mark}</td><td>{memo}</td></tr>"
        return out

    ratio_txt = f"{direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}% ({'충족' if direct_ratio >= mandatory_ratio_pct else '미달 주의'})"
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes"><style>
        @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap');
        @page {{ size: A4 portrait; margin: 14mm 14mm 15mm 14mm; }}
        * {{ box-sizing: border-box; }}
        body {{ font-family: 'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif; margin: 0; padding: 12px 14px; background: #E2E8F0; color: #0F172A; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
        .no-print {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; max-width: 210mm; margin: 0 auto 12px auto; padding: 10px 14px; background: linear-gradient(135deg, #0F172A 0%, #162033 100%); border: 1px solid #2A3A54; border-radius: 10px; }}
        .print-meta-chip {{ color: #CBD5E1; font-size: 12px; font-weight: 600; }}
        .print-meta-chip b {{ color: #6EE7B7; }}
        .print-btn {{ background: linear-gradient(135deg, #0f3d3e 0%, #134e4a 100%); color: #fff; border: 1px solid #10b981; height: 38px; padding: 0 18px; font-size: 13.5px; font-weight: 700; border-radius: 8px; cursor: pointer; }}
        .a4-sheet {{ width: 100%; max-width: 210mm; min-height: 277mm; margin: 0 auto; background: #fff; padding: 13mm 13mm; border: 1.5px solid #CBD5E1; border-top: 6px solid #1F4E78; box-shadow: 0 6px 22px rgba(15,23,42,0.16); border-radius: 4px; display: flex; flex-direction: column; }}
        .doc-header {{ text-align: center; padding: 8px 12px 14px 12px; margin-bottom: 14px; border-bottom: 2.5px solid #1F4E78; background: linear-gradient(180deg, #F8FBFF 0%, #FFFFFF 100%); break-after: avoid; page-break-after: avoid; }}
        .doc-title {{ font-size: clamp(17px, 1.8vw, 21px); font-weight: 800; color: #0F2942; margin: 0; letter-spacing: -0.6px; line-height: 1.3; white-space: nowrap; text-align: center; }}
        .doc-sub {{ display: inline-block; font-size: 12px; font-weight: 600; color: #1F4E78; background: #E8F1FA; border: 1px solid #BFDBFE; border-radius: 999px; padding: 3px 14px; margin-top: 8px; }}
        .doc-meta {{ display: flex; justify-content: space-between; align-items: center; margin-top: 10px; padding-top: 8px; border-top: 1px solid #CBD5E1; font-size: 12px; color: #334155; font-weight: 600; }}
        h1, h2, h3, .section-header {{ break-after: avoid; page-break-after: avoid; }}
        h3 {{ font-size: 14.5px; color: #0F2942; margin: 14px 0 6px 0; border-left: 5px solid #1F4E78; padding: 3px 0 3px 10px; background: #F1F6FB; }}
        table {{ width: 100%; border-collapse: collapse; border: 1.5px solid #334155 !important; font-size: 12.5px; margin-bottom: 10px; }}
        thead {{ display: table-header-group; }}
        tr, .print-box, .opinion-box, .sign-box, .official-footer {{ break-inside: avoid; page-break-inside: avoid; }}
        th, td {{ border: 1px solid #475569 !important; padding: 7px 9px; line-height: 1.45; vertical-align: middle; }}
        th {{ background: #EDF4FA; font-weight: 700; text-align: center; color: #0F172A; white-space: nowrap; }}
        .center {{ text-align: center; white-space: nowrap; }}
        .ok {{ color: #0B6E4F; font-weight: 700; }}
        .pending {{ color: #C0392B; font-weight: 700; }}
        .opinion-box {{ border: 1.5px solid #475569; border-radius: 6px; padding: 10px 12px; min-height: 60px; background: #F8FAFC; font-size: 12px; color: #334155; line-height: 1.6; margin-bottom: 10px; }}
        .sign-box {{ margin-top: 8px; display: flex; justify-content: flex-end; }}
        .sign-table {{ width: 58%; }}
        .sign-table td {{ height: 42px; text-align: center; }}
        .official-footer {{ margin-top: 18px !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
        .mobile-zoom-hint, .mobile-zoom-bar {{ display: none; }}
        html, body, .a4-preview-wrapper, .a4-sheet, .print-container {{ touch-action: pan-x pan-y pinch-zoom !important; }}
        @media screen and (max-width: 768px) {{
            body {{ padding: 6px !important; }}
            .mobile-zoom-bar {{ display: flex !important; justify-content: center; align-items: center; gap: 6px; position: sticky; top: 0; z-index: 999; background: linear-gradient(135deg, #0F172A 0%, #172033 100%); border: 1px solid rgba(52, 211, 153, 0.4); border-radius: 10px; padding: 6px 8px; margin: 0 auto 6px auto; box-shadow: 0 4px 12px rgba(2,6,23,0.35); }}
            .mobile-zoom-bar .mz-btn {{ flex: 1; background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 7px; padding: 7px 6px; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap; }}
            .mobile-zoom-bar .mz-reset {{ background: #0F3D3E; border-color: #10B981; color: #A7F3D0; }}
            .mobile-zoom-hint {{ display: block !important; background: #0F172A; color: #CBD5E1; border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 11px; font-weight: 600; text-align: center; margin: 0 auto 8px auto; line-height: 1.45; }}
            .a4-preview-wrapper, .a4-sheet, .print-container {{ width: 100% !important; max-width: 100% !important; min-height: auto !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; padding: 14px 12px !important; box-sizing: border-box !important; }}
            .doc-title, h1, h2, h3, th {{ white-space: normal !important; word-break: keep-all !important; overflow-wrap: break-word !important; }}
            .doc-title {{ font-size: 16px !important; line-height: 1.35 !important; letter-spacing: -0.3px !important; }}
            .doc-meta {{ flex-direction: column !important; align-items: flex-start !important; gap: 3px !important; font-size: 11px !important; }}
            table {{ display: block !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; width: 100% !important; font-size: 12px !important; }}
            th, td {{ min-width: 68px; }}
            .sign-table {{ width: 100% !important; }}
        }}
        @media print {{
            html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main, .block-container {{ overflow: visible !important; height: auto !important; max-height: none !important; padding-top: 0 !important; margin-top: 0 !important; }}
            html, body {{ width: 100% !important; background: #fff !important; margin: 0 !important; padding: 0 !important; font-size: 10pt !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
            .no-print, .mobile-zoom-hint, .mobile-zoom-bar {{ display: none !important; }}
            .a4-sheet {{ display: block !important; width: 100% !important; max-width: none !important; min-height: auto !important; height: auto !important; padding: 0 !important; margin: 0 !important; border: none !important; border-top: 4px solid #1F4E78 !important; box-shadow: none !important; border-radius: 0 !important; overflow: visible !important; }}
            table {{ font-size: 9.5pt !important; margin-bottom: 10px !important; }}
            th, td {{ padding: 5px 8px !important; line-height: 1.38 !important; }}
            .opinion-box {{ padding: 8px 12px !important; margin-bottom: 10px !important; font-size: 9.5pt !important; }}
            h3 {{ font-size: 11pt !important; margin: 10px 0 6px 0 !important; }}
        }}
    </style></head><body>
        {A4_MOBILE_ZOOM_BAR_HTML}
        <div class="no-print"><span class="print-meta-chip"><span style="color:#F5D08A;">✦</span> <b>문서번호·기관정보·공식 푸터</b> 자동 반영 (A4 관공서 제출 규격)</span><button class="print-btn" onclick="window.print()">A4 공식 문서 즉시 인쇄 (관공서·보관용)</button></div>
        <div class="a4-preview-wrapper"><div class="a4-zoom-stage"><div class="a4-sheet">
            <div class="doc-header">
                <h1 class="doc-title">{facility_type} 월간 감사 대비 자체점검표</h1>
                <div class="doc-sub">지자체 지도점검 · 재무회계규칙 자체 진단 서식</div>
                <div class="doc-meta"><span>점검 기준월: {html.escape(check_ym)}</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>작성일: {today_str}</span></div>
            </div>
            <table>
                <tr><th style="width:18%;">기관 유형</th><td class="center" style="width:32%;"><strong>{facility_type}</strong></td><th style="width:18%;">전체 점검 달성률</th><td class="center" style="width:32%;"><strong>{pct:.0f}%</strong> ({done_cnt}/{total_cnt}건 완료)</td></tr>
                <tr><th>직접인건비 비율</th><td class="center" colspan="3"><strong>{ratio_txt}</strong></td></tr>
            </table>
            <h3>1. 공통 회계·감사 필수 점검 항목</h3>
            <table><thead><tr><th style="width:7%;">No</th><th style="width:57%;">점검 항목</th><th style="width:13%;">점검 결과</th><th style="width:23%;">비고 / 메모</th></tr></thead>
            <tbody>{rows_html(common_records)}</tbody></table>
            <h3>2. {facility_type} 중점 점검 항목</h3>
            <table><thead><tr><th style="width:7%;">No</th><th style="width:57%;">점검 항목</th><th style="width:13%;">점검 결과</th><th style="width:23%;">비고 / 메모</th></tr></thead>
            <tbody>{rows_html(facility_records)}</tbody></table>
            <h3>3. 종합 점검 소견 및 보완 조치 계획</h3>
            <div class="opinion-box">• 미완료 항목 및 인건비 의무비율 점검 결과에 따른 월말 보완 조치 사항을 기재하십시오.</div>
            <div class="sign-box">
                <table class="sign-table">
                    <tr><th style="width:34%;">점검자</th><th style="width:33%;">사무국장</th><th style="width:33%;">시설장 (대표)</th></tr>
                    <tr><td></td><td></td><td></td></tr>
                </table>
            </div>
            {build_official_footer_html(agency_info)}
        </div></div></div>
        {A4_MOBILE_ZOOM_SCRIPT}
    </body></html>"""

@st.dialog("🖨️ 감사 점검표 A4 인쇄용 요약", width="large")
def show_audit_a4_dialog(facility_type, check_ym, common_records, facility_records, direct_ratio, mandatory_ratio_pct, agency_info=None):
    components.html(
        build_audit_a4_html(facility_type, check_ym, common_records, facility_records, direct_ratio, mandatory_ratio_pct, agency_info=agency_info),
        height=780,
        scrolling=True,
    )

def render_audit_checklist_tab(facility_type, total_labor_cost, total_care_revenue, mandatory_ratio_pct, agency_info=None):
    check_ym = date.today().strftime("%Y-%m")
    fac_items = AUDIT_FACILITY_ITEMS.get(facility_type, [])
    total_cnt = len(AUDIT_COMMON_ITEMS) + len(fac_items)
    done_cnt = sum(1 for i in range(len(AUDIT_COMMON_ITEMS)) if st.session_state.get(f"audit_common_{facility_type}_{i}", False))
    done_cnt += sum(1 for i in range(len(fac_items)) if st.session_state.get(f"audit_fac_{facility_type}_{i}", False))
    pending_cnt = total_cnt - done_cnt
    pct = (done_cnt / total_cnt * 100.0) if total_cnt else 0.0
    direct_ratio = (total_labor_cost / total_care_revenue * 100.0) if total_care_revenue > 0 else 0.0

    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">🛡️</span> 월간 감사 대비 점검 현황</div>', unsafe_allow_html=True)
        st.progress(pct / 100.0, text=f"전체 점검 달성률: {pct:.0f}% ({done_cnt} / {total_cnt}건 완료)")
        prog_cls = "kpi-profit-pos" if pending_cnt == 0 else "kpi-ratio"
        pend_cls = "kpi-profit-pos" if pending_cnt == 0 else "kpi-profit-neg"
        st.markdown(
            f"""
            <div class="kpi-grid" style="margin-top: 8px;">
                <div class="kpi-card {prog_cls}">
                    <div class="kpi-label">전체 점검 달성률</div>
                    <div class="kpi-value">{pct:.0f} %</div>
                    <div class="kpi-sub">{check_ym} 월간 자체점검</div>
                </div>
                <div class="kpi-card kpi-profit-pos">
                    <div class="kpi-label">점검 완료</div>
                    <div class="kpi-value">{done_cnt} 건</div>
                    <div class="kpi-sub">전체 {total_cnt}건 중</div>
                </div>
                <div class="kpi-card {pend_cls}">
                    <div class="kpi-label">미완료 항목</div>
                    <div class="kpi-value">{pending_cnt} 건</div>
                    <div class="kpi-sub">{'모든 항목 점검 완료' if pending_cnt == 0 else '월말 전 확인 필요'}</div>
                </div>
                <div class="kpi-card kpi-revenue">
                    <div class="kpi-label">점검 대상 기관</div>
                    <div class="kpi-value" style="font-size: 18px;">{facility_type}</div>
                    <div class="kpi-sub">인건비 비율 {direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}%</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    common_records = []
    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">1</span> 공통 회계·감사 필수 항목</div>', unsafe_allow_html=True)
        for idx, item in enumerate(AUDIT_COMMON_ITEMS):
            c1, c2 = st.columns([0.66, 0.34], vertical_alignment="center")
            with c1:
                checked = st.checkbox(f"{idx + 1}) {item}", key=f"audit_common_{facility_type}_{idx}")
            with c2:
                memo = st.text_input("메모", key=f"audit_common_memo_{facility_type}_{idx}", label_visibility="collapsed", placeholder="메모 (선택)")
            common_records.append({"item": item, "checked": checked, "memo": memo.strip()})

    facility_records = []
    with st.container(border=True):
        st.markdown(f'<div class="section-title"><span class="section-num">2</span> {facility_type} 중점 점검 항목</div>', unsafe_allow_html=True)
        for idx, item in enumerate(fac_items):
            c1, c2 = st.columns([0.66, 0.34], vertical_alignment="center")
            with c1:
                checked = st.checkbox(f"{idx + 1}) {item}", key=f"audit_fac_{facility_type}_{idx}")
            with c2:
                memo = st.text_input("메모", key=f"audit_fac_memo_{facility_type}_{idx}", label_visibility="collapsed", placeholder="메모 (선택)")
            facility_records.append({"item": item, "checked": checked, "memo": memo.strip()})

    if st.button("🖨️ 감사 점검표 A4 인쇄용 요약 보기", use_container_width=True, key=f"btn_audit_a4_{facility_type}"):
        show_audit_a4_dialog(facility_type, check_ym, common_records, facility_records, direct_ratio, mandatory_ratio_pct, agency_info=agency_info)

HOME_CARE_TIME_FEES = {
    60: 25320,
    90: 34120,
    120: 43430,
    150: 50640,
    180: 57020,
    210: 63530,
    240: 70080,
}

HOME_CARE_MONTHLY_CAPS = {
    "1등급": 2512900,
    "2등급": 2331200,
    "3등급": 1528200,
    "4등급": 1409700,
    "5등급": 1208900,
    "인지지원등급": 676320,
}

HOME_CARE_DEFAULT_GRADES = {
    "1등급": 1,
    "2등급": 2,
    "3등급": 6,
    "4등급": 8,
    "5등급": 4,
    "인지지원등급": 1,
}

def calc_home_care_grade_simulation(grade_counts, visit_hours, avg_days):
    visit_minutes = int(round(visit_hours * 60))
    unit_fee = HOME_CARE_TIME_FEES.get(visit_minutes, 57020)
    rows = []
    total_n = 0
    total_rev = 0
    total_hours = 0.0
    raw_total_hours = 0.0
    capped_grades = []
    for grade, cap in HOME_CARE_MONTHLY_CAPS.items():
        cnt = int(grade_counts.get(grade, 0))
        if cnt <= 0:
            continue
        total_n += cnt
        raw_rev_1 = unit_fee * avg_days
        raw_hours_1 = visit_hours * avg_days
        if raw_rev_1 > cap and raw_rev_1 > 0:
            capped_rev_1 = cap
            ratio = cap / raw_rev_1
            actual_hours_1 = raw_hours_1 * ratio
            capped = True
            capped_grades.append(grade)
        else:
            capped_rev_1 = raw_rev_1
            actual_hours_1 = raw_hours_1
            capped = False
        grade_rev = int(round_half_up(capped_rev_1 * cnt, -1))
        grade_hours = round(actual_hours_1 * cnt, 1)
        raw_total_hours += raw_hours_1 * cnt
        total_rev += grade_rev
        total_hours += grade_hours
        util_pct = (capped_rev_1 / cap * 100.0) if cap > 0 else 0.0
        rows.append({
            "등급": grade,
            "인원": cnt,
            "월 한도액": cap,
            "1인 월 매출": int(round_half_up(capped_rev_1, -1)),
            "한도 이용률(%)": round(util_pct, 1),
            "등급 합계 매출": grade_rev,
            "월 제공시간(h)": grade_hours,
            "한도 상한 적용": "상한 적용 (시간 비례조정)" if capped else "한도 내",
        })
    return {
        "total_n": total_n,
        "visit_hours": visit_hours,
        "visit_minutes": visit_minutes,
        "unit_fee": unit_fee,
        "total_care_revenue": total_rev,
        "total_service_hours": round(total_hours, 1),
        "raw_service_hours": round(raw_total_hours, 1),
        "capped_grades": capped_grades,
        "rows": rows,
    }

HOME_CARE_BRACKETS = [
    ("주 10시간 (월 43h · 초단시간)", 10, 43),
    ("주 14시간 (월 59h · 초단시간)", 14, 59),
    ("주 15시간 (월 65h · 4대보험·퇴직)", 15, 65),
    ("주 20시간 (월 87h)", 20, 87),
    ("주 30시간 (월 130h)", 30, 130),
    ("주 40시간 (월 174h · 전일제)", 40, 174),
]

def calc_home_caregiver_row(weekly_h, base_wage, ins_rate=0.105, monthly_h=None):
    if monthly_h is None:
        monthly_h = max(1, int(round(weekly_h * 4.345)))
    is_15 = weekly_h >= 15
    base_pay = int(round(monthly_h * base_wage))
    holiday_pay = int(round(base_pay * 0.20)) if is_15 else 0
    annual_pay = int(round((15.0 / 12.0) * (weekly_h / 5.0) * base_wage)) if is_15 else 0
    gross_pay = base_pay + holiday_pay + annual_pay
    emp_ins_rate = ins_rate if is_15 else 0.020
    employer_ins = int(round(gross_pay * emp_ins_rate))
    severance = int(round(gross_pay / 12.0)) if is_15 else 0
    worker_ded = int(round(gross_pay * (0.094 if is_15 else 0.009)))
    net_pay = gross_pay - worker_ded
    agency_total = gross_pay + employer_ins + severance
    effective_hourly = int(round(agency_total / monthly_h)) if monthly_h > 0 else 0
    return {
        "monthly_h": monthly_h, "base_pay": base_pay, "holiday_pay": holiday_pay,
        "annual_pay": annual_pay, "gross_pay": gross_pay, "employer_ins": employer_ins,
        "severance": severance, "net_pay": net_pay, "agency_total": agency_total,
        "effective_hourly": effective_hourly, "is_15": is_15,
    }

def home_care_sw_limit(n):
    if n < 15:
        return 0
    if n < 45:
        return 1
    if n < 75:
        return 2
    return 3

def calc_home_care_bonus(current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate):
    info = {"level": "none", "bonus": 0, "extra_headcount": 0, "points": 0.0, "points_raw": 0.0, "cap": 0.0,
            "rate_pct": 0.0, "rows": [], "message": "", "notes": [], "service_score": 1.8, "nhis_rate": nhis_rate, "is_home": True}
    if current_n < 15:
        info["message"] = f"방문요양 수급자 {current_n}명 (15명 미만은 사회복지사 배치 가산 대상 아님 → 가산금 0원)"
        return info
    shortage_roles = [role for role, req in legal_staff.items() if actual_staff.get(role, 0) < req]
    if shortage_roles:
        info["level"] = "blocked"
        info["message"] = f"법정 인원 미달로 가산 불가 (미달 직종: {', '.join(shortage_roles)}) → 사회복지사 배치 가산금 0원"
        return info
    max_sw = home_care_sw_limit(current_n)
    actual_sw = int(math.floor(round(actual_staff.get("사회복지사", 0), 2) + 1e-9))
    recognized_sw = min(actual_sw, max_sw)
    if recognized_sw <= 0:
        info["message"] = "사회복지사 미배치로 배치 가산금 0원"
        return info
    # 고시 제58조: 1명째(의무배치) 1.8점, 2명째 이상 1인당 1.2점, 2명 이상 시 +0.2점 추가
    points = 1.8 + max(0, recognized_sw - 1) * 1.2 + (0.2 if recognized_sw >= 2 else 0.0)
    points = round(points, 2)
    bonus = int(round_half_up(total_care_revenue * nhis_rate * (points / current_n) * 1.8, -1))
    rate_pct = (bonus / total_care_revenue * 100) if total_care_revenue else 0.0
    remark = f"구간 최대 인정 {max_sw}명" + (" · 2명 이상 +0.2점 가산" if recognized_sw >= 2 else "")
    info.update({
        "level": "ok", "bonus": bonus, "extra_headcount": recognized_sw, "points": points, "points_raw": points,
        "rate_pct": rate_pct,
        "rows": [{"직종": "사회복지사", "수급자 수": f"{current_n}명", "실제 배치": actual_sw, "인정 인원": recognized_sw, "가산 점수": points, "비고": remark}],
        "message": f"✨ 방문요양 사회복지사 배치 가산 적용: 수급자 {current_n}명 · 인정 사회복지사 {recognized_sw}명 (점수 {points:.1f}점 / 가산율 {rate_pct:.1f}%) → 월 예상 가산금 +{bonus:,}원",
        "notes": [f"수급자 구간 기준: 15~44명 최대 1명 / 45~74명 최대 2명 / 75명 이상 최대 3명 (현재 최대 {max_sw}명)"],
    })
    return info

def render_home_care_wage_and_severance_tab(ins_rate, base_wage, avg_visit_hours, weekly_work_days, home_pay_mode):
    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">1</span> 요양보호사 주간·월간 근무시간별 상세 보수표</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            t_wage = st.number_input("기준 기본시급 (원)", min_value=9860, max_value=30000, value=int(base_wage), step=100, key="tab_home_wage")
            st.markdown(f'<div class="sidebar-amt">{t_wage:,} 원 / 시간</div>', unsafe_allow_html=True)
        with c2:
            t_hours = st.number_input("수급자 1인당 일 방문시간 (최대 4시간)", min_value=1.0, max_value=4.0, value=min(4.0, float(avg_visit_hours)), step=0.5, key="tab_home_hours")
        with c3:
            t_days = st.number_input("주 근무일수 (일)", min_value=1, max_value=6, value=int(weekly_work_days), step=1, key="tab_home_days")

        cur_weekly_h = t_hours * t_days
        cur_row = calc_home_caregiver_row(cur_weekly_h, t_wage, ins_rate)
        mode_note = "현재 상단 P&L에 **시급 연동 방식**으로 실시간 반영 중" if home_pay_mode == "상세 보수표 시급 연동 방식" else "좌측 사이드바에서 **'상세 보수표 시급 연동 방식'** 선택 시 P&L에 즉시 반영됩니다"
        st.markdown(
            f'<div class="bonus-bar bonus-ok">📌 설정 근무조건 (주 {cur_weekly_h:.1f}시간 · 월 약 {cur_row["monthly_h"]}h) → 요양보호사 실수령 약 <b>{cur_row["net_pay"]:,}원</b> · 기관 총부담 <b>{cur_row["agency_total"]:,}원</b> (실질 시급 <b>{cur_row["effective_hourly"]:,}원</b>)</div>',
            unsafe_allow_html=True,
        )
        st.caption(f"※ {mode_note} · 4대보험 사업주 부담률: 주 15시간 미만 고용·산재 약 2.0%, 주 15시간 이상 {ins_rate*100:.1f}% 적용")

        table_rows = []
        for label, wh, mh in HOME_CARE_BRACKETS:
            r = calc_home_caregiver_row(wh, t_wage, ins_rate, monthly_h=mh)
            table_rows.append({
                "근무시간 구간": label,
                "월 소정시간": f"{r['monthly_h']}h",
                "기본급": f"{r['base_pay']:,}원",
                "주휴수당": f"{r['holiday_pay']:,}원",
                "연차수당(월비례)": f"{r['annual_pay']:,}원",
                "4대보험(사업주)": f"{r['employer_ins']:,}원",
                "월 퇴직충당금": f"{r['severance']:,}원",
                "예상 실수령액": f"{r['net_pay']:,}원",
                "기관 총부담액": f"{r['agency_total']:,}원",
                "실질 시급": f"{r['effective_hourly']:,}원",
            })
        st.dataframe(pd.DataFrame(table_rows), hide_index=True, use_container_width=True)

    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">2</span> 🧮 요양보호사 퇴직금 정밀 계산기</div>', unsafe_allow_html=True)
        default_start = date(date.today().year - 1, date.today().month, min(date.today().day, 28))
        sc1, sc2, sc3, sc4 = st.columns([1, 1, 1.2, 1])
        with sc1:
            s_start = st.date_input("입사일", value=default_start, key="sev_start_date")
        with sc2:
            s_end = st.date_input("퇴사예정일", value=date.today(), key="sev_end_date")
        with sc3:
            pay_input_type = st.radio("급여 입력 기준", ["월 평균 급여", "최근 3개월 총급여"], horizontal=True, key="sev_pay_type")
        with sc4:
            is_over_15 = st.checkbox("주 15시간 이상 근무", value=True, key="sev_over_15")

        if pay_input_type == "월 평균 급여":
            monthly_avg = st.number_input("월 평균 급여 (세전, 원)", min_value=0, value=max(cur_row["gross_pay"], 1000000), step=50000, key="sev_monthly_avg")
            three_month_total = monthly_avg * 3
            st.markdown(f'<div class="sidebar-amt">최근 3개월 환산 총급여: {three_month_total:,} 원</div>', unsafe_allow_html=True)
        else:
            three_month_total = st.number_input("최근 3개월 총급여 (세전, 원)", min_value=0, value=max(cur_row["gross_pay"] * 3, 3000000), step=100000, key="sev_3m_total")
            st.markdown(f'<div class="sidebar-amt">월 평균 환산 급여: {int(three_month_total / 3):,} 원</div>', unsafe_allow_html=True)

        tenure_days = (s_end - s_start).days + 1 if s_end >= s_start else 0
        daily_avg_wage = three_month_total / 90.0 if three_month_total > 0 else 0.0
        eligible = is_over_15 and tenure_days >= 365
        expected_sev = int(round_half_up(daily_avg_wage * 30 * tenure_days / 365.0)) if eligible else 0
        monthly_reserve = int(round_half_up((three_month_total / 3.0) / 12.0)) if is_over_15 else 0

        if not eligible:
            reason = "주 15시간 미만 근무" if not is_over_15 else f"재직기간 {tenure_days:,}일 (365일 미만)"
            st.markdown(f'<div class="bonus-bar bonus-blocked">⚠️ 법정 퇴직금 지급 대상 아님 ({reason})</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="bonus-bar bonus-ok">✅ 법정 퇴직금 지급 대상 충족 (주 15시간 이상 · 재직 {tenure_days:,}일 / {tenure_days/365:.2f}년)</div>', unsafe_allow_html=True)

        sev_cls = "kpi-profit-pos" if eligible else "kpi-expense"
        st.markdown(
            f"""
            <div class="kpi-grid" style="margin-top: 12px;">
                <div class="kpi-card kpi-ratio">
                    <div class="kpi-label">총 재직일수</div>
                    <div class="kpi-value">{tenure_days:,} 일</div>
                    <div class="kpi-sub">약 {tenure_days/365:.2f}년 ({s_start.strftime('%Y-%m-%d')} ~ {s_end.strftime('%Y-%m-%d')})</div>
                </div>
                <div class="kpi-card kpi-revenue">
                    <div class="kpi-label">1일 평균임금</div>
                    <div class="kpi-value">{daily_avg_wage:,.0f} 원</div>
                    <div class="kpi-sub">최근 3개월 총급여 ÷ 90일 기준</div>
                </div>
                <div class="kpi-card {sev_cls}">
                    <div class="kpi-label">예상 법정 퇴직금</div>
                    <div class="kpi-value">{expected_sev:,} 원</div>
                    <div class="kpi-sub">1일 평균임금 × 30일 × 재직일수 ÷ 365</div>
                </div>
                <div class="kpi-card kpi-expense">
                    <div class="kpi-label">월별 사전 적립 권장액</div>
                    <div class="kpi-value">{monthly_reserve:,} 원</div>
                    <div class="kpi-sub">월 평균 급여 ÷ 12 (8.33%)</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

BONUS_CAP_TABLES = {
    "nursing_home": [(10, 1.4), (30, 2.6), (50, 4.0), (70, 5.2), (90, 6.6), (float("inf"), 7.8)],
    "group_day": [(5, 1.4), (10, 2.6), (30, 4.0), (50, 6.4), (70, 8.8), (80, 10.0), (90, 11.2), (120, 13.6), (float("inf"), 14.8)],
}
BONUS_SERVICE_SCORE = {"요양원": 1.0, "노인요양공동생활가정": 1.0, "주간보호": 1.5}
BONUS_ROLE_RULES = {
    "요양원": [("사회복지사", 1.4, None), ("간호(조무)사", 1.2, 19.0), ("물리치료사", 1.4, None)],
    "노인요양공동생활가정": [("사회복지사", 1.4, None), ("간호/물리치료사", 1.2, 19.0), ("요양보호사", 1.2, 2.4)],
    "주간보호": [("사회복지사", 1.4, None), ("간호/물리치료사", 1.2, 19.0), ("요양보호사", 1.2, 6.4)],
}

def get_bonus_cap(facility_type, n):
    table = BONUS_CAP_TABLES["nursing_home"] if facility_type == "요양원" else BONUS_CAP_TABLES["group_day"]
    for upper, cap in table:
        if n < upper:
            return cap
    return table[-1][1]

def social_worker_extra_limit(n):
    if n < 30:
        return 1
    return 2 if n < 100 else 3

def calc_staffing_bonus(facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate, apply_cg_bonus=True):
    info = {"level": "na", "bonus": 0, "extra_headcount": 0, "points": 0.0, "points_raw": 0.0, "cap": 0.0,
            "rate_pct": 0.0, "rows": [], "message": "", "notes": []}
    if facility_type == "방문요양":
        return calc_home_care_bonus(current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate)
    if facility_type not in BONUS_SERVICE_SCORE:
        info["message"] = "가산 대상 기관이 아닙니다 (0원)"
        return info
    if current_n <= 0:
        info["level"] = "none"
        info["message"] = "현원이 없어 인력추가배치 가산금을 산정하지 않습니다 (0원)"
        return info
    shortage_roles = [role for role, req in legal_staff.items() if actual_staff.get(role, 0) < req]
    if shortage_roles:
        info["level"] = "blocked"
        info["message"] = f"법정 인원 미달로 가산 불가 (미달 직종: {', '.join(shortage_roles)}) → 추가배치 가산금 0원"
        return info

    rows = []
    in_cap_points = 0.0
    out_cap_points = 0.0
    recognized_heads = 0
    extra_total = 0
    recognized_cg = 0
    for role, per_point, ratio_limit in BONUS_ROLE_RULES[facility_type]:
        legal = legal_staff.get(role, 0)
        actual = actual_staff.get(role, 0)
        extra = int(math.floor(round(actual - legal, 2) + 1e-9)) if actual > legal else 0
        recognized = extra
        remark = ""
        if extra >= 1:
            extra_total += extra
            if role == "사회복지사":
                limit = social_worker_extra_limit(current_n)
                if extra > limit:
                    recognized = limit
                    remark = f"사회복지사 인정 상한 {limit}명 적용"
            if ratio_limit is not None and actual > 0:
                ratio = truncate_2(current_n / actual)
                if ratio >= Decimal(str(ratio_limit)):
                    recognized = 0
                    remark = f"1인당 입소자 {ratio}명 (기준 {ratio_limit}명 미만 아님)"
                else:
                    remark = (remark + " · " if remark else "") + f"1인당 입소자 {ratio}명 (기준 {ratio_limit}명 미만 충족)"
        points = round(recognized * per_point, 2)
        if recognized:
            recognized_heads += recognized
            in_cap_points += points
            if role == "요양보호사":
                recognized_cg += recognized
        if extra >= 1 or actual > 0:
            rows.append({"직종": role, "법정": legal, "실제": actual, "추가": extra, "인정 인원": recognized, "점수": points, "비고": remark})
    if facility_type == "요양원":
        cg_legal, cg_actual = legal_staff.get("요양보호사", 0), actual_staff.get("요양보호사", 0)
        cg_extra = int(math.floor(round(cg_actual - cg_legal, 2) + 1e-9)) if cg_actual > cg_legal else 0
        if cg_extra >= 1:
            extra_total += cg_extra
            if apply_cg_bonus:
                cg_pts = round(cg_extra * 1.2, 2)
                in_cap_points += cg_pts
                recognized_heads += cg_extra
                recognized_cg += cg_extra
                rows.append({"직종": "요양보호사", "법정": cg_legal, "실제": cg_actual, "추가": cg_extra, "인정 인원": cg_extra, "점수": cg_pts, "비고": "2026년 요양보호사 추가배치 가산 반영 (1인당 1.2점)"})
            else:
                rows.append({"직종": "요양보호사", "법정": cg_legal, "실제": cg_actual, "추가": cg_extra, "인정 인원": 0, "점수": 0.0, "비고": "사용자 선택: 요양보호사 추가배치 가산 미적용"})

    if facility_type != "노인요양공동생활가정":
        cook_legal = legal_staff.get("조리원", 0)
        cook_actual = actual_staff.get("조리원", 0)
        cook_extra = int(math.floor(round(cook_actual - cook_legal, 2) + 1e-9)) if cook_actual > cook_legal else 0
        if cook_extra >= 1:
            extra_total += cook_extra
            cook_pt = 1.0 if facility_type == "요양원" else 1.2
            recognized_heads += cook_extra
            out_cap_points += cook_pt
            rows.append({"직종": "조리원", "법정": cook_legal, "실제": cook_actual, "추가": cook_extra, "인정 인원": cook_extra, "점수": cook_pt, "비고": "상근 1.0명 단위 초과 시 정액 점수 (0.5명 단시간 제외)"})

    cap = get_bonus_cap(facility_type, current_n)
    applied_in_cap = min(in_cap_points, cap)
    special_points = 0.0
    if facility_type == "노인요양공동생활가정" and (applied_in_cap + out_cap_points) > 0:
        special_points = 0.4 if recognized_cg > 0 else 0.25
    total_points = round(applied_in_cap + out_cap_points + special_points, 2)
    if in_cap_points > cap:
        info["notes"].append(f"입소자 {current_n}명 규모 가산점수 인정범위 {cap}점 이하 적용 (산정 {in_cap_points:.1f}점 → {cap:.1f}점)")
    if special_points:
        info["notes"].append(f"노인요양공동생활가정 가산 특례 +{special_points}점 (인정범위 외)")
    if out_cap_points:
        info["notes"].append(f"조리원 점수 {out_cap_points}점은 인정범위에 포함하지 않음")

    service_score = BONUS_SERVICE_SCORE[facility_type]
    bonus = 0
    if total_points > 0:
        bonus = int(round_half_up(total_care_revenue * nhis_rate * (total_points / current_n) * service_score, -1))
    info.update({
        "bonus": bonus, "extra_headcount": recognized_heads, "points": total_points, "points_raw": round(in_cap_points + out_cap_points, 2),
        "cap": cap, "rows": rows, "service_score": service_score, "nhis_rate": nhis_rate,
        "rate_pct": (bonus / total_care_revenue * 100) if total_care_revenue else 0.0,
    })
    if total_points > 0:
        info["level"] = "ok"
    else:
        info["level"] = "none"
        if extra_total > 0:
            info["message"] = f"추가 배치 인원 {extra_total}명이 있으나 가산 요건 미충족 (추가배치 가산금 0원)"
        else:
            info["message"] = "법정 최소 인원 배치 중 (추가배치 가산금 0원)"
    return info

def render_bonus_summary(info):
    level = info["level"]
    if level == "ok":
        css = "bonus-ok"
        text = info["message"] if info.get("is_home") else f"✨ 인력 추가배치 가산 적용 중: 추가 인원 {info['extra_headcount']}명 (인정 점수 {info['points']:.1f}점 / 가산율 {info['rate_pct']:.1f}%) → 월 예상 가산금 +{info['bonus']:,}원"
    elif level == "blocked":
        css, text = "bonus-blocked", f"⚠️ {info['message']}"
    else:
        css, text = "bonus-none", info["message"]
    st.markdown(f'<div class="bonus-bar {css}">{text}</div>', unsafe_allow_html=True)
    if info["rows"]:
        with st.expander("📋 가산금 산출 내역 보기", expanded=False):
            st.dataframe(pd.DataFrame(info["rows"]), hide_index=True, use_container_width=True)
            for note in info["notes"]:
                st.caption("• " + note)
            basis_art = "제57~58조" if info.get("is_home") else "제55~56조"
            st.caption(f"산식: 급여매출 × 공단부담률({info.get('nhis_rate', 0):.0%}) × (인정 점수 ÷ 수급자 수) × 서비스유형점수({info.get('service_score', 1)}) · 근거: 장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시 {basis_art} (2026-10-01 시행본). 예상치이며 실제 청구액과 다를 수 있습니다.")

def calc_bonus_penalty(facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate, apply_cg_bonus=True):
    shortage_alert = any(actual_staff.get(role, 0) < req for role, req in legal_staff.items())
    penalty_amount = 0
    status_msg = ""
    bonus_info = calc_staffing_bonus(facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate, apply_cg_bonus=apply_cg_bonus)
    if current_n <= 0:
        return False, 0, 0, "", bonus_info
    if shortage_alert:
        if facility_type in ["요양원", "주간보호", "노인요양공동생활가정"]:
            penalty_amount = int(round_half_up(total_care_revenue * 0.10, -1))
            status_msg = f"⚠️ 법정 인력 미달로 인한 예상 감산액 (10% 가정): -{penalty_amount:,}원"
        else:
            status_msg = "⚠️ 사회복지사 배치 미달 시 가산금 미지급 및 환수 리스크가 발생합니다."
    return shortage_alert, bonus_info["bonus"], penalty_amount, status_msg, bonus_info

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
    direct_labor_cost = 0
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
        direct_labor_cost = int(s_df[s_df["role"].isin(DIRECT_SERVICE_ROLES)]["total_cost"].sum())

    if facility_type == "방문요양" and len(s_df[s_df["emp_type"] == "시급제"]) == 0:
        _h_cost = int(total_care_revenue * float(rates.get("hourly_caregiver_ratio", 0.75)))
        total_labor_cost += _h_cost
        direct_labor_cost += _h_cost

    cost_df = df_costs[df_costs["facility_type"] == facility_type].copy()
    fixed_rent = int(cost_df[(cost_df["cost_type"] == "고정비") & (cost_df["category"] == "임대·금융")]["amount"].sum())
    fixed_util = int(cost_df[(cost_df["cost_type"] == "고정비") & (cost_df["category"] != "임대·금융")]["amount"].sum())
    total_var_cost = int(cost_df[cost_df["cost_type"] == "변동비"]["amount"].sum()) * current_n

    return {
        "current_n": current_n, "avg_days": avg_days, "total_care_revenue": total_care_revenue,
        "total_nhis_rev": total_nhis_rev, "total_copay_rev": total_copay_rev,
        "non_covered_revenue": non_covered_revenue, "actual_staff": actual_staff,
        "total_labor_cost": total_labor_cost, "direct_labor_cost": direct_labor_cost, "fixed_rent": fixed_rent, "fixed_util": fixed_util,
        "total_var_cost": total_var_cost, "client_detail_df": merged, "staff_detail_df": s_df,
    }

def _build_consult_memo_html(
    facility_type, current_n, total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
    fixed_rent, fixed_util, total_var_cost, actual_staff, salaries, rates,
    total_labor_cost, labor_ratio, direct_labor_cost, direct_ratio, mandatory_ratio_pct,
    net_profit, owner_concurrent, director_gross_pay, custom_memo="", accent="#1F4E78",
    avg_days=30, facility_grade_summary=None, home_grade_summary=None,
    doctor_contract_cost=0, fixed_safety_cost=0, variable_caregiver_cost=0, property_info=None, director_mode=None
):
    """사이드바 수급자 등급·수가·비급여·비용·급여 단가 및 법정 인건비 산출근거·수식을 실시간 대입한 4단 구조화 상담 메모 HTML 생성."""
    d_mode = _resolve_director_mode(director_mode, owner_concurrent)
    is_hired_dir = (d_mode == DIRECTOR_MODES[0])
    is_owner_paid = (d_mode == DIRECTOR_MODES[1])
    is_paid_dir = (d_mode != DIRECTOR_MODES[2])
    ins_rate = float((rates or {}).get("employer_ins_rate", 0.105))
    sev_rate = float((rates or {}).get("severance_rate", 0.0833))
    burden_mult = 1.0 + ins_rate + sev_rate
    burden_pct = (ins_rate + sev_rate) * 100.0

    staff_map = actual_staff or {}
    sal_map = salaries or DEFAULT_SALARIES
    var_per_n = int(round(total_var_cost / current_n)) if current_n > 0 else 0
    non_cov_per_n = int(round(non_covered_revenue / current_n)) if current_n > 0 else 0
    doc_safety_total = int(doctor_contract_cost or 0) + int(fixed_safety_cost or 0)
    total_fixed = int(fixed_rent) + int(fixed_util) + doc_safety_total
    profit_rate = (net_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0
    owner_total = (int(net_profit) + int(director_gross_pay)) if is_owner_paid else int(net_profit)

    # 손익분기(BEP) 수급자 수 및 정원 대비 가동률 산출
    _rev_p = (total_revenue / current_n) if current_n > 0 else 0.0
    _var_tot_bep = int(total_var_cost) + int(variable_caregiver_cost or 0)
    _var_p = (_var_tot_bep / current_n) if current_n > 0 else 0.0
    _fix_tot_bep = max(0, int(total_labor_cost) + total_fixed - int(variable_caregiver_cost or 0))
    _cm = _rev_p - _var_p
    _cap_ref = 9 if facility_type == "노인요양공동생활가정" else (29 if (facility_type == "요양원" and int(current_n) <= 29) else max(int(current_n), 30))
    if _cm > 0:
        _bep_exact = _fix_tot_bep / _cm
        _bep_occ = (_bep_exact / _cap_ref * 100.0) if _cap_ref > 0 else 0.0
        bep_summary_txt = f"<strong>{_bep_exact:.1f}명</strong> (기준 정원 {_cap_ref}인 대비 가동률 <strong>{_bep_occ:.1f}%</strong>)"
    else:
        bep_summary_txt = "산출 불가 (공헌이익 ≤ 0)"

    # ①-1 등급별 급여매출 세부 산출 내역 (1명 이상 등급만 자동 나열)
    grade_detail_lines = []
    if facility_type == "방문요양" and home_grade_summary and home_grade_summary.get("rows"):
        u_fee = int(home_grade_summary.get("unit_fee", 0))
        v_min = int(home_grade_summary.get("visit_minutes", 180))
        for gr in home_grade_summary["rows"]:
            cnt_g = int(gr.get("인원", 0) or 0)
            if cnt_g <= 0:
                continue
            grade_detail_lines.append(
                f"<div class='cm-sub'>· {html.escape(str(gr['등급']))}({cnt_g}명): "
                f"{u_fee:,}원({v_min}분) × {int(avg_days)}일 × {cnt_g}명 (한도 {float(gr.get('한도 이용률(%)', 0)):.1f}%) = "
                f"<strong>{int(gr.get('등급 합계 매출', 0)):,}원</strong></div>"
            )
    elif facility_grade_summary and facility_grade_summary.get("rows"):
        for gr in facility_grade_summary["rows"]:
            cnt_g = int(gr.get("인원", 0) or 0)
            if cnt_g <= 0:
                continue
            day_fee = int(gr.get("1일 수가", 0) or 0)
            use_d = int(gr.get("월 이용일수", avg_days) or avg_days)
            g_rev = int(gr.get("등급 합계 매출", 0) or 0)
            grade_detail_lines.append(
                f"<div class='cm-sub'>· {html.escape(str(gr['등급']))}({cnt_g}명): "
                f"{day_fee:,}원 × {use_d}일 × {cnt_g}명 = <strong>{g_rev:,}원</strong></div>"
            )
    if not grade_detail_lines:
        grade_detail_lines.append(
            f"<div class='cm-sub'>· 실제 운영 등록 수급자 {int(current_n)}명 · 월 평균 {int(avg_days)}일 기준 등급별 2026년 급여수가 자동 집계</div>"
        )
    grade_detail_html = "".join(grade_detail_lines)

    is_inpatient = facility_type in ("요양원", "노인요양공동생활가정")
    copay_pct_txt = "20%" if is_inpatient else "15%"
    copay_red_txt = "8~12%" if is_inpatient else "6~9%"
    if facility_type == "방문요양":
        non_cov_detail_html = (
            f"<div class='cm-sub'>· 방문요양은 식대·간식비 비급여 없음 (0원) / 수급자 1인당 자부담: 법정 본인부담금(급여비용의 15%, 감경대상자 6~9% · 기초수급자 0%)</div>"
        )
    elif is_inpatient:
        non_cov_detail_html = (
            f"<div class='cm-sub'>· 산출 공식: 수급자 1인당 월 비급여 단가 <strong>{non_cov_per_n:,}원</strong> × 기준 현원 {int(current_n)}명 = <strong>{int(non_covered_revenue):,}원</strong></div>"
            "<div class='cm-sub'>· 세부 구성(업계 실무 평균): 주식비(식대) 월 약 270,000~330,000원(1일 3식×30일) + 간식비·기호식품비 월 약 60,000~90,000원 + 이·미용비 등 실비 합산 평균 기준 <span style='color:#64748B;'>(상급침실료 별도 선택 시 추가)</span></div>"
            f"<div class='cm-sub'>· 수급자 1인당 월 평균 자부담: 법정 본인부담금(급여비용의 {copay_pct_txt}, 감경대상자 {copay_red_txt} · 기초수급자 0%) + 비급여 식대·간식비(<strong>{non_cov_per_n:,}원</strong>)</div>"
        )
    else:
        non_cov_detail_html = (
            f"<div class='cm-sub'>· 산출 공식: 수급자 1인당 월 비급여 단가 <strong>{non_cov_per_n:,}원</strong> × 기준 현원 {int(current_n)}명 = <strong>{int(non_covered_revenue):,}원</strong></div>"
            "<div class='cm-sub'>· 세부 구성(주·야간보호 실무 평균): 중식(식대)·간식비 월 약 140,000~160,000원(월 평균 이용일수 기준) 등 실비 합산 평균</div>"
            f"<div class='cm-sub'>· 수급자 1인당 월 평균 자부담: 법정 본인부담금(급여비용의 {copay_pct_txt}, 감경대상자 {copay_red_txt} · 기초수급자 0%) + 비급여 식대·간식비(<strong>{non_cov_per_n:,}원</strong>)</div>"
        )

    def _fmt_cnt(v):
        fv = float(v or 0)
        return f"{int(fv)}" if abs(fv - round(fv)) < 1e-6 else f"{fv:.1f}"

    dir_cnt = float(staff_map.get("시설장", 0) or 0)
    dir_base = int(sal_map.get("시설장", DEFAULT_SALARIES["시설장"]))
    dir_total = int(round(dir_cnt * dir_base * burden_mult)) if is_paid_dir else 0
    if is_hired_dir:
        dir_memo_note = "(별도 시설장 채용 유급 · 고시 제11조의2 법정 인건비 의무비율 산정 시 제외)"
    elif is_owner_paid:
        dir_memo_note = "(대표자 본인 유급 겸직 · 고시 제11조의2 법정 인건비 의무비율 산정 시 제외)"
    else:
        dir_memo_note = "(대표자 본인 무급 겸직 · 별도 급여 미지급 0원 처리)"

    sw_cnt = float(staff_map.get("사회복지사", 0) or 0)
    sw_base = int(sal_map.get("사회복지사", DEFAULT_SALARIES["사회복지사"]))
    sw_total = int(round(sw_cnt * sw_base * burden_mult))

    nurse_cnt = (
        float(staff_map.get("간호/물리치료사", 0) or 0)
        + float(staff_map.get("간호(조무)사", 0) or 0)
        + float(staff_map.get("간호사", 0) or 0)
        + float(staff_map.get("물리치료사", 0) or 0)
    )
    nurse_base = int(sal_map.get("간호/물리치료사", sal_map.get("간호(조무)사", DEFAULT_SALARIES["간호/물리치료사"])))
    nurse_total = int(round(nurse_cnt * nurse_base * burden_mult))

    cg_cnt = float(staff_map.get("요양보호사", 0) or 0)
    cg_base = int(sal_map.get("요양보호사", DEFAULT_SALARIES["요양보호사"]))
    cg_total = int(round(cg_cnt * cg_base * burden_mult))

    doc_cnt = float(staff_map.get("촉탁의사", 0) or 0)
    doc_fee = int(sal_map.get("촉탁의사", DEFAULT_SALARIES.get("촉탁의사", 1000000)))
    doc_line_html = (
        f"<div class='cm-sub'>· 촉탁의사(계약의사): {doc_fee:,}원 × {_fmt_cnt(doc_cnt)}명 = <strong>{int(round(doc_cnt * doc_fee)):,}원</strong> "
        "<span style='color:#64748B;'>(4대보험·퇴직금 1.1883 미적용 · 고시 제11조의2 의무비율 분자 제외 · 법정점검비 항목에 별도 계상)</span></div>"
        if doc_cnt > 0 else ""
    )

    cook_cnt = float(staff_map.get("조리원", 0) or 0)
    cook_base = int(sal_map.get("조리원", DEFAULT_SALARIES.get("조리원", 2400000)))
    cook_total = int(round(cook_cnt * cook_base * burden_mult))
    cook_line_html = (
        f"<div class='cm-sub'>· 조리원{(' (선택 배치)' if facility_type == '노인요양공동생활가정' else '')}: "
        f"{cook_base:,}원 × {_fmt_cnt(cook_cnt)}명 × {burden_mult:.4f} = <strong>{cook_total:,}원</strong> "
        "<span style='color:#64748B;'>(총지출 합산 · 고시 제11조의2 직접인건비 의무비율 분자 제외)</span></div>"
        if cook_cnt > 0 else ""
    )

    extra_role_parts = []
    for r_nm in ("사무국장", "영양사", "기타 실무 인력"):
        rc = float(staff_map.get(r_nm, 0) or 0)
        if rc > 0:
            rb = int(sal_map.get(r_nm, DEFAULT_SALARIES.get(r_nm, 2400000)))
            rt = int(round(rc * rb * burden_mult))
            extra_role_parts.append(f"{r_nm} {rb:,}원×{_fmt_cnt(rc)}명×{burden_mult:.4f}={rt:,}원")
    extra_role_li = (
        f"<div class='cm-sub'>· 기타 배치 직종: {' / '.join(extra_role_parts)}</div>"
        if extra_role_parts else ""
    )

    req_labor_amt = int(round_half_up(total_care_revenue * (mandatory_ratio_pct / 100.0))) if total_care_revenue > 0 else 0
    diff_amt = int(direct_labor_cost) - req_labor_amt
    is_met = (direct_ratio >= mandatory_ratio_pct)
    if is_met:
        judge_html = f"<span style='color:#0B6E4F; font-weight:800;'>충족 (+{abs(diff_amt):,}원 여유)</span>"
    else:
        judge_html = f"<span style='color:#C0392B; font-weight:800;'>미달 (-{abs(diff_amt):,}원 부족)</span>"

    pinfo = property_info or {}
    is_owned_prop = bool(pinfo.get("is_owned", facility_type == "요양원"))
    prop_equity = int(pinfo.get("equity", 0) or 0)
    rent_lbl_short = "담보대출 이자(금융비용)" if is_owned_prop else "임대료"
    if is_owned_prop:
        tenure_legal_note = (
            f" 노인복지법 시행규칙 [별표 4] 제2호 가목에 따라 일반 노인요양시설은 토지·건물 소유권 확보 및 저당권 등 제한물권 말소가 원칙이므로, "
            f"월 임차료 없이 매입·인수 금융비용(대출이자 {int(fixed_rent):,}원) 기준의 자가 운영 수지로 산출되었습니다."
        )
    else:
        tenure_legal_note = (
            f" 노인복지법 시행규칙 제20조 제1항 제4호 및 [별표 4] 제2호 나목에 따라 선순위 제한물권 말소 및 등기·대항력 확보를 전제로 "
            f"월 임차료({int(fixed_rent):,}원) 기준 수지로 산출되었습니다."
        )
    roi_memo_part = ""
    if is_owned_prop and prop_equity > 0:
        _ann_net = int(net_profit) * 12
        _roi_pct = (_ann_net / prop_equity) * 100.0
        _payback_txt = f"회수기간 약 {(prop_equity / _ann_net):.1f}년" if _ann_net > 0 else "회수기간 산출 불가(적자)"
        roi_memo_part = f" &nbsp;|&nbsp; <strong>자기자본 연 수익률(ROI)</strong>: <strong>{_roi_pct:.1f}%</strong> ({_payback_txt})"

    # 기관유형·현원 규모별 자동 맞춤 종합 검토 소견
    if facility_type == "노인요양공동생활가정" or (facility_type == "요양원" and int(current_n) <= 9):
        opinion_txt = (
            f"현재 {int(current_n)}인 규모 공동생활가정은 소규모 가족형 운영 구조상 정원(9명) 대비 1~2명 공실 발생 시 "
            "고정비 부담이 급격히 커지므로 상시 만실 유지와 손익분기 재원 관리가 핵심입니다. "
            f"직접인건비 비율 <strong>{direct_ratio:.1f}%</strong>(의무기준 64.9%)를 분기별 정산으로 관리하고, "
            "3~5등급 입소 시 등급판정위원회 시설급여 인정 사유서를 반드시 구비하십시오 (※ 인지지원등급은 시설급여 입소 불가 · 재가급여 전용)."
            f"{tenure_legal_note}"
        )
    elif facility_type == "요양원" and int(current_n) >= 30:
        opinion_txt = (
            f"현재 {int(current_n)}인(30인 이상) 규모는 사무국장(1명)·물리(작업)치료사(1명)·촉탁의사(1명) 법정 의무배치가 적용되며, "
            f"요양보호사 법정 배치기준(2.1:1)에 따라 <strong>{_fmt_cnt(cg_cnt)}명</strong> 배치가 필수입니다. "
            "3~5등급 입소 시 등급판정위원회 시설급여 인정 사유서 구비가 필수이며(※ 인지지원등급은 재가급여 전용), 가동률 변동에 따른 손익분기 재원 관리, "
            "직종별 추가배치 가산점수 상한 활용, 그리고 연간 누적 직접인건비 의무비율(62.6% 이상) 분기별 정산 관리를 권고합니다."
            f"{tenure_legal_note}"
        )
    elif facility_type == "요양원":
        opinion_txt = (
            f"현재 {int(current_n)}인(정원 29인 이하) 노인요양시설은 법정 최소 인력(허가 정원 29인 기준 요양보호사 14명, 사회복지사·간호(조무)사·조리원·촉탁의사 각 1명) 체제에 "
            "연차·교대 여유 인력과 배상보험·소방점검비를 반영한 기준입니다. "
            f"실질 세전 순수익은 <strong>{int(net_profit):,}원</strong>(수익률 {profit_rate:.1f}%), 손익분기 재원은 {bep_summary_txt}이며, "
            "3~5등급 입소 시 등급판정위원회 시설급여 인정 사유서 구비(※ 인지지원등급은 시설급여 입소 불가 · 재가급여 전용)와 연간 누적 직접인건비 의무비율(62.6%) 분기별 정산을 권고합니다."
            f"{tenure_legal_note}"
        )
    else:
        if is_met:
            opinion_txt = (
                f"현재 설정 단가 및 인력 기준 적용 시 법정 인건비 의무비율 <strong>충족({direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}%)</strong> 상태이며, "
                "가동률 변동에 따른 손익분기 재원 관리 및 연간 누적 직접인건비 의무비율 분기별 정산 관리를 권고합니다."
                f"{tenure_legal_note}"
            )
        else:
            opinion_txt = (
                f"현재 설정 기준 적용 시 법정 인건비 의무비율 <strong>미달(월 {abs(diff_amt):,}원 부족)</strong> 상태이므로, "
                "요양보호사 등 직접인력 처우개선비·상여금·퇴직적립금 보완 편성과 연간 누적 직접인건비 의무비율 분기별 정산 관리를 권고합니다."
                f"{tenure_legal_note}"
            )

    pen_part = f" - 인력 미달 감산액 {int(penalty_amount):,}원" if int(penalty_amount or 0) > 0 else ""
    if is_hired_dir:
        owner_summary_html = (
            f"<strong>시설장(별도 채용) 월 기본급</strong> {int(director_gross_pay):,}원 &nbsp;|&nbsp; "
            f"<strong>기관 순수익(대표자 몫)</strong>: <strong>{int(net_profit):,}원</strong> (수익률 {profit_rate:.1f}%)"
        )
        hired_memo_caution = (
            "<div class='cm-item' style='color:#92400E;'>• <strong>[특수관계인·가족 시설장 채용 유의]</strong> "
            "주 40시간 상근 근무 입증(출퇴근 기록·업무일지), 보수일람표 등재 및 지자체 예산 보고 필수, "
            "법정 직접인건비 의무비율(64.9%/62.6%) 분자 제외.</div>"
        )
    elif is_owner_paid:
        owner_summary_html = (
            f"<strong>대표자 월 총수령액</strong> = 순수익 {int(net_profit):,}원 + 대표자 시설장 급여 {int(director_gross_pay):,}원 "
            f"= <strong>{owner_total:,}원</strong> (수익률 {profit_rate:.1f}%)"
        )
        hired_memo_caution = ""
    else:
        owner_summary_html = (
            f"<strong>대표자 본인 무급 겸직</strong> = 기관 순수익 전액 귀속 <strong>{int(net_profit):,}원</strong> "
            f"(시설장 급여 0원 · 수익률 {profit_rate:.1f}%)"
        )
        hired_memo_caution = ""

    custom_block = ""
    if str(custom_memo or "").strip():
        esc_memo = html.escape(str(custom_memo).strip()).replace("\n", "<br>")
        custom_block = (
            "<hr style='border:none; border-top:1px dashed #94A3B8; margin:8px 0 6px 0;'/>"
            "<div class='cm-sec-title' style='color:#0F2942;'>⑤ 현장 추가 상담 메모</div>"
            f"<div class='cm-item' style='color:#0F172A;'>{esc_memo}</div>"
        )

    return (
        f"<div class='consult-memo-box' style='border-left:4px solid {accent};'>"
        f"<div class='cm-box-title' style='color:{accent};'>📋 컨설팅 종합 검토 의견 및 특이사항 (상담 메모 · 실시간 산출근거 연동)</div>"
        "<div class='cm-sec-title'>① 월간 급여·비급여 매출 및 비용 산출 수식 (2026년 수가 기준)</div>"
        f"<div class='cm-item'>1) <strong>장기요양 급여매출 산출</strong> (총 {int(current_n)}명 · 월 평균 {int(avg_days)}일 적용) — <code>∑(등급별 인원 × 2026년 1일 급여수가 × 월 이용일수)</code></div>"
        f"{grade_detail_html}"
        f"<div class='cm-sub'>· <strong>급여매출 합계(공단부담금 + 법정 본인부담금): {int(total_care_revenue):,}원</strong> <span style='color:#64748B;'>(입소형 20% · 재가 15% 법정 본인부담금 포함 총 급여비용 한도 기준)</span></div>"
        "<div class='cm-item'>2) <strong>비급여 매출 및 수급자 자부담금 산출</strong> (업계 평균 기준)</div>"
        f"{non_cov_detail_html}"
        "<div class='cm-item'>3) <strong>월 총매출 및 고정비·변동비 합계</strong></div>"
        f"<div class='cm-sub'>· <strong>월 총매출</strong> = 장기요양 급여매출 {int(total_care_revenue):,}원 + 비급여 매출 {int(non_covered_revenue):,}원 + 추가배치 가산금 {int(bonus_revenue):,}원{pen_part} = <strong>{int(total_revenue):,}원</strong></div>"
        f"<div class='cm-sub'>· <strong>월 고정비</strong> = {rent_lbl_short} {int(fixed_rent):,}원 + 공과금·세탁·차량 {int(fixed_util):,}원 + 촉탁의·배상보험·법정점검비 {doc_safety_total:,}원 = <strong>{total_fixed:,}원</strong> &nbsp;|&nbsp; <strong>월 변동비</strong> = {var_per_n:,}원 × {int(current_n)}명 = <strong>{int(total_var_cost):,}원</strong></div>"
        f"<div class='cm-sec-title'>② 직종별 인건비 및 법정부담금({burden_pct:.2f}%) 산출 수식</div>"
        f"<div class='cm-item'>• 적용 산식: <code>직종별 월 기본급 × 인원 × {burden_mult:.4f}</code> <span style='color:#475569;'>(4대보험 기관부담금 + 퇴직적립금 {burden_pct:.2f}% 자동 가산 · 촉탁의사 제외)</span></div>"
        f"<div class='cm-sub'>· 시설장: {dir_base:,}원 × {_fmt_cnt(dir_cnt)}명 × {burden_mult:.4f} = <strong>{dir_total:,}원</strong> <span style='color:#64748B;'>{dir_memo_note}</span></div>"
        f"<div class='cm-sub'>· 사회복지사: {sw_base:,}원 × {_fmt_cnt(sw_cnt)}명 × {burden_mult:.4f} = <strong>{sw_total:,}원</strong> &nbsp;|&nbsp; 간호(조무)·물리치료사: {nurse_base:,}원 × {_fmt_cnt(nurse_cnt)}명 × {burden_mult:.4f} = <strong>{nurse_total:,}원</strong></div>"
        f"<div class='cm-sub'>· 요양보호사: {cg_base:,}원 × {_fmt_cnt(cg_cnt)}명 × {burden_mult:.4f} = <strong>{cg_total:,}원</strong>{(' (방문요양 시급제 포함 전체 인건비 반영)' if facility_type == '방문요양' else '')}</div>"
        f"{cook_line_html}"
        f"{extra_role_li}"
        f"{doc_line_html}"
        f"<div class='cm-item'>• 기관 전체 종사자 인건비: <strong>{int(total_labor_cost):,}원</strong> <span style='color:#475569;'>(월 총매출 대비 {labor_ratio:.1f}%)</span></div>"
        "<div class='cm-sec-title'>③ 법정 직접인건비 의무비율 판정 수식 (보건복지부 고시 제11조의2 · 4개 직종 한정)</div>"
        "<div class='cm-item'>• 산출 공식: <code>직접인건비 인정액(사회복지사·간호(조무)사·물리치료사·요양보호사 합계) ÷ 장기요양 급여매출(비급여 제외) × 100</code></div>"
        f"<div class='cm-item'>• 적용 계산: <strong>{int(direct_labor_cost):,}원 ÷ {int(total_care_revenue):,}원 × 100 = {direct_ratio:.1f}%</strong> (법정 의무기준 {mandatory_ratio_pct:.1f}% 대비 {judge_html})</div>"
        "<div class='cm-sec-title'>④ 손익분기(BEP) 가동률 · 대표자 수령액 및 종합 검토 의견</div>"
        f"<div class='cm-item'>• <strong>손익분기(BEP) 재원</strong>: {bep_summary_txt}{roi_memo_part} &nbsp;|&nbsp; {owner_summary_html}</div>"
        f"{hired_memo_caution}"
        f"<div class='cm-item'>• <strong>검토 소견</strong>: {opinion_txt}</div>"
        f"{custom_block}"
        "</div>"
    )


def _build_scenario_comparison_html(
    facility_type, current_n, total_revenue, bonus_revenue, total_expense, total_var_cost,
    variable_caregiver_cost, salaries, rates, accent="#1F4E78"
):
    """[표준 운영 기준] vs [보수적 스트레스 기준] 2단 비교 요약 박스 HTML 생성."""
    ins_rate = float((rates or {}).get("employer_ins_rate", 0.105))
    sev_rate = float((rates or {}).get("severance_rate", 0.0833))
    cg_unit_cost = int(round(int((salaries or DEFAULT_SALARIES).get("요양보호사", 2450000)) * (1 + ins_rate + sev_rate)))
    cap_ref = 9 if facility_type == "노인요양공동생활가정" else (29 if (facility_type == "요양원" and int(current_n) <= 29) else max(int(current_n), 30))

    std_rev = int(total_revenue)
    std_exp = int(total_expense)
    std_net = std_rev - std_exp
    std_rate = (std_net / std_rev * 100.0) if std_rev > 0 else 0.0
    var_tot = int(total_var_cost) + int(variable_caregiver_cost or 0)
    rev_p = (std_rev / current_n) if current_n > 0 else 0.0
    var_p = (var_tot / current_n) if current_n > 0 else 0.0
    cm_std = rev_p - var_p
    fix_std = max(0, std_exp - var_tot)
    bep_std_txt = f"{(fix_std / cm_std):.1f}명 ({((fix_std / cm_std) / cap_ref * 100.0):.1f}%)" if cm_std > 0 else "-"

    str_rev = max(0, std_rev - int(bonus_revenue or 0))
    str_exp = std_exp + cg_unit_cost
    str_net = str_rev - str_exp
    str_rate = (str_net / str_rev * 100.0) if str_rev > 0 else 0.0
    rev_p_str = (str_rev / current_n) if current_n > 0 else 0.0
    cm_str = rev_p_str - var_p
    fix_str = max(0, str_exp - var_tot)
    bep_str_txt = f"{(fix_str / cm_str):.1f}명 ({((fix_str / cm_str) / cap_ref * 100.0):.1f}%)" if cm_str > 0 else "-"

    std_clr = "#0B6E4F" if std_net >= 0 else "#C0392B"
    str_clr = "#0B6E4F" if str_net >= 0 else "#C0392B"
    return (
        "<div class='scenario-cmp-box' style='margin-top:8px; break-inside:avoid; page-break-inside:avoid;'>"
        f"<div style='font-size:11.5px; font-weight:800; color:{accent}; margin-bottom:4px;'>📊 현실 시나리오 비교 요약 (표준 운영 vs 보수적 스트레스)</div>"
        "<table style='width:100%; border-collapse:collapse; font-size:10.8px; margin-bottom:4px;'>"
        "<thead><tr>"
        "<th style='width:24%;'>시나리오 구분</th>"
        "<th style='width:26%;'>적용 전제</th>"
        "<th style='width:18%;'>월 예상 순수익</th>"
        "<th style='width:12%;'>수익률</th>"
        "<th style='width:20%;'>손익분기 (가동률)</th>"
        "</tr></thead><tbody>"
        "<tr>"
        "<td class='center'><strong>① 표준 운영 기준</strong></td>"
        "<td>현재 설정 (가동률 ~93% · 적정 인력·가산 반영)</td>"
        f"<td class='num' style='font-weight:800; color:{std_clr};'>{std_net:+,}원</td>"
        f"<td class='num' style='font-weight:700;'>{std_rate:.1f}%</td>"
        f"<td class='center'><strong>{bep_std_txt}</strong></td>"
        "</tr>"
        "<tr>"
        "<td class='center'><strong>② 보수적 스트레스</strong></td>"
        f"<td>가산 미적용(0원) · 여유 요양보호사 +1명(+{cg_unit_cost:,}원)</td>"
        f"<td class='num' style='font-weight:800; color:{str_clr};'>{str_net:+,}원</td>"
        f"<td class='num' style='font-weight:700;'>{str_rate:.1f}%</td>"
        f"<td class='center'><strong>{bep_str_txt}</strong></td>"
        "</tr>"
        "</tbody></table></div>"
    )


def render_a4_report(
    facility_name, facility_type, current_n, avg_days, legal_staff, actual_staff, salaries, rates,
    total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
    total_labor_cost, fixed_rent, fixed_util, total_var_cost, total_expense, net_profit, labor_ratio, bw_mode=False,
    home_grade_summary=None, facility_grade_summary=None, owner_concurrent=False, director_gross_pay=0, direct_ratio=0.0, mandatory_ratio_pct=60.0, agency_info=None,
    direct_labor_cost=0, custom_memo="", doctor_contract_cost=0, fixed_safety_cost=0, variable_caregiver_cost=0, property_info=None, director_mode=None
):
    d_mode = _resolve_director_mode(director_mode, owner_concurrent)
    is_hired_dir = (d_mode == DIRECTOR_MODES[0])
    is_owner_paid = (d_mode == DIRECTOR_MODES[1])
    is_paid_dir = (d_mode != DIRECTOR_MODES[2])
    today_str = date.today().strftime("%Y년 %m월 %d일")
    accent = "#222222" if bw_mode else "#1F4E78"
    sub_bg = "#F2F2F2" if bw_mode else "#EDF4FA"
    profit_color = "#000000" if bw_mode else ("#0B6E4F" if net_profit >= 0 else "#C0392B")
    profit_rate = (net_profit / total_revenue * 100) if total_revenue > 0 else 0
    ins_rate = float(rates.get("employer_ins_rate", 0.105))
    sev_rate = float(rates.get("severance_rate", 0.0833))
    doc_safety_cost = int(doctor_contract_cost or 0) + int(fixed_safety_cost or 0)

    # 손익분기(BEP) 재원 및 가동률
    _rev_p = (total_revenue / current_n) if current_n > 0 else 0.0
    _var_tot_bep = int(total_var_cost) + int(variable_caregiver_cost or 0)
    _var_p = (_var_tot_bep / current_n) if current_n > 0 else 0.0
    _fix_tot_bep = max(0, int(total_expense) - _var_tot_bep)
    _cm = _rev_p - _var_p
    _cap_ref = 9 if facility_type == "노인요양공동생활가정" else (29 if (facility_type == "요양원" and int(current_n) <= 29) else max(int(current_n), 30))
    bep_disp_txt = f"{(_fix_tot_bep / _cm):.1f}명 (가동률 {((_fix_tot_bep / _cm) / _cap_ref * 100.0):.1f}%)" if _cm > 0 else "산출 불가"
    pinfo = property_info or {}
    is_owned_prop = bool(pinfo.get("is_owned", False))
    rent_row_lbl = str(pinfo.get("rent_label") or ("시설 담보대출 이자 (금융비용)" if is_owned_prop else "임대료 및 금융비용"))
    prop_equity = int(pinfo.get("equity", 0) or 0)
    prop_loan = int(pinfo.get("loan", 0) or 0)
    if is_owned_prop and prop_equity > 0:
        _ann_net = int(net_profit) * 12
        _roi_pct = (_ann_net / prop_equity) * 100.0
        _payback_s = f"약 {(prop_equity / _ann_net):.1f}년" if _ann_net > 0 else "산출 불가"
        roi_row_html = (
            f"<tr><th>부동산 권원 형태</th><td class='center'>자가·매입 (자기자본 {prop_equity//10000:,}만 · 대출 {prop_loan//10000:,}만)</td>"
            f"<th>자기자본 연 수익률 (ROI)</th><td class='center'><strong>{_roi_pct:.1f}%</strong> (회수기간 {_payback_s})</td></tr>"
        )
    else:
        roi_row_html = ""

    staff_rows = ""
    staff_rows_sum = 0
    for role, req_cnt in legal_staff.items():
        act_cnt = actual_staff.get(role, 0)
        if role == "촉탁의사":
            status_txt = "계약의사 (합계 제외 · 하단 별도 계상)" if act_cnt > 0 else "미배치"
            role_total = int(round(act_cnt * salaries.get(role, 1000000)))
            staff_rows += f"<tr><td>{role} <span style='font-size:10px; color:#64748B;'>(계약 · 4대보험 미적용)</span></td><td class='num'>{req_cnt}명</td><td class='num'>{act_cnt:g}명</td><td class='center'>{status_txt}</td><td class='num' style='color:#64748B;'>{role_total:,}원 (별도 계상)</td></tr>"
        else:
            if role == "시설장":
                if is_hired_dir:
                    status_txt = "별도 채용 (유급 반영)"
                elif is_owner_paid:
                    status_txt = "대표자 유급 겸직"
                else:
                    status_txt = "대표자 무급 겸직 (0원)"
                role_total = int(round(act_cnt * salaries.get(role, DEFAULT_SALARIES["시설장"]) * (1 + ins_rate + sev_rate))) if is_paid_dir else 0
            elif role == "조리원" and req_cnt == 0:
                status_txt = f"선택 배치 (+{round(act_cnt, 1):g}명)" if act_cnt > 0 else "선택 배치 (미배치)"
                role_total = int(round(act_cnt * salaries.get(role, DEFAULT_SALARIES["조리원"]) * (1 + ins_rate + sev_rate)))
            else:
                status_txt = f"결원 (-{round(req_cnt - act_cnt, 1):g})" if act_cnt < req_cnt else (f"추가 (+{round(act_cnt - req_cnt, 1):g})" if act_cnt > req_cnt else "적정")
                role_total = int(round(act_cnt * salaries.get(role, 2450000) * (1 + ins_rate + sev_rate)))
            staff_rows_sum += role_total
            staff_rows += f"<tr><td>{role}</td><td class='num'>{req_cnt}명</td><td class='num'>{act_cnt:g}명</td><td class='center'>{status_txt}</td><td class='num'>{role_total:,}원</td></tr>"
    misc_cnt_rep = float(actual_staff.get("기타 실무 인력", 0) or 0)
    if misc_cnt_rep > 0:
        misc_total = int(round(misc_cnt_rep * salaries.get("기타 실무 인력", 2450000) * (1 + ins_rate + sev_rate)))
        staff_rows_sum += misc_total
        staff_rows += f"<tr><td>기타 실무 인력</td><td class='num'>선택</td><td class='num'>{misc_cnt_rep:g}명</td><td class='center'>선택 배치</td><td class='num'>{misc_total:,}원</td></tr>"
    if facility_type == "방문요양":
        hourly_cost = int(variable_caregiver_cost) if variable_caregiver_cost else int(total_care_revenue * float(rates.get("hourly_caregiver_ratio", 0.75)))
        staff_rows_sum += hourly_cost
        staff_rows += f"<tr><td>요양보호사 (시급제)</td><td class='num'>수급자 비례</td><td class='num'>매칭 운영</td><td class='center'>적정</td><td class='num'>{hourly_cost:,}원</td></tr>"
    display_labor_total = staff_rows_sum if staff_rows_sum > 0 else total_labor_cost
    staff_basis_note = (
        f"※ 법정 최소 인원: 허가 정원(29인) 기준 요양보호사 14명 (현재 현원 {current_n}명 기준 최소 {math.ceil(current_n / 2.1)}명) · 촉탁의사(계약)는 상근 종사자 인건비 합계에서 제외되고 하단 손익계산서 '촉탁의사·배상보험·법정점검비'에 1회만 계상됩니다."
        if (facility_type == "요양원" and 10 <= int(current_n) <= 29) else
        "※ 촉탁의사(계약)는 상근 종사자 인건비 합계에서 제외되고 하단 손익계산서 '촉탁의사·배상보험·법정점검비'에 1회만 계상됩니다."
    )

    grade_section_html = ""
    sec_staff_no, sec_pnl_no = "2", "3"
    if facility_type == "방문요양" and home_grade_summary and home_grade_summary.get("rows"):
        sec_staff_no, sec_pnl_no = "3", "4"
        g_rows = ""
        for gr in home_grade_summary["rows"]:
            g_rows += (
                f"<tr><td class='center'>{gr['등급']}</td><td class='num'>{gr['인원']}명</td>"
                f"<td class='num'>{gr['월 한도액']:,}원</td><td class='num'>{gr['한도 이용률(%)']:.1f}%</td>"
                f"<td class='num'>{gr['등급 합계 매출']:,}원</td><td class='num'>{gr['월 제공시간(h)']:.1f}h</td>"
                f"<td class='center'>{gr['한도 상한 적용']}</td></tr>"
            )
        grade_section_html = (
            f"<h3>2. 방문요양 등급별 매출 및 월 한도액 산출표 "
            f"(1회 {home_grade_summary['visit_hours']:.1f}시간/{home_grade_summary['visit_minutes']}분 · 단가 {home_grade_summary['unit_fee']:,}원)</h3>"
            f"<table><thead><tr><th>등급</th><th>인원</th><th>월 한도액</th><th>한도 이용률</th><th>등급 합계 매출</th><th>월 제공시간</th><th>한도 적용</th></tr></thead>"
            f"<tbody>{g_rows}<tr class='total-row'><td class='center'>합계</td><td class='num'>{home_grade_summary['total_n']}명</td>"
            f"<td class='center'>-</td><td class='center'>-</td><td class='num'>{home_grade_summary['total_care_revenue']:,}원</td>"
            f"<td class='num'>{home_grade_summary['total_service_hours']:,.1f}h</td><td class='center'>한도 내 비례조정</td></tr></tbody></table>"
        )
    elif facility_grade_summary and facility_grade_summary.get("rows"):
        sec_staff_no, sec_pnl_no = "3", "4"
        g_rows = ""
        for gr in facility_grade_summary["rows"]:
            g_rows += (
                f"<tr><td class='center'>{gr['등급']}</td><td class='num'>{gr['인원']}명</td>"
                f"<td class='num'>{gr['1일 수가']:,}원</td><td class='center'>{gr['월 이용일수']}일</td>"
                f"<td class='num'>{gr['1인 월 매출']:,}원</td><td class='num'>{gr['등급 합계 매출']:,}원</td></tr>"
            )
        grade_section_html = (
            f"<h3>2. {facility_type} 등급별 매출 산출표</h3>"
            f"<table><thead><tr><th>등급</th><th>인원</th><th>1일 수가</th><th>월 이용일수</th><th>1인 월 매출</th><th>등급 합계 매출</th></tr></thead>"
            f"<tbody>{g_rows}<tr class='total-row'><td class='center'>합계</td><td class='num'>{facility_grade_summary['total_n']}명</td>"
            f"<td class='center'>-</td><td class='center'>{facility_grade_summary['avg_days']}일</td><td class='center'>-</td>"
            f"<td class='num'>{facility_grade_summary['total_care_revenue']:,}원</td></tr></tbody></table>"
        )

    entity_type = str((agency_info or {}).get("entity_type") or "개인사업자 운영")
    owner_box_html = ""
    if entity_type == "사회복지법인·비영리법인 운영":
        owner_box_html = (
            f"<div class='profit-box owner-profit-box' style='margin-top:6px; border-style:dashed;'>"
            f"<div class='profit-label'>💼 시설장 정규 보수 ({html.escape(d_mode)} · 비영리법인 순수익 개인 귀속 불가)</div>"
            f"<div class='profit-val' style='font-size:15px;'>{director_gross_pay:,}원</div></div>"
        )
    elif is_hired_dir:
        owner_box_html = (
            f"<div class='profit-box owner-profit-box' style='margin-top:6px; border-style:dashed;'>"
            f"<div class='profit-label'>👨‍💼 시설장(별도 채용) 월 기본급: {director_gross_pay:,}원 &nbsp;|&nbsp; 기관 순수익(대표자 몫)</div>"
            f"<div class='profit-val' style='font-size:16px;'>{net_profit:,}원</div></div>"
        )
    elif is_owner_paid:
        owner_total = net_profit + director_gross_pay
        owner_box_html = (
            f"<div class='profit-box owner-profit-box' style='margin-top:6px; border-style:dashed;'>"
            f"<div class='profit-label'>👑 대표자 월 총수령액 (기관 순수익 + 대표자 시설장 급여 {director_gross_pay:,}원 · {html.escape(entity_type)})</div>"
            f"<div class='profit-val' style='font-size:16px;'>{owner_total:,}원</div></div>"
        )
    else:
        owner_box_html = (
            f"<div class='profit-box owner-profit-box' style='margin-top:6px; border-style:dashed;'>"
            f"<div class='profit-label'>💼 대표자 본인 무급 겸직 — 시설장 급여 0원 · 기관 순수익 전액 귀속 ({html.escape(entity_type)})</div>"
            f"<div class='profit-val' style='font-size:16px;'>{net_profit:,}원</div></div>"
        )
    accounting_guide_html = _build_entity_accounting_guide_html(
        entity_type, net_profit, director_gross_pay, owner_concurrent, direct_ratio, mandatory_ratio_pct,
        sub_bg=sub_bg, accent=accent, director_mode=d_mode
    )
    scenario_cmp_html = _build_scenario_comparison_html(
        facility_type, current_n, total_revenue, bonus_revenue, total_expense, total_var_cost,
        variable_caregiver_cost, salaries, rates, accent=accent
    )

    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes"><style>
        @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap');
        @page {{ size: A4 portrait; margin: 10mm 12mm 10mm 12mm; }}
        * {{ box-sizing: border-box; }}
        body {{ font-family: 'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif; margin: 0; padding: 12px 14px; background: #E2E8F0; color: #0F172A; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
        .no-print {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; max-width: 210mm; margin: 0 auto 12px auto; padding: 10px 14px; background: linear-gradient(135deg, #0F172A 0%, #162033 100%); border: 1px solid #2A3A54; border-radius: 10px; }}
        .print-meta-chip {{ color: #CBD5E1; font-size: 12px; font-weight: 600; }}
        .print-meta-chip b {{ color: #6EE7B7; }}
        .print-btn {{ background: {accent}; color: #fff; border: none; padding: 9px 20px; font-size: 13.5px; font-weight: bold; border-radius: 7px; cursor: pointer; }}
        .a4-sheet {{ width: 100%; max-width: 210mm; min-height: 277mm; margin: 0 auto; background: #fff; padding: 12mm 12mm; border: 1.5px solid #CBD5E1; border-top: 6px solid {accent}; box-shadow: 0 6px 22px rgba(15,23,42,0.16); border-radius: 4px; display: flex; flex-direction: column; }}
        .report-page-1 {{ width: 100%; }}
        .report-page-2 {{ width: 100%; margin-top: 24px; padding-top: 18px; border-top: 2px dashed #CBD5E1; display: flex; flex-direction: column; justify-content: space-between; }}
        .page2-header {{ border-bottom: 2px solid {accent}; padding-bottom: 8px; margin-bottom: 12px; break-after: avoid; page-break-after: avoid; }}
        .page2-kicker {{ font-size: 9px; font-weight: 700; color: #64748B; letter-spacing: 0.6px; margin-bottom: 3px; }}
        .page2-title {{ font-size: 16px; font-weight: 800; color: {accent}; margin: 0; letter-spacing: -0.3px; }}
        .consult-memo-box {{ height: auto !important; min-height: 110px; margin-top: 12px; padding: 14px 16px; border: 1.2px solid #94A3B8; border-radius: 6px; background: #FFFFFF; box-sizing: border-box; word-break: keep-all; overflow-wrap: break-word; break-inside: avoid !important; page-break-inside: avoid !important; }}
        .cm-box-title {{ font-size: 13px; font-weight: 800; padding-bottom: 6px; border-bottom: 1.5px solid #CBD5E1; margin-bottom: 8px; }}
        .cm-sec-title {{ font-size: 12.2px; font-weight: 800; color: #0F2942; margin: 7px 0 3px 0; }}
        .cm-item {{ font-size: 12.5px; color: #1E293B; line-height: 1.5; margin-bottom: 4px; }}
        .cm-sub {{ font-size: 11.8px; color: #334155; line-height: 1.46; margin: 0 0 2.5px 10px; }}
        .consult-memo-box code {{ background: #F1F5F9; padding: 1px 4px; border-radius: 3px; font-size: 11.5px; color: #0F2942; }}
        .official-footer {{ margin-top: 18px !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
        .doc-header {{ text-align: center; border-bottom: 2.5px solid {accent}; padding: 6px 10px 10px 10px; margin-bottom: 11px; background: {sub_bg}; border-radius: 4px 4px 0 0; break-after: avoid; page-break-after: avoid; }}
        .doc-title {{ font-size: clamp(17px, 1.8vw, 22px); font-weight: 800; color: {accent}; margin: 0; letter-spacing: -0.5px; white-space: nowrap; text-align: center; }}
        .doc-meta {{ display: flex; justify-content: space-between; font-size: 11.5px; color: #334155; font-weight: 600; margin-top: 7px; padding-top: 5px; border-top: 1px solid #CBD5E1; }}
        h1, h2, h3, .section-header {{ break-after: avoid; page-break-after: avoid; }}
        h3 {{ font-size: 13.5px; color: {accent}; margin: 10px 0 5px 0; border-left: 5px solid {accent}; padding: 3px 0 3px 9px; background: {sub_bg}; }}
        table {{ width: 100%; border-collapse: collapse; border: 1.5px solid #334155 !important; font-size: 12px; margin-bottom: 8px; }}
        thead {{ display: table-header-group; }}
        tr, .print-box, .profit-box, .footer-note, .official-footer {{ break-inside: avoid; page-break-inside: avoid; }}
        th, td {{ border: 1px solid #475569 !important; padding: 5px 8px; line-height: 1.36; }}
        th {{ background: {sub_bg}; font-weight: bold; text-align: center; }}
        .num {{ text-align: right; }} .center {{ text-align: center; }} .total-row {{ background: {sub_bg}; font-weight: bold; }}
        .profit-box {{ margin-top: 8px; border: 2px solid {accent}; border-radius: 6px; padding: 8px 14px; display: flex; justify-content: space-between; align-items: center; background: {sub_bg}; }}
        .profit-label {{ font-size: 13.5px; font-weight: bold; }} .profit-val {{ font-size: 18.5px; font-weight: 800; color: {profit_color}; }}
        .footer-note {{ margin-top: 10px; font-size: 10.5px; color: #475569; line-height: 1.5; }}
        .mobile-zoom-hint, .mobile-zoom-bar {{ display: none; }}
        html, body, .a4-preview-wrapper, .a4-sheet, .print-container {{ touch-action: pan-x pan-y pinch-zoom !important; }}
        @media screen and (max-width: 768px) {{
            body {{ padding: 6px !important; }}
            .mobile-zoom-bar {{ display: flex !important; justify-content: center; align-items: center; gap: 6px; position: sticky; top: 0; z-index: 999; background: linear-gradient(135deg, #0F172A 0%, #172033 100%); border: 1px solid rgba(52, 211, 153, 0.4); border-radius: 10px; padding: 6px 8px; margin: 0 auto 6px auto; box-shadow: 0 4px 12px rgba(2,6,23,0.35); }}
            .mobile-zoom-bar .mz-btn {{ flex: 1; background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 7px; padding: 7px 6px; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap; }}
            .mobile-zoom-bar .mz-reset {{ background: #0F3D3E; border-color: #10B981; color: #A7F3D0; }}
            .mobile-zoom-hint {{ display: block !important; background: #0F172A; color: #CBD5E1; border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 11px; font-weight: 600; text-align: center; margin: 0 auto 8px auto; line-height: 1.45; }}
            .a4-preview-wrapper, .a4-sheet, .print-container {{ width: 100% !important; max-width: 100% !important; min-height: auto !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; padding: 14px 12px !important; box-sizing: border-box !important; }}
            .doc-title, h1, h2, h3, th {{ white-space: normal !important; word-break: keep-all !important; overflow-wrap: break-word !important; }}
            .doc-title {{ font-size: 16px !important; line-height: 1.35 !important; letter-spacing: -0.3px !important; }}
            .doc-meta {{ flex-direction: column !important; align-items: flex-start !important; gap: 3px !important; font-size: 11px !important; }}
            table {{ display: block !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; width: 100% !important; font-size: 12px !important; }}
            th, td {{ min-width: 68px; }}
            .profit-box {{ flex-direction: column !important; align-items: flex-start !important; gap: 4px !important; }}
            .consult-memo-box {{ width: 100% !important; max-width: 100% !important; padding: 12px !important; }}
            .cm-item, .cm-sub {{ font-size: 12px !important; line-height: 1.5 !important; }}
        }}
        @media print {{
            html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main, .block-container {{ overflow: visible !important; height: auto !important; max-height: none !important; padding-top: 0 !important; margin-top: 0 !important; }}
            html, body {{ width: 100% !important; background: #fff !important; margin: 0 !important; padding: 0 !important; font-size: 9.5pt !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
            .no-print, .mobile-zoom-hint, .mobile-zoom-bar {{ display: none !important; }}
            .a4-sheet {{ display: block !important; width: 100% !important; max-width: none !important; min-height: auto !important; height: auto !important; padding: 0 !important; margin: 0 !important; border: none !important; border-top: 4px solid {accent} !important; box-shadow: none !important; border-radius: 0 !important; overflow: visible !important; }}
            .report-page-1 {{ width: 100% !important; }}
            .report-page-1 .doc-header {{ padding: 4px 8px 6px 8px !important; margin-bottom: 6px !important; }}
            .report-page-1 .doc-title {{ font-size: 16pt !important; }}
            .report-page-1 .doc-meta {{ font-size: 8.5pt !important; margin-top: 4px !important; padding-top: 4px !important; }}
            .report-page-1 h3 {{ font-size: 9.8pt !important; margin: 6px 0 3px 0 !important; padding: 2px 0 2px 8px !important; }}
            .report-page-1 table {{ font-size: 8.6pt !important; margin-bottom: 5px !important; }}
            .report-page-1 th, .report-page-1 td {{ padding: 3px 6px !important; line-height: 1.26 !important; }}
            .report-page-1 .profit-box {{ padding: 5.5px 12px !important; margin-top: 5px !important; margin-bottom: 4px !important; }}
            .report-page-1 .profit-label {{ font-size: 10pt !important; }}
            .report-page-1 .profit-val {{ font-size: 13pt !important; }}
            .report-page-2 {{
                break-before: page !important;
                page-break-before: always !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: space-between !important;
                min-height: 266mm !important;
                margin-top: 0 !important;
                padding-top: 2mm !important;
                border-top: none !important;
            }}
            .report-page-2 .page2-header {{ padding-bottom: 5px !important; margin-bottom: 7px !important; }}
            .report-page-2 .page2-title {{ font-size: 12.5pt !important; }}
            .consult-memo-box {{ padding: 8px 11px !important; margin-top: 6px !important; min-height: auto !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
            .cm-box-title {{ font-size: 9.4pt !important; padding-bottom: 3px !important; margin-bottom: 4px !important; }}
            .cm-sec-title {{ font-size: 8.9pt !important; margin: 4px 0 1.5px 0 !important; }}
            .cm-item {{ font-size: 8.4pt !important; line-height: 1.36 !important; margin-bottom: 2px !important; }}
            .cm-sub {{ font-size: 8.0pt !important; line-height: 1.32 !important; margin: 0 0 1.5px 8px !important; }}
            .consult-memo-box code {{ font-size: 7.9pt !important; }}
            .page2-bottom {{ margin-top: auto !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
            .page2-bottom .official-footer {{ margin-top: 6px !important; }}
        }}
    </style></head><body>
        {A4_MOBILE_ZOOM_BAR_HTML}
        <div class="no-print"><span class="print-meta-chip"><span style="color:#F5D08A;">✦</span> <b>1페이지 핵심 수지분석(대표자 월 수령액 포함) · 2페이지 회계 가이드 및 공식 하단 서명</b> 자동 구성</span><button class="print-btn" onclick="window.print()">A4 공식 문서 즉시 인쇄 (관공서·보관용)</button></div>
        <div class="a4-preview-wrapper"><div class="a4-zoom-stage"><div class="a4-sheet">
            <div class="report-page-1">
                <div class="doc-header"><h1 class="doc-title">{facility_name} 월간 수지분석 리포트</h1><div class="doc-meta"><span>적용기준: 2026년 장기요양급여 고시</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>작성일: {today_str}</span></div></div>
                <h3>1. 기관 개요 및 운영 기준</h3>
                <table><tr><th style="width:20%;">기관 유형</th><td class="center" style="width:30%;">{facility_type}</td><th style="width:20%;">기준 수급자(현원)</th><td class="center" style="width:30%;"><strong>{current_n}명</strong> (월 평균 {avg_days}일)</td></tr>
                <tr><th>손익분기점 (BEP)</th><td class="center"><strong>{bep_disp_txt}</strong></td><th>인건비 비중</th><td class="center"><strong>{labor_ratio:.1f}%</strong> (직접인건비 {direct_ratio:.1f}%)</td></tr>{roi_row_html}</table>
                {grade_section_html}
                <h3>{sec_staff_no}. 종사자 배치 및 인건비 산출표</h3>
                <table><thead><tr><th>직종</th><th>법정 최소</th><th>실제 배치</th><th>충족 여부</th><th>월 예상 인건비</th></tr></thead>
                <tbody>{staff_rows}<tr class="total-row"><td colspan="4" class="center">종사자 총 인건비 합계 (상근 근로자 · 촉탁의사 제외)</td><td class="num">{display_labor_total:,}원</td></tr></tbody></table>
                <div style="font-size:9.5px; color:#475569; margin:-3px 0 6px 2px;">{staff_basis_note}</div>
                <h3>{sec_pnl_no}. 월간 예상 손익계산서 (P&amp;L)</h3>
                <table><thead><tr><th style="width:18%;">구분</th><th style="width:42%;">세부 항목</th><th style="width:25%;">금액 (원)</th><th style="width:15%;">비중 (%)</th></tr></thead><tbody>
                    <tr><td rowspan="4" class="center"><strong>매출</strong></td><td>장기요양 급여매출</td><td class="num">{total_care_revenue:,}</td><td class="num">{(total_care_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr><td>비급여 매출</td><td class="num">{non_covered_revenue:,}</td><td class="num">{(non_covered_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr><td>인력 추가배치 가산금</td><td class="num">+{bonus_revenue:,}</td><td class="num">{(bonus_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr><td>인력 미달 감산액</td><td class="num">-{penalty_amount:,}</td><td class="num">-{(penalty_amount/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr class="total-row"><td colspan="2" class="center">월 총매출 합계 (A)</td><td class="num">{total_revenue:,}</td><td class="num">100.0%</td></tr>
                    <tr><td rowspan="5" class="center"><strong>지출</strong></td><td>종사자 총 인건비 (4대보험·퇴직금 포함)</td><td class="num">{total_labor_cost:,}</td><td class="num">{(total_labor_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>{html.escape(rent_row_lbl)}</td><td class="num">{fixed_rent:,}</td><td class="num">{(fixed_rent/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>공과금·세탁외주·차량 유지비</td><td class="num">{fixed_util:,}</td><td class="num">{(fixed_util/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>촉탁의사·배상보험·법정점검비</td><td class="num">{doc_safety_cost:,}</td><td class="num">{(doc_safety_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>변동운영비 (식자재·기저귀·소모품)</td><td class="num">{total_var_cost:,}</td><td class="num">{(total_var_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr class="total-row"><td colspan="2" class="center">월 총지출 합계 (B)</td><td class="num">{total_expense:,}</td><td class="num">100.0%</td></tr>
                </tbody></table>
                <div class="profit-box"><div class="profit-label">월 예상 순수익 (A - B)</div><div class="profit-val">{net_profit:,}원 <span style="font-size:13px;">(수익률 {profit_rate:.1f}%)</span></div></div>
                {owner_box_html}
            </div>
            <div class="report-page-2">
                <div class="page2-top">
                    <div class="page2-header">
                        <div class="page2-kicker">CARE INSIGHT CONSULTING · 수지분석 부속서류</div>
                        <h2 class="page2-title">{facility_name} — 대표자 수익 회계처리 가이드 및 컨설팅 확인서</h2>
                    </div>
                    {accounting_guide_html}
                    {scenario_cmp_html}
                    {_build_consult_memo_html(
                        facility_type, current_n, total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
                        fixed_rent, fixed_util, total_var_cost, actual_staff, salaries, rates,
                        total_labor_cost, labor_ratio, direct_labor_cost, direct_ratio, mandatory_ratio_pct,
                        net_profit, owner_concurrent, director_gross_pay, custom_memo=custom_memo, accent=accent,
                        avg_days=avg_days, facility_grade_summary=facility_grade_summary, home_grade_summary=home_grade_summary,
                        doctor_contract_cost=doctor_contract_cost, fixed_safety_cost=fixed_safety_cost, variable_caregiver_cost=variable_caregiver_cost,
                        property_info=property_info, director_mode=d_mode
                    )}
                    <div class="footer-note">※ 본 리포트는 입력된 수급자 현원 및 2026년 기준정보를 바탕으로 산출된 결과입니다.</div>
                </div>
                <div class="page2-bottom">
                    {build_official_footer_html(agency_info, override_name=facility_name)}
                </div>
            </div>
        </div></div></div>{A4_MOBILE_ZOOM_SCRIPT}</body></html>"""

BASIC_LAWS = ["노인장기요양보험법", "노인장기요양보험법 시행규칙", "노인복지법", "노인복지법 시행규칙", "사회복지사업법"]
COMMON_LAWS = ["근로기준법", "건축법", "소방시설 설치 및 관리에 관한 법률", "식품위생법"]
COMMON_PREC_KEYWORDS = ["장기요양 환수", "현지조사 업무정지", "인력배치기준 위반", "요양보호사 퇴직금"]
LAW_API_BASE = "https://www.law.go.kr/DRF"

def get_law_oc():
    try:
        value = str(st.secrets.get("LAW_API_OC", "sdgpks21")).strip()
    except Exception:
        value = ""
    return value or "sdgpks21"

def _aslist(value):
    if value is None or value == "":
        return []
    return value if isinstance(value, list) else [value]

def clean_html_text(value):
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()

def _collect_texts(value, out):
    if isinstance(value, str):
        cleaned = clean_html_text(value)
        if cleaned:
            out.append(cleaned)
    elif isinstance(value, list):
        for v in value:
            _collect_texts(v, out)
    elif isinstance(value, dict):
        for key in ("조문내용", "항내용", "호내용", "목내용"):
            if key in value:
                _collect_texts(value[key], out)
        for key in ("항", "호", "목"):
            if key in value:
                _collect_texts(value[key], out)

def article_to_text(article):
    lines = []
    _collect_texts(article, lines)
    return "\n\n".join(lines)

def fmt_ymd(value):
    s = str(value or "").replace(".", "").replace("-", "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 else str(value or "-")

@st.cache_data(ttl=86400, show_spinner=False)
def law_api_request(endpoint, params_items):
    params = dict(params_items)
    params["OC"] = get_law_oc()
    params["type"] = "JSON"
    resp = requests.get(f"{LAW_API_BASE}/{endpoint}", params=params, timeout=6)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, dict) and "result" in data and len(data) <= 3 and not any(
        k in data for k in ("LawSearch", "PrecSearch", "AdmRulSearch", "법령", "PrecService", "AdmRulService")
    ):
        raise RuntimeError(str(data.get("result")) + " " + str(data.get("msg", "")))
    return data

def search_laws(query, search_scope="1", display="20"):
    data = law_api_request(
        "lawSearch.do",
        (("target", "law"), ("query", query), ("search", str(search_scope)), ("display", str(display))),
    )
    return _aslist(data.get("LawSearch", {}).get("law"))

def search_admruls(query, search_scope="2", display="20"):
    data = law_api_request(
        "lawSearch.do",
        (("target", "admrul"), ("query", query), ("search", str(search_scope)), ("display", str(display))),
    )
    return _aslist(data.get("AdmRulSearch", {}).get("admrul"))

def get_law_detail(mst):
    data = law_api_request("lawService.do", (("target", "law"), ("MST", str(mst))))
    return data.get("법령", {})

def get_admrul_detail(admrul_id):
    data = law_api_request("lawService.do", (("target", "admrul"), ("ID", str(admrul_id))))
    return data.get("AdmRulService", {})

CARE_PRIORITY_TITLE_KWS = [
    "노인장기요양", "장기요양급여", "장기요양", "사회복지", "재무·회계", "재무회계",
    "노인복지", "근로기준", "퇴직급여", "고용보험", "국민건강보험",
]
CARE_UNRELATED_DEPTS = [
    "국방부", "방위사업청", "해양수산부", "농림축산식품부", "산림청", "기상청",
    "원자력안전위원회", "우주항공청", "관세청", "조달청", "병무청",
]

CANONICAL_BASE_LAWS = {
    "헌법": "대한민국헌법",
    "민법": "민법",
    "형법": "형법",
    "상법": "상법",
    "근로기준법": "근로기준법",
    "노인복지법": "노인복지법",
    "사회복지사업법": "사회복지사업법",
    "노인장기요양보험법": "노인장기요양보험법",
    "국민건강보험법": "국민건강보험법",
    "근로자퇴직급여보장법": "근로자퇴직급여보장법",
}

NOISE_STATUTE_TITLE_KWS = (
    "건설기술", "건설폐기물", "건축사법", "가맹사업", "방위사업", "해양", "철도", "항공", "선박",
    "군사", "광업", "수산", "평창", "엑스포", "항만", "어업", "공공주택",
)
LEASE_CIVIL_TITLE_KWS = ("주택임대차보호법", "상가건물 임대차보호법", "민법")

def _score_law_record(title, dept, query, status_str="", law_type_name="", from_body_search=False):
    score = 0
    t = str(title or "").strip()
    d = str(dept or "").strip()
    q = str(query or "").strip()
    st_s = str(status_str or "").strip()
    lt = str(law_type_name or "").strip()

    if "폐지" in st_s:
        return -999
    if "연혁" in st_s and "현행" not in st_s:
        score -= 120

    q_norm = re.sub(r"\s+", "", q)
    t_norm = re.sub(r"\s+", "", t)
    canonical_target = CANONICAL_BASE_LAWS.get(q_norm)

    # 본문검색(search=2) 폴백 시 검색어와 무관한 건설·가맹·해양·군사 등 노이즈 법령 차단
    if from_body_search and any(nk in t_norm for nk in NOISE_STATUTE_TITLE_KWS) and not any(nk in q_norm for nk in NOISE_STATUTE_TITLE_KWS):
        return -999

    # 1. 기본법·정확 일치 / 접두 일치 최상단 고정 가중치
    if q_norm and (t_norm == q_norm or (canonical_target and t_norm == canonical_target)):
        score += 1500
    elif q_norm and t_norm.startswith(q_norm):
        score += 900
    elif q and q in t:
        score += 240

    # 임대차·계약갱신 관련 개념 검색 시 핵심 임대차법 우선 가중치
    if any(lk in q_norm for lk in ("계약갱신", "임대차", "보증금", "전세", "월세", "대항력", "우선변제")):
        if any(bt.replace(" ", "") in t_norm for bt in LEASE_CIVIL_TITLE_KWS):
            score += 420

    # 2. 법률/헌법 > 시행령/시행규칙 > 내부규칙
    if lt in ("헌법", "법률"):
        score += 180
    elif lt in ("대통령령", "총리령", "부령"):
        score += 40

    if "보건복지부" in d:
        score += 70
    elif "고용노동부" in d:
        score += 50
    elif any(u in d for u in CARE_UNRELATED_DEPTS):
        score -= 40

    kw_hits = sum(1 for kw in CARE_PRIORITY_TITLE_KWS if kw in t)
    if kw_hits > 0:
        score += 45 + (kw_hits - 1) * 15
    return score

@st.cache_data(ttl=86400, show_spinner=False)
def search_laws_and_rules_ranked(query):
    """법령(target=law) + 행정규칙·고시(target=admrul)를 통합 조회 후 기본법·관련도 우선 정렬."""
    q = str(query or "").strip()
    if not q:
        return []
    merged = []
    seen = set()

    def _add_law(r, from_body_search=False):
        mst = str(r.get("법령일련번호", "")).strip()
        title = str(r.get("법령명한글", "")).strip()
        if not mst or not title or ("law", mst) in seen:
            return
        dept = str(r.get("소관부처명", "")).strip()
        status_s = str(r.get("현행연혁코드", "") or r.get("현행연혁구분", "")).strip()
        ltype = str(r.get("법령구분명", "법령")).strip() or "법령"
        sc = _score_law_record(title, dept, q, status_s, law_type_name=ltype, from_body_search=from_body_search)
        if sc <= -500:
            return
        seen.add(("law", mst))
        merged.append({
            "kind": "law",
            "badge": "법령",
            "id": mst,
            "title": title,
            "dept": dept or "-",
            "ef_date": fmt_ymd(r.get("시행일자")),
            "type_name": ltype,
            "score": sc,
        })

    def _add_admrul(r, from_body_search=False):
        aid = str(r.get("행정규칙일련번호", "") or r.get("행정규칙ID", "")).strip()
        title = str(r.get("행정규칙명", "")).strip()
        if not aid or not title or ("admrul", aid) in seen:
            return
        dept = str(r.get("소관부처명", "")).strip()
        status_s = str(r.get("현행연혁구분", "")).strip()
        sc = _score_law_record(title, dept, q, status_s, from_body_search=from_body_search)
        if sc <= -500:
            return
        seen.add(("admrul", aid))
        merged.append({
            "kind": "admrul",
            "badge": str(r.get("행정규칙종류", "고시·규칙")).strip() or "고시·규칙",
            "id": aid,
            "title": title,
            "dept": dept or "-",
            "ef_date": fmt_ymd(r.get("시행일자") or r.get("발령일자")),
            "type_name": str(r.get("행정규칙종류", "행정규칙")).strip() or "행정규칙",
            "score": sc,
        })

    # 1) 법령명 중심 검색(search=1) 우선 실행 -> 본문에 단어만 스친 무관 법령 원천 차단
    title_hits_cnt = 0
    try:
        for r in search_laws(q, search_scope="1", display="20"):
            before = len(merged)
            _add_law(r, from_body_search=False)
            if len(merged) > before:
                title_hits_cnt += 1
    except Exception:
        pass
    try:
        for r in search_admruls(q, search_scope="1", display="20"):
            before = len(merged)
            _add_admrul(r, from_body_search=False)
            if len(merged) > before:
                title_hits_cnt += 1
    except Exception:
        pass

    # 2) 명칭 검색 결과가 0건인 개념 키워드(예: 계약갱신, 인건비 지출비율 등)에 한해 본문검색(search=2) 보강
    if title_hits_cnt == 0:
        q_compact = re.sub(r"\s+", "", q)
        if any(lk in q_compact for lk in ("계약갱신", "임대차", "보증금", "전세", "월세", "대항력", "우선변제")):
            for core_lease_q in ("주택임대차보호법", "상가건물 임대차보호법"):
                try:
                    for r in search_laws(core_lease_q, search_scope="1", display="5"):
                        _add_law(r, from_body_search=False)
                except Exception:
                    pass
        try:
            for r in search_laws(q, search_scope="2", display="20"):
                _add_law(r, from_body_search=True)
        except Exception:
            pass
        try:
            for r in search_admruls(q, search_scope="2", display="15"):
                _add_admrul(r, from_body_search=True)
        except Exception:
            pass

    merged.sort(key=lambda x: (-x["score"], len(x["title"]), x["title"]))
    return merged[:20]

def _flatten_raw_annex_content(val):
    """별표내용 원본(HTML 태그 및 괘선·공백 포함)을 손실 없이 문자열로 합침."""
    if val is None:
        return ""
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        parts = [_flatten_raw_annex_content(x) for x in val]
        return "\n".join(p for p in parts if p is not None and p != "")
    if isinstance(val, dict):
        parts = [_flatten_raw_annex_content(v) for v in val.values()]
        return "\n".join(p for p in parts if p)
    return str(val)

def _abs_law_url(u):
    s = str(u or "").strip()
    if not s:
        return ""
    if s.startswith("/"):
        return "https://www.law.go.kr" + s
    return s

def _extract_annex_list(detail, kind="law"):
    """lawService.do 응답에서 별표단위(원본 별표내용 + 공식 PDF/HWP/이미지 첨부파일) 추출."""
    raw = []
    b = detail.get("별표")
    if isinstance(b, dict):
        raw = _aslist(b.get("별표단위"))
    elif isinstance(b, list):
        raw = b
    out = []
    for a in raw:
        if not isinstance(a, dict):
            continue
        no = str(a.get("별표번호", "")).strip()
        kind_lbl = str(a.get("별표구분", "별표")).strip() or "별표"
        title = clean_html_text(a.get("별표제목") or "")
        raw_body = _flatten_raw_annex_content(a.get("별표내용")).strip("\n")
        pdf_link = _abs_law_url(a.get("별표서식PDF파일링크"))
        hwp_link = _abs_law_url(a.get("별표서식파일링크"))
        img_link = _abs_law_url(a.get("별표서식이미지파일링크"))
        pdf_name = str(a.get("별표PDF파일명") or "").strip()
        hwp_name = str(a.get("별표HWP파일명") or "").strip()
        img_name = str(a.get("별표이미지파일명") or "").strip()
        out.append({
            "label": f"[{kind_lbl} {no}] {title}".strip() if no else (title or kind_lbl),
            "raw_body": raw_body,
            "pdf_link": pdf_link,
            "hwp_link": hwp_link,
            "img_link": img_link,
            "pdf_name": pdf_name,
            "hwp_name": hwp_name,
            "img_name": img_name,
        })
    return out

def _is_box_border_line(line):
    s = line.strip()
    if not s:
        return False
    return bool(re.fullmatch(r"[\s┌┐└┘├┤┬┴┼─━═┃│┏┓┗┛┣┫┳┻╋+\-=]+", s))

def _merge_cell_text(prev_txt, frag_txt):
    p = prev_txt.strip()
    f = frag_txt.strip()
    if not f:
        return p
    if not p:
        return f
    # 1~3글자 한글 파편(입, 출, 등 등)이 잘려 내려온 경우 자연스럽게 붙임
    if len(f) <= 3 and re.fullmatch(r"[가-힣0-9·()]+", f) and re.search(r"[가-힣]$", p):
        return p + f
    return p + " " + f

def _parse_box_table_to_html(lines):
    """괘선 문자(┌─┬─┐, │) 기반 텍스트 표를 깔끔한 HTML <table>로 복원.
    규칙적인 표로 판별되지 않으면 None을 반환하여 <pre> 고정폭 fallback으로 넘김."""
    parsed_rows = []
    for ln in lines:
        if _is_box_border_line(ln):
            continue
        if "│" in ln or "┃" in ln:
            norm = ln.replace("┃", "│").strip()
            if norm.startswith("│"):
                norm = norm[1:]
            if norm.endswith("│"):
                norm = norm[:-1]
            cells = [c.strip() for c in norm.split("│")]
            if len(cells) >= 2:
                parsed_rows.append(cells)

    if len(parsed_rows) < 2:
        return None
    # 열 개수가 들쭉날쭉한 복잡한 서식(결재란·혼합 양식)은 고정폭 <pre>가 훨씬 정확함
    col_counts = [len(r) for r in parsed_rows]
    dominant_cols = max(set(col_counts), key=col_counts.count)
    if dominant_cols < 2 or dominant_cols > 8:
        return None
    consistent_ratio = sum(1 for c in col_counts if c == dominant_cols) / len(col_counts)
    if consistent_ratio < 0.75:
        return None

    # 파편 행(continuation row) 자동 병합
    merged_rows = []
    for row in parsed_rows:
        if len(row) != dominant_cols:
            if len(row) < dominant_cols:
                row = row + [""] * (dominant_cols - len(row))
            else:
                row = row[:dominant_cols - 1] + [" ".join(row[dominant_cols - 1:])]
        if merged_rows:
            non_empty = [c for c in row if c]
            has_empty_cell = any(c == "" for c in row)
            short_frags = non_empty and all(len(c) <= 4 for c in non_empty)
            if has_empty_cell or short_frags:
                prev = merged_rows[-1]
                merged_rows[-1] = [_merge_cell_text(prev[i], row[i]) for i in range(dominant_cols)]
                continue
        merged_rows.append(row)

    if not merged_rows:
        return None
    header = merged_rows[0]
    body = merged_rows[1:]
    ths = "".join(
        f"<th style='background:#1e293b; color:#f8fafc; border:1px solid #334155; padding:7px 9px; text-align:center; font-weight:700;'>{html.escape(c)}</th>"
        for c in header
    )
    trs = ""
    for r in body:
        tds = "".join(
            f"<td style='background:#0f172a; color:#e2e8f0; border:1px solid #334155; padding:6px 9px; line-height:1.5; vertical-align:top;'>{html.escape(c)}</td>"
            for c in r
        )
        trs += f"<tr>{tds}</tr>"
    return (
        "<div style='overflow-x:auto; margin:6px 0;'>"
        "<table style='width:100%; border-collapse:collapse; font-size:12.6px; border:1px solid #334155;'>"
        f"<thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table></div>"
    )

def render_annex_content(raw_text):
    """별표내용 3단계 스마트 렌더러:
    1단계: 원본 HTML <table> 포함 시 태그 보존 렌더링
    2단계: 괘선(┌┬│├└─) 텍스트 표 -> 파편 행 병합 후 HTML <table> 복원
    3단계: 복잡한 서식/결재란 양식 -> 고정폭 <pre> 블록으로 어긋남 방지"""
    txt = str(raw_text or "").strip("\n")
    if not txt.strip():
        st.caption("※ 본문 텍스트 없이 이미지/PDF 서식으로만 제공되는 별표입니다. 상단 [공식 별표 PDF/원문 열기] 버튼을 이용해 주세요.")
        return

    # 1단계: HTML 태그(<table> 등) 포함 시 태그를 제거하지 않고 스타일링된 표로 직접 출력
    if re.search(r"<(table|tr|td|th|div|p)\b", txt, flags=re.I):
        styled = (
            "<style>"
            ".annex-raw-html table { width:100%; border-collapse:collapse; font-size:12.6px; color:#e2e8f0; background:#0f172a; margin:8px 0; }"
            ".annex-raw-html th, .annex-raw-html td { border:1px solid #334155; padding:6px 9px; line-height:1.45; vertical-align:middle; }"
            ".annex-raw-html th { background:#1e293b; color:#f8fafc; font-weight:700; text-align:center; }"
            "</style>"
            f"<div class='annex-raw-html' style='overflow-x:auto; padding:10px; background:#0f172a; border:1px solid #334155; border-radius:10px;'>{txt}</div>"
        )
        st.markdown(styled, unsafe_allow_html=True)
        return

    # 2단계: 괘선 문자 기반 텍스트 표 감지 및 HTML <table> 복원
    lines = txt.splitlines()
    has_box = any(ch in txt for ch in ("┌", "┬", "│", "├", "└", "┃"))
    if has_box:
        table_html = _parse_box_table_to_html(lines)
        if table_html:
            # 표 앞/뒤의 일반 안내 문구 추출
            prose_top = []
            prose_bot = []
            seen_tbl = False
            for ln in lines:
                is_tbl_ln = _is_box_border_line(ln) or ("│" in ln) or ("┃" in ln)
                if is_tbl_ln:
                    seen_tbl = True
                elif ln.strip():
                    (prose_bot if seen_tbl else prose_top).append(ln.strip())
            if prose_top:
                st.markdown("<div style='font-size:13px; color:#cbd5e1; margin-bottom:6px;'>" + "<br>".join(html.escape(p) for p in prose_top[:4]) + "</div>", unsafe_allow_html=True)
            st.markdown(table_html, unsafe_allow_html=True)
            if prose_bot:
                st.markdown("<div style='font-size:12px; color:#94a3b8; margin-top:6px;'>" + "<br>".join(html.escape(p) for p in prose_bot[:6]) + "</div>", unsafe_allow_html=True)
            return

    # 3단계: 복잡한 서식·결재란·비정형 텍스트 -> 고정폭 <pre> 블록으로 괘선 유지 출력
    st.markdown(
        "<pre style=\"font-family: 'NanumGothicCoding', 'D2Coding', 'Consolas', monospace; "
        "white-space: pre; overflow-x: auto; background: #0f172a; color: #e2e8f0; "
        "padding: 16px; border-radius: 10px; border: 1px solid #334155; "
        "line-height: 1.45; font-size: 13px; margin: 6px 0;\">"
        f"{html.escape(txt[:12000])}</pre>",
        unsafe_allow_html=True,
    )

def _render_annex_accordion_list(annexes, fallback_law_url, in_expander=False, key_prefix="ax"):
    if not annexes:
        st.info("이 법령·고시에는 별도 추출된 별표·서식이 없거나, 국가법령정보센터 원문 링크에서 첨부파일로 제공됩니다.")
        return

    def _render_single_annex_body(ax):
        has_official_file = any([ax["pdf_link"], ax["hwp_link"], ax["img_link"], ax["pdf_name"], ax["hwp_name"], ax["img_name"]])
        if has_official_file:
            primary_url = ax["pdf_link"] or ax["img_link"] or ax["hwp_link"] or fallback_law_url
            if ax["hwp_link"] and ax["hwp_link"] != primary_url:
                lc1, lc2 = st.columns(2)
                with lc1:
                    st.link_button("📄 공식 별표 PDF/원문 열기", primary_url, use_container_width=True)
                with lc2:
                    st.link_button("📎 공식 서식 HWP 다운로드", ax["hwp_link"], use_container_width=True)
            else:
                st.link_button("📄 공식 별표 PDF/원문 열기", primary_url)
        render_annex_content(ax["raw_body"])

    if in_expander:
        shown = annexes[:20]
        if len(shown) > 1:
            ax_labels = [f"{i + 1}. {ax['label']}" for i, ax in enumerate(shown)]
            picked_ax_lbl = st.selectbox(
                f"확인할 별표·서식 선택 (총 {len(shown)}건)",
                ax_labels,
                key=f"{key_prefix}_inexp_ax_sb",
            )
            picked_ax = shown[ax_labels.index(picked_ax_lbl)]
        else:
            picked_ax = shown[0]
        with st.container(border=True):
            st.markdown(f"**📊 {html.escape(picked_ax['label'])}**")
            _render_single_annex_body(picked_ax)
        return

    for idx_x, ax in enumerate(annexes[:20]):
        with st.expander(ax["label"], expanded=(idx_x == 0)):
            _render_single_annex_body(ax)

def _render_article_accordion_html(title_text, body_text, opened=False):
    open_attr = " open" if opened else ""
    body_html = html.escape(body_text).replace("\n", "<br>")
    st.markdown(
        f"""
        <details{open_attr} style="margin:6px 0; background:#0f172a; border:1px solid #334155; border-radius:9px; padding:8px 12px;">
            <summary style="cursor:pointer; font-weight:700; color:#e2e8f0; font-size:13.5px; list-style:none;">▸ {html.escape(title_text)}</summary>
            <div style="margin-top:8px; padding-top:8px; border-top:1px solid rgba(148,163,184,0.2); color:#cbd5e1; font-size:13px; line-height:1.65;">{body_html}</div>
        </details>
        """,
        unsafe_allow_html=True,
    )

def _render_law_detail_panel(item, highlight_kw="", close_key=None, on_close_callback=None, in_expander=False):
    kind = item["kind"]
    oc = get_law_oc()
    kws = [k.strip() for k in re.split(r"[|,\s]+", str(highlight_kw or "")) if len(k.strip()) >= 2]
    key_prefix = close_key or f"lawdet_{item.get('id', 'x')}"

    def _render_header_with_close(header_html):
        if close_key:
            hc1, hc2 = st.columns([0.78, 0.22], vertical_alignment="center")
            with hc1:
                st.markdown(header_html, unsafe_allow_html=True)
            with hc2:
                if st.button("↩️ 닫기 · 원래 메뉴로", key=close_key, use_container_width=True):
                    if on_close_callback:
                        on_close_callback()
                    st.rerun()
        else:
            st.markdown(header_html, unsafe_allow_html=True)

    if kind == "law":
        html_link = f"{LAW_API_BASE}/lawService.do?OC={oc}&target=law&MST={item['id']}&type=HTML"
        try:
            detail = get_law_detail(item["id"])
            basic = detail.get("기본정보", {})
            articles = [a for a in _aslist(detail.get("조문", {}).get("조문단위")) if a.get("조문여부") == "조문"]
            annexes = _extract_annex_list(detail, kind="law")
            matched = []
            for a in articles:
                txt = article_to_text(a)
                if not kws or any(k in txt for k in kws):
                    matched.append((a, txt))
            if not matched and articles:
                matched = [(a, article_to_text(a)) for a in articles[:8]]

            header_html = f"""
                <div class="bonus-bar bonus-none" style="margin:8px 0; padding:10px 14px;">
                    <div style="font-size:15px; font-weight:800; color:#F8FAFC;">📜 {html.escape(item['title'])}</div>
                    <div style="font-size:12px; color:#94A3B8; margin-top:3px;">소관부처: {html.escape(item['dept'])} · 시행일: {fmt_ymd(basic.get('시행일자') or item['ef_date'])} · 조문 {len(articles)}건 · 별표·서식 {len(annexes)}건</div>
                </div>
            """
            _render_header_with_close(header_html)
            st.link_button("🔗 국가법령정보센터 원문 전체 보기", html_link)
            vtab1, vtab2 = st.tabs([f"📜 본문 조문 ({min(len(matched), 12)}건)", f"📊 별표·서식 원문 보기 ({len(annexes)}건)"])
            with vtab1:
                for idx_a, (a, txt) in enumerate(matched[:12]):
                    art_no = a.get("조문번호", "")
                    art_title = a.get("조문제목") or ""
                    header_lbl = f"제{art_no}조 {art_title}".strip()
                    if in_expander:
                        _render_article_accordion_html(header_lbl, txt, opened=(idx_a < 2))
                    else:
                        with st.expander(header_lbl, expanded=(idx_a < 2)):
                            st.markdown(txt.replace("\n", "  \n"))
            with vtab2:
                _render_annex_accordion_list(annexes, html_link, in_expander=in_expander, key_prefix=key_prefix)
        except Exception as e:
            if close_key:
                ec1, ec2 = st.columns([0.78, 0.22], vertical_alignment="center")
                with ec2:
                    if st.button("↩️ 닫기 · 원래 메뉴로", key=f"{close_key}_err", use_container_width=True):
                        if on_close_callback:
                            on_close_callback()
                        st.rerun()
            law_error_box(e, html_link)
    else:
        html_link = f"{LAW_API_BASE}/lawService.do?OC={oc}&target=admrul&ID={item['id']}&type=HTML"
        try:
            detail = get_admrul_detail(item["id"])
            basic = detail.get("행정규칙기본정보", {})
            raw_articles = _aslist(detail.get("조문내용"))
            parsed_blocks = [clean_html_text(x) for x in raw_articles if clean_html_text(x)]
            matched_blocks = [b for b in parsed_blocks if (not kws or any(k in b for k in kws))]
            if not matched_blocks:
                matched_blocks = parsed_blocks[:10]
            annexes = _extract_annex_list(detail, kind="admrul")

            header_html = f"""
                <div class="bonus-bar bonus-none" style="margin:8px 0; padding:10px 14px;">
                    <div style="font-size:15px; font-weight:800; color:#6EE7B7;">📑 [{html.escape(item['badge'])}] {html.escape(item['title'])}</div>
                    <div style="font-size:12px; color:#94A3B8; margin-top:3px;">소관부처: {html.escape(item['dept'])} · 시행일: {fmt_ymd(basic.get('시행일자') or item['ef_date'])} · 조문 {len(matched_blocks)}건 · 별표·서식 {len(annexes)}건</div>
                </div>
            """
            _render_header_with_close(header_html)
            st.link_button("🔗 국가법령정보센터 고시·규칙 원문 전체 보기", html_link)
            vtab1, vtab2 = st.tabs([f"📜 고시 본문 ({min(len(matched_blocks), 12)}건)", f"📊 별표·서식 원문 보기 ({len(annexes)}건)"])
            with vtab1:
                for idx_b, blk in enumerate(matched_blocks[:12]):
                    first_line = blk.splitlines()[0][:58] if blk.splitlines() else f"조문 {idx_b + 1}"
                    if in_expander:
                        _render_article_accordion_html(first_line, blk, opened=(idx_b < 2))
                    else:
                        with st.expander(first_line, expanded=(idx_b < 2)):
                            st.markdown(blk.replace("\n", "  \n"))
            with vtab2:
                _render_annex_accordion_list(annexes, html_link, in_expander=in_expander, key_prefix=key_prefix)
        except Exception as e:
            if close_key:
                ec1, ec2 = st.columns([0.78, 0.22], vertical_alignment="center")
                with ec2:
                    if st.button("↩️ 닫기 · 원래 메뉴로", key=f"{close_key}_err", use_container_width=True):
                        if on_close_callback:
                            on_close_callback()
                        st.rerun()
            law_error_box(e, html_link)

ESSENTIAL_CARE_LAWS = [
    ("01 · 사회복지법인·시설 재무·회계 규칙", "law", "사회복지법인 및 사회복지시설 재무·회계 규칙", "예산|결산|세입|세출|전출"),
    ("02 · 장기요양급여 제공기준·산정방법 고시", "admrul", "장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시", "제11조의2|인건비|지출비율"),
    ("03 · 노인장기요양보험법 · 시행령 · 시행규칙", "law", "노인장기요양보험법", "재무|회계|지정취소|업무정지|부당"),
    ("04 · 사회복지사업법 · 시행규칙", "law", "사회복지사업법", "운영|지도|감독|회계|운영위원회"),
    ("05 · 노인복지법 · 시행규칙", "law", "노인복지법", "설치|인력|배치|기준"),
    ("06 · 근로기준법 · 근로자퇴직급여 보장법", "law", "근로기준법", "연차|임금명세서|근로계약|퇴직"),
]

ESSENTIAL_ANNEXES_8 = [
    {
        "btn": "① [별표 7] 세입예산과목",
        "title": "[별표 7] 사회복지시설 세입예산과목 구분표",
        "basis": "사회복지법인 및 사회복지시설 재무·회계 규칙 [별표 7]",
        "law_url": "https://www.law.go.kr/법령/사회복지법인및사회복지시설재무·회계규칙",
        "headers": ["관", "항", "목", "노인요양기관 실무 적용 내역"],
        "rows": [
            ["01 입소자부담금수입", "110 장기요양급여수입", "111 공단부담금수입", "국민건강보험공단 청구·입금 급여비용 (80~100%)"],
            ["01 입소자부담금수입", "110 장기요양급여수입", "112 본인부담금수입", "수급자 법정 본인부담금 (일반 20%/15%, 감경 9%/6%)"],
            ["01 입소자부담금수입", "120 비급여수입", "121 식재료비·간식비", "급식 목적 전용 불가(100% 식자재·간식 구매에만 집행)"],
            ["01 입소자부담금수입", "120 비급여수입", "122 상급침실료 등", "상급침실 이용료·이미용비 등 실비 수납"],
            ["02 보조금수입", "210 국고·시도·시군구보조금", "211 운영비·처우개선비", "지자체 종사자 수당·기능보강 보조금"],
            ["03 후원금수입", "310 지정·비지정후원금", "311 후원금수입", "전용 후원금 계좌 관리 및 연 1회 수입·사용결과 보고"],
            ["04 전입금·이월금", "410 전입금 / 이월금", "411 대표자전입금·이월금", "초기 운영자금 전입 및 전년도 순세계잉여금 이월"],
        ],
        "note": "※ 비급여 식재료비·간식비는 타 과목(인건비·임대료·기타전출금)으로 전용이 엄격히 금지됩니다.",
    },
    {
        "btn": "② [별표 8] 세출예산과목",
        "title": "[별표 8] 사회복지시설 세출예산과목 구분표",
        "basis": "사회복지법인 및 사회복지시설 재무·회계 규칙 [별표 8]",
        "law_url": "https://www.law.go.kr/법령/사회복지법인및사회복지시설재무·회계규칙",
        "headers": ["관", "항", "목", "노인요양기관 실무 적용 및 감사 주의사항"],
        "rows": [
            ["01 사무비", "110 인건비", "111 급여·제수당·퇴직급여", "직접인건비 의무비율 산정 핵심 (퇴직적립금 전용계좌 적립)"],
            ["01 사무비", "110 인건비", "114 사회보험부담금", "기관부담 4대보험료 (직접인건비 인정 항목)"],
            ["01 사무비", "120 업무추진비", "121 기관운영비·회의비", "증빙 없는 현금성 지출 금지, 법인/기관카드 영수증 필수"],
            ["01 사무비", "130 운영비", "131 여비·수용비·공공요금", "전기·수도·가스·통신비·차량유지비·소모품비"],
            ["02 재산조성비", "210 시설비", "211 시설장비유지비·임차료", "본인 소유 건물 부당 임차료 계상 주의 (적정 시세·계약서)"],
            ["03 사업비", "310 생계비(급식비)", "311 식재료비·간식비", "비급여 식재료비 수입 이상 집행 원칙 (식단표·거래명세서)"],
            ["04 전출금", "410 기타전출금", "411 기타전출금", "의무인건비 충족·예산편성·지출품의·운영위 사전보고 4대 요건 필수"],
        ],
        "note": "※ 희망이음(W4C) 현금출납부 잔액과 실제 통장 잔액은 매월 1원 단위까지 일치해야 합니다.",
    },
    {
        "btn": "③ [별지 1~4호] 예산·결산서",
        "title": "[별지 제1호~제4호 서식] 사회복지시설 예산서 · 세입세출결산서 표준 양식",
        "basis": "사회복지법인 및 사회복지시설 재무·회계 규칙 제10조·제19조",
        "law_url": "https://www.law.go.kr/법령/사회복지법인및사회복지시설재무·회계규칙",
        "headers": ["서식 번호", "서식 명칭", "법정 제출·공고 기한", "필수 첨부 서류 및 실무 체크"],
        "rows": [
            ["별지 제1호", "세입·세출 예산서", "회계연도 개시 5일 전까지", "운영위원회 보고 회의록 + 예산총칙 + 세입세출명세서"],
            ["별지 제2호", "세입·세출 추가경정예산서", "예산 변경 필요 시 수시", "기정예산액 vs 추경예산액 증감 사유 명시"],
            ["별지 제3호", "세입·세출 결산서", "익년 3월 31일까지 보고", "예산액·결산액·증감액 대조표 + 통장 잔액증명서"],
            ["별지 제4호", "예산·결산 총괄표", "보고 후 20일 이상 공고", "기관 게시판 및 시군구 홈페이지·희망이음 공시"],
        ],
        "note": "※ 예산 미편성 지출 및 추경 누락은 지자체 지도점검 최다 지적 사항입니다.",
    },
    {
        "btn": "④ [별표 2] 행정처분 기준",
        "title": "[별표 2] 장기요양기관 행정처분 기준표",
        "basis": "노인장기요양보험법 시행규칙 [별표 2] (법 제37조 관련)",
        "law_url": "https://www.law.go.kr/법령/노인장기요양보험법시행규칙",
        "headers": ["위반 행위 유형", "1차 위반 처분", "2차 위반 처분", "3차 위반 / 병과 조치"],
        "rows": [
            ["거짓·부정 급여비용 청구 (부당비율 10% 이상 등)", "업무정지 10일~180일", "지정취소 또는 가중", "부당이득 전액 환수 + 명단 공표"],
            ["본인부담금 불법 면제·할인 알선", "업무정지 30일~90일", "업무정지 가중/지정취소", "과태료 및 형사 고발 병과 가능"],
            ["인력배치기준·정원초과 위반", "급여비용 감산(10~30%)", "감산 가중 + 시정명령", "지속 위반 시 업무정지"],
            ["재무·회계규칙 위반 (전용·미기장 등)", "시정명령 / 경고", "업무정지 15일~30일", "업무정지 가중 및 보조금 환수"],
            ["현지조사 거부·방해·기피", "업무정지 180일", "지정취소", "형사 처벌(벌금) 대상"],
        ],
        "note": "※ 부당청구 금액이 크거나 반복 위반 시 1차 위반이라도 즉시 지정취소 처분이 가능합니다.",
    },
    {
        "btn": "⑤ [고시 제11조의2] 인건비 비율",
        "title": "[고시 제11조의2] 기관유형별 장기요양요원 인건비 지출비율 기준표",
        "basis": "장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시 제11조의2",
        "law_url": "https://www.law.go.kr/행정규칙/장기요양급여제공기준및급여비용산정방법등에관한고시",
        "headers": ["장기요양기관 유형", "의무 인건비 비율", "산정 분모 (급여비용)", "인정 직접인건비 범위"],
        "rows": [
            ["노인요양공동생활가정 (9인 이하)", "64.9% 이상", "장기요양급여비용 총액", "직접종사자 급여·제수당·퇴직적립금·기관부담 4대보험"],
            ["노인요양시설 (요양원 · 10인 이상)", "62.6% 이상", "장기요양급여비용 총액", "요양보호사·간호(조무)사·물리치료사·사회복지사 등"],
            ["주·야간보호기관 (주간보호)", "49.4% 이상", "장기요양급여비용 총액", "직접 서비스 제공 인력 인건비 (운전원 등 제외 주의)"],
            ["방문요양기관 (재가복지센터)", "86.6% 이상", "장기요양급여비용 총액", "방문요양보호사 시급·주휴·연차·퇴직금·4대보험"],
            ["방문목욕 / 방문간호", "52.3% / 60.4%", "장기요양급여비용 총액", "해당 급여 직접 제공 요양보호사·간호사 인건비"],
        ],
        "note": "※ 매년 1월~12월 누적 기준 미달 시 공단 소명 대상 및 지자체 행정지도·기타전출금 제한 사유가 됩니다.",
    },
    {
        "btn": "⑥ [별표 4·9] 인력배치기준",
        "title": "[노인복지법 시행규칙 별표 4·9] 장기요양기관 직종별 인력배치기준표",
        "basis": "노인복지법 시행규칙 [별표 4](주거/의료) · [별표 9](재가)",
        "law_url": "https://www.law.go.kr/법령/노인복지법시행규칙",
        "headers": ["기관 유형", "시설장", "요양보호사", "간호(조무)사 · 물리치료사", "사회복지사 · 기타"],
        "rows": [
            ["노인요양공동생활가정 (9인 이하)", "1명 (상근)", "입소자 3명당 1명", "간호/물리치료사 1명", "조리원·위생원 필요수 (겸직 가능)"],
            ["노인요양시설 (요양원 · 10인 이상)", "1명 (상근)", "입소자 2.1명당 1명", "간호(조무)사 25명당 1명 / 물리 30인↑ 1명", "사회복지사 100명당 1명 / 영양사 50인↑"],
            ["주·야간보호 (주간보호)", "1명 (상근)", "이용자 7명당 1명", "10인 이상 시 간호/물리 1명", "10인 이상 시 사회복지사 1명"],
            ["방문요양 (재가복지센터)", "1명 (상근)", "수급자 수요에 따른 배치", "해당 없음", "수급자 15명 이상 시 사회복지사 1명 (가산)"],
        ],
        "note": "※ 월 기준근무시간(주 40시간, 월 160시간 이상) 미달 인력은 상근 1명으로 인정되지 않습니다.",
    },
    {
        "btn": "⑦ [별지 15호] 후원금 보고서",
        "title": "[별지 제15호 서식] 후원금 영수증 및 수입·사용결과보고서 기준",
        "basis": "사회복지법인 및 사회복지시설 재무·회계 규칙 제41조의4~제41조의6",
        "law_url": "https://www.law.go.kr/법령/사회복지법인및사회복지시설재무·회계규칙",
        "headers": ["관리 항목", "법정 의무 사항", "보관·보고 기한", "감사 중점 점검 포인트"],
        "rows": [
            ["후원금 전용계좌", "기관 운영계좌와 완전 분리 개설", "상시 분리 관리", "타 회계 자금 혼입 절대 금지"],
            ["후원금 영수증 발급", "별지 제15호 서식 발급 및 발급목록 장부 비치", "발급 후 5년 보관", "연말정산 기부금 영수증 이중 발급 금지"],
            ["지정후원금 사용", "후원자가 지정한 용도로만 100% 집행", "목적 외 사용 금지", "업무추진비·대표자 전출금 사용 시 환수"],
            ["수입·사용결과 보고", "결산서와 함께 지자체 제출 및 홈페이지 공개", "매년 3월 31일까지", "3개월 이상 기관 게시판·홈페이지 공고"],
        ],
        "note": "※ 후원금은 대표자 기타전출금 및 시설장 개인 경비로 절대 사용할 수 없습니다.",
    },
    {
        "btn": "⑧ [근로·퇴직법] 임금·퇴직금",
        "title": "[근로기준법·퇴직급여법] 임금명세서 필수 기재사항 및 퇴직연금 적립 기준",
        "basis": "근로기준법 제48조(임금명세서) · 근로자퇴직급여 보장법 제4조·제8조",
        "law_url": "https://www.law.go.kr/법령/근로기준법",
        "headers": ["구분", "필수 법정 기준", "적용 대상", "노무·감사 위반 시 제재"],
        "rows": [
            ["임금명세서 교부", "성명·지급일·임금총액·항목별 산출방법·공제내역 기재", "전 근로자 (시급제 포함)", "미교부·누락 시 과태료 최대 500만원"],
            ["주휴수당 · 연차수당", "주 소정근로시간 15시간 이상 & 소정근로일 개근", "주 15시간 이상 단시간 포함", "미지급 시 임금체불 (3년 이하 징역/벌금)"],
            ["퇴직금 / 퇴직적립금", "계속근로기간 1년 이상 & 4주 평균 주 15시간 이상", "요양보호사·전 종사자", "퇴직적립금 전용계좌 매월 적립 (전용 금지)"],
            ["4대보험 가입", "월 60시간(주 15시간) 이상 4대보험 당연가입", "초단시간도 산재·고용 확인", "미가입 적발 시 소급 추징 및 과태료"],
        ],
        "note": "※ 방문요양 시급제 요양보호사는 주 15시간 이상 여부에 따라 주휴·연차·퇴직금 적용이 달라집니다.",
    },
]

def _build_annex_a4_html(ax, agency_info):
    org_nm = html.escape((agency_info or {}).get("name", "장기요양기관"))
    org_rep = html.escape((agency_info or {}).get("rep", "-"))
    org_addr = html.escape((agency_info or {}).get("addr", "-"))
    org_tel = html.escape((agency_info or {}).get("tel", "-"))
    today_s = date.today().strftime("%Y년 %m월 %d일")
    idx_code = ax.get("form_kind", "table")

    if idx_code == "budget_form":
        # [별지 제1호~제4호 서식] 실제 예산서·결산서 표준 양식 (결재란 + 관·항·목·예산액·전년도예산액·증감·산출기초)
        body_html = f"""
        <div class="approval-wrap">
            <table class="approval-tbl">
                <tr><th style="width:20%;" rowspan="2">결<br>재</th><th>담당</th><th>사무국장</th><th>시설장(대표)</th></tr>
                <tr><td></td><td></td><td></td></tr>
            </table>
        </div>
        <h3>[별지 제1호 서식] 사회복지시설 세입 · 세출 예산서 (표준 양식)</h3>
        <table>
            <tr><th style="width:18%;">시설명</th><td style="width:32%;">{org_nm}</td><th style="width:18%;">회계연도</th><td style="width:32%;">2026 회계연도</td></tr>
            <tr><th>대표자(시설장)</th><td>{org_rep}</td><th>작성일자</th><td>{today_s}</td></tr>
        </table>
        <table>
            <thead>
                <tr>
                    <th style="width:12%;">관</th><th style="width:14%;">항</th><th style="width:16%;">목</th>
                    <th style="width:13%;">예산액(원)</th><th style="width:13%;">전년도예산액</th><th style="width:11%;">증감(원)</th><th style="width:21%;">산출기초</th>
                </tr>
            </thead>
            <tbody>
                <tr><td>01 입소자부담금</td><td>110 급여수입</td><td>111 공단부담금</td><td class="num"></td><td class="num"></td><td class="num"></td><td>수가 × 인원 × 일수 × 80~100%</td></tr>
                <tr><td>01 입소자부담금</td><td>110 급여수입</td><td>112 본인부담금</td><td class="num"></td><td class="num"></td><td class="num"></td><td>급여비용 × 본인부담률</td></tr>
                <tr><td>01 입소자부담금</td><td>120 비급여수입</td><td>121 식재료비</td><td class="num"></td><td class="num"></td><td class="num"></td><td>1일 식대·간식비 × 일수 (전용금지)</td></tr>
                <tr class="total-row"><td colspan="3" class="center">세 입 합 계</td><td class="num"></td><td class="num"></td><td class="num"></td><td>세입·세출 총액 일치</td></tr>
                <tr><td>01 사무비</td><td>110 인건비</td><td>111 급여·수당·퇴직</td><td class="num"></td><td class="num"></td><td class="num"></td><td>직종별 월급여 × 12월 + 퇴직적립</td></tr>
                <tr><td>01 사무비</td><td>130 운영비</td><td>131 공공요금·수용비</td><td class="num"></td><td class="num"></td><td class="num"></td><td>전기·수도·임차료·차량유지비</td></tr>
                <tr><td>03 사업비</td><td>310 생계비</td><td>311 식재료비·급식비</td><td class="num"></td><td class="num"></td><td class="num"></td><td>비급여 식재료비 수입 100% 이상</td></tr>
                <tr><td>04 전출금</td><td>410 기타전출금</td><td>411 기타전출금</td><td class="num"></td><td class="num"></td><td class="num"></td><td>의무인건비 충족·운영위 보고 후</td></tr>
                <tr class="total-row"><td colspan="3" class="center">세 출 합 계</td><td class="num"></td><td class="num"></td><td class="num"></td><td>예산총칙 및 운영위 회의록 첨부</td></tr>
            </tbody>
        </table>
        """
    elif idx_code == "donation_form":
        # [별지 제15호 서식] 후원금 영수증 및 수입·사용결과보고서 실제 양식
        body_html = f"""
        <h3>[별지 제15호 서식] 후원금 영수증 (공식 표준 양식)</h3>
        <table>
            <tr><th style="width:18%;">발급번호</th><td style="width:32%;">제 2026 - &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 호</td><th style="width:18%;">기부구분</th><td style="width:32%;">□ 지정후원금 &nbsp;&nbsp; □ 비지정후원금</td></tr>
            <tr><th>기부자 성명(법인명)</th><td></td><th>주민(사업자)등록번호</th><td></td></tr>
            <tr><th>기부자 주소</th><td colspan="3"></td></tr>
            <tr><th>기부일자</th><td>2026년 &nbsp;&nbsp; 월 &nbsp;&nbsp; 일</td><th>기부금액 (금품가액)</th><td>일금 &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 원정 (₩ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;)</td></tr>
            <tr><th>기부내용 (품명·수량)</th><td colspan="3"></td></tr>
        </table>
        <div class="clause-box" style="text-align:center;">
            「사회복지법인 및 사회복지시설 재무·회계 규칙」 제41조의4에 따라 위와 같이 후원금을 정히 영수하였음을 증명합니다.<br><br>
            <strong>{today_s}</strong><br>
            발급기관: <strong>{org_nm}</strong> &nbsp;|&nbsp; 소재지: {org_addr} &nbsp;|&nbsp; 대표자(시설장): <strong>{org_rep}</strong> (직인)
        </div>
        <h3>후원금 수입 및 사용결과 보고서 (결산 첨부 양식)</h3>
        <table>
            <thead><tr><th>구분</th><th>전년도 이월액</th><th>당해연도 수입액</th><th>당해연도 사용액</th><th>잔액 (차기이월)</th><th>주요 사용내역</th></tr></thead>
            <tbody>
                <tr><td class="center">지정후원금</td><td class="num"></td><td class="num"></td><td class="num"></td><td class="num"></td><td>후원자 지정 용도 100% 집행</td></tr>
                <tr><td class="center">비지정후원금</td><td class="num"></td><td class="num"></td><td class="num"></td><td class="num"></td><td>입소자 복지·생계비 등 직접사업비</td></tr>
                <tr class="total-row"><td class="center">합 계</td><td class="num"></td><td class="num"></td><td class="num"></td><td class="num"></td><td>전용계좌 잔액증명서 일치 필수</td></tr>
            </tbody>
        </table>
        """
    elif idx_code == "paystub_form":
        # [근로기준법 시행령 제27조의2] 임금명세서 필수 기재사항 및 구성항목 계산방법 표준 서식
        body_html = f"""
        <h3>[근로기준법 제48조 · 시행령 제27조의2] 표준 임금명세서 필수 기재 양식</h3>
        <table>
            <tr><th style="width:16%;">사업장명</th><td style="width:34%;">{org_nm}</td><th style="width:16%;">지급일</th><td style="width:34%;">2026년 &nbsp;&nbsp; 월 &nbsp;&nbsp; 일</td></tr>
            <tr><th>성명</th><td></td><th>생년월일 / 직종</th><td> / 요양보호사 등</td></tr>
            <tr><th>근로일수</th><td>&nbsp;&nbsp; 일</td><th>총 근로시간 / 연장·야간</th><td>&nbsp;&nbsp; 시간 / &nbsp;&nbsp; 시간</td></tr>
        </table>
        <table>
            <thead><tr><th style="width:22%;">지급 항목</th><th style="width:18%;">지급액(원)</th><th style="width:22%;">공제 항목</th><th style="width:18%;">공제액(원)</th><th style="width:20%;">산출식·계산방법</th></tr></thead>
            <tbody>
                <tr><td>기본급 (시급 × 시간)</td><td class="num"></td><td>국민연금 (4.5%)</td><td class="num"></td><td>기본시급 × 소정근로시간</td></tr>
                <tr><td>주휴수당</td><td class="num"></td><td>건강보험 · 장기요양</td><td class="num"></td><td>주 15시간↑ 개근 시 산정</td></tr>
                <tr><td>연장 · 야간 · 휴일수당</td><td class="num"></td><td>고용보험 (0.9%)</td><td class="num"></td><td>통상시급 × 가산시간 × 1.5</td></tr>
                <tr><td>연차유급휴가수당</td><td class="num"></td><td>근로소득세 · 지방세</td><td class="num"></td><td>미사용 연차일수 × 통상임금</td></tr>
                <tr class="total-row"><td>지급 총액 (A)</td><td class="num"></td><td>공제 총액 (B)</td><td class="num"></td><td>실수령액 = (A) - (B)</td></tr>
            </tbody>
        </table>
        """
    else:
        ths = "".join(f"<th>{html.escape(h)}</th>" for h in ax["headers"])
        trs = ""
        for row in ax["rows"]:
            tds = "".join(f"<td>{html.escape(str(c))}</td>" for c in row)
            trs += f"<tr>{tds}</tr>"
        body_html = f"""
        <h3>법정 표준 별표 · 기준표 전체 내역</h3>
        <table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>
        """

    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title">{html.escape(ax['title'])}</h1>
        <div class="doc-sub">{html.escape(ax['basis'])}</div>
        <div class="doc-meta"><span>기관명: {org_nm}</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>출력일: {today_s}</span></div>
    </div>
    {body_html}
    <div class="clause-box"><strong>실무 · 지도점검 핵심 유의사항</strong><br>{html.escape(ax['note'])}</div>
    """
    html_out = wrap_a4_html(inner, agency_info=agency_info)
    return html_out.replace("A4 공식 문서 즉시 인쇄 (관공서·보관용)", "🖨️ 현재 별표·서식 A4 인쇄")

def _build_other_transfer_manual_a4_html(agency_info=None):
    org_nm = html.escape((agency_info or {}).get("name") or "장기요양기관")
    today_s = date.today().strftime("%Y년 %m월 %d일")
    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title" style="font-size:clamp(16px, 1.75vw, 20px); white-space:nowrap; letter-spacing:-0.6px;">보건복지부 「장기요양기관 재무·회계 규칙 매뉴얼」 기타전출금 실무 해설</h1>
        <div class="doc-sub">노인장기요양보험법 제35조의2 · 장기요양기관 재무·회계 규칙 별표 2 · 지자체 지도·점검 실무 기준</div>
        <div class="doc-meta"><span>기관명: {org_nm}</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>출력일: {today_s}</span></div>
    </div>

    <div class="print-box">
        <h3>1. 매뉴얼 원문 기준 및 계정과목 체계</h3>
        <table>
            <tr><th style="width:22%;">세출예산과목</th><td style="width:78%;"><strong>관: 전출금 → 항: 전출금 → 목: 412(준용 512) 기타전출금</strong></td></tr>
            <tr><th>과목 정의</th><td>기타 법인·개인 등 장기요양기관의 설치·운영자로의 전출금</td></tr>
            <tr><th>매뉴얼 해설 요지</th><td>세입·세출 결산상 잉여가 예상되는 범위 내에서 사전에 세출예산(또는 추가경정예산)으로 편성한 후 적법하게 지출 가능하며, 적법하게 전출이 완료된 이후 대표자 개인의 사적 지출 범위에 대해서는 별도의 제한 규정이 없음.</td></tr>
        </table>
    </div>

    <div class="print-box">
        <h3>2. 허용 대상 및 3대 선결 요건</h3>
        <table>
            <thead><tr><th style="width:24%;">구분</th><th style="width:76%;">보건복지부 매뉴얼 및 고시 기준</th></tr></thead>
            <tbody>
                <tr><td><strong>① 허용 대상 주체</strong></td><td>개인 설치 시설 및 일반(기타) 법인 설치 시설에 한하여 허용<br><span style="color:#B91C1C; font-weight:700;">※ 사회복지법인은 기타전출금 과목 사용 불가 (법인전출금 과목만 사용 가능)</span></td></tr>
                <tr><td><strong>② 인건비 의무비율 선(先)충족</strong></td><td>「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제11조의2에 따른 직종별 인건비 의무 지출비율(공동생활가정 64.9%, 요양원 62.6%, 주간보호 49.4%, 방문요양 86.6%)을 예산에 우선 편성하고, 연말 결산 기준 충족 필수</td></tr>
                <tr><td><strong>③ 전출 불가 재원 배제</strong></td><td>후원금·국고 및 지자체 보조금(및 비급여 식재료비·퇴직적립금)은 기타전출금 재원으로 엄격 금지 (고유 운영수입 중 제반 운영비와 의무 인건비 충당 후 발생한 순수 잉여금만 전출 가능)</td></tr>
            </tbody>
        </table>
    </div>

    <div class="print-box">
        <h3>3. 예산 편성 및 집행 4단계 표준 절차</h3>
        <table>
            <thead><tr><th style="width:14%;">단계</th><th style="width:86%;">표준 실무 절차 및 필수 증빙</th></tr></thead>
            <tbody>
                <tr><td class="center"><strong>1단계</strong></td><td><strong>예산 편성 및 제출</strong>: 본예산 또는 추가경정예산(추경) 세출과목에 사전 편성 후 관할 시·군·구(사회복지시설정보시스템/희망이음) 제출</td></tr>
                <tr><td class="center"><strong>2단계</strong></td><td><strong>운영위원회 보고</strong>: 노인요양시설·공동생활가정 등 시설급여 기관 해당 시 운영위원회 사전 보고 및 회의록·서명부 비치</td></tr>
                <tr><td class="center"><strong>3단계</strong></td><td><strong>지출결의서 집행</strong>: 편성 예산 한도 내에서 지출품의서·지출결의서 작성 후 대표자 계좌로 집행 (월 분할 전출 또는 일시 전출 모두 가능)</td></tr>
                <tr><td class="center"><strong>4단계</strong></td><td><strong>결산보고 및 공시</strong>: 회계연도 종료 후 다음 연도 <strong>3월 31일까지</strong> 결산보고서 제출 및 <strong>20일 이내</strong> 사회복지시설정보시스템 공시</td></tr>
            </tbody>
        </table>
    </div>

    <div class="print-box">
        <h3>4. 임의 인출 금지 및 지자체 지도·점검 주요 지적 기준</h3>
        <div class="clause-box">
            <strong>① 예산 미편성 선(先)인출 · 초과 인출 금지</strong>: 세출예산에 편성하지 않고 임의 인출하거나 편성 예산을 초과 집행한 경우 전액 환입(반환) 명령 및 행정처분 대상.<br>
            <strong>② 가지급금 처리 후 연말 일괄 정산 금지</strong>: 대표자 계좌로 먼저 이체한 뒤 가지급금으로 처리했다가 연말에 일괄 정산·대체하는 회계처리 엄격 금지.<br>
            <strong>③ 하반기 인건비 비율 미달 시 반환·보전 의무</strong>: 하반기 입소자 감소·인력 변동 등으로 연간 인건비 의무비율 미달 시 초과 전출된 금액은 시설회계로 반환·보전해야 함.<br>
            <strong>④ 타 장기요양기관 계좌 직접 전출 금지</strong>: 동일 대표자·법인이 운영하는 타 장기요양기관 계좌로 직접 계좌이체 전출 금지 (반드시 대표자 본인 계좌로 적법 전출 후 별도 회계 처리).
        </div>
    </div>
    """
    html_out = wrap_a4_html(inner, agency_info=agency_info)
    return html_out.replace("A4 공식 문서 즉시 인쇄 (관공서·보관용)", "🖨️ 매뉴얼 해설 A4 즉시 인쇄")


def _render_other_transfer_manual_card(agency_info=None, on_reset_callback=None):
    if "show_transfer_manual_a4" not in st.session_state:
        st.session_state["show_transfer_manual_a4"] = False

    with st.container(border=True):
        mh1, mh2, mh3 = st.columns([0.56, 0.22, 0.22], vertical_alignment="center")
        with mh1:
            st.markdown(
                """
                <div style="font-size:15.5px; font-weight:800; color:#F5D08A; line-height:1.35;">
                    📘 보건복지부 「장기요양기관 재무·회계 규칙 매뉴얼」 — 기타전출금 실무 해설 및 지도·점검 기준
                </div>
                <div style="font-size:12px; color:#94A3B8; margin-top:2px;">
                    「노인장기요양보험법」 제35조의2 · 「장기요양기관 재무·회계 규칙」 별표 2 (관: 전출금 / 항: 전출금 / 목: 412·준용 512)
                </div>
                """,
                unsafe_allow_html=True,
            )
        with mh2:
            is_a4_open = bool(st.session_state.get("show_transfer_manual_a4", False))
            if st.button(
                "🖨️ A4 인쇄 미리보기 닫기" if is_a4_open else "🖨️ 매뉴얼 해설 A4 인쇄",
                key="btn_toggle_transfer_manual_a4",
                type=("primary" if is_a4_open else "secondary"),
                use_container_width=True,
            ):
                st.session_state["show_transfer_manual_a4"] = not is_a4_open
                st.rerun()
        with mh3:
            st.button(
                "↩️ 검색 초기화 · 원래 화면으로",
                key="btn_reset_from_transfer_manual",
                on_click=on_reset_callback,
                use_container_width=True,
            )

        mc_l, mc_r = st.columns(2)
        with mc_l:
            with st.container(border=True):
                st.markdown("##### 1) 매뉴얼 원문 기준 및 계정과목 체계")
                st.markdown(
                    "- **계정과목 체계**: `관: 전출금 → 항: 전출금 → 목: 412(준용 512) 기타전출금`\n"
                    "- **과목 정의**: 기타 법인·개인 등 설치·운영자로의 전출금\n"
                    "- **매뉴얼 해설 요지**: 세입·세출 결산상 **잉여가 예상되는 범위 내에서 사전 예산 편성 후 지출 가능**하며, 적법하게 전출 완료된 이후 대표자의 사적 지출 범위에 대해서는 별도의 제한 규정이 없음."
                )
            with st.container(border=True):
                st.markdown("##### 3) 예산 편성 및 집행 4단계 표준 절차")
                st.markdown(
                    "1. **본예산·추경 편성 및 제출**: 세출과목 사전 편성 후 시·군·구(사회복지시설정보시스템/희망이음) 제출\n"
                    "2. **운영위원회 보고**: 시설급여(요양원·공동생활가정 등) 해당 시 운영위원회 사전 보고 및 회의록 비치\n"
                    "3. **지출결의서 집행**: 편성 예산 한도 내 지출품의·결의서 작성 후 집행 (**월 분할 또는 일시 전출 가능**)\n"
                    "4. **결산보고 및 공시**: 회계연도 종료 후 익년 **3월 31일까지** 결산보고서 제출 및 **20일 이내** 시스템 공시"
                )
        with mc_r:
            with st.container(border=True):
                st.markdown("##### 2) 허용 대상 및 3대 선결 요건")
                st.markdown(
                    "- **허용 대상**: 개인 설치 시설 및 일반(기타) 법인 설치 시설 (**※ 사회복지법인은 사용 불가 — 법인전출금만 가능**)\n"
                    "- **인건비 의무비율 선(先)충족**: 고시 제11조의2 직종별 인건비 의무비율(공동생활가정 64.9%·요양원 62.6%·주간보호 49.4%·방문요양 86.6%) 우선 편성 및 연말 결산 충족\n"
                    "- **재원 적법성**: **후원금·보조금**(및 비급여 식재료비·퇴직적립금) 전출 엄격 금지"
                )
            with st.container(border=True):
                st.markdown("##### 4) 임의 인출 금지 및 지자체 지도·점검 주요 지적 기준")
                st.markdown(
                    "- **① 예산 미편성 선(先)인출·초과 인출 금지**: 위반 시 **전액 환입(반환)** 명령 및 행정처분 대상\n"
                    "- **② 가지급금 처리 후 연말 일괄 정산 금지**: 임의 선이체 후 가지급금 대체 처리 엄격 금지\n"
                    "- **③ 하반기 인건비 비율 미달 시 반환·보전 의무**: 입소자 감소 등으로 연간 인건비 비율 미달 시 초과 전출금 시설회계 반환·보전 필수\n"
                    "- **④ 타 장기요양기관 계좌 직접 전출 금지**: 동일 대표자·법인의 타 시설 계좌로 직접 계좌이체 전출 불가"
                )

        if st.session_state.get("show_transfer_manual_a4", False):
            components.html(_build_other_transfer_manual_a4_html(agency_info=agency_info), height=880, scrolling=True)


CORE_BRIEFING_CARDS_6 = {
    "인건비 지출비율": {
        "title": "장기요양요원 법정 인건비 의무 지출비율",
        "basis": "「노인장기요양보험법」 제38조 제5항 · 「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제11조의2",
        "rules": [
            "기관유형별 의무비율(순수 급여매출 대비): 노인요양공동생활가정 **64.9%**, 요양원 **62.6%**, 주·야간보호 **49.4%**, 방문요양 **86.6%** (연간 1~12월 누적 기준).",
            "분모에서 식대·간식비 등 **비급여 수입은 제외**하며, 분자에서 **시설장(대표자·자녀·외부채용 불문) 급여는 제외**하고 직접 돌봄·필수 종사자 인건비만 인정.",
            "의무비율 미달 시 공단 소명 요청, 지자체 행정지도·시정명령 및 **기타전출금 집행 제한·반환 사유**가 되므로 연중 월별 점검 필수.",
        ],
        "case_title": "보건복지부 고시 제11조의2 · 공단 장기요양기관 인건비 지출비율 점검 기준",
        "case_body": "직접 종사자의 기본급·제수당·퇴직적립금·기관부담 4대보험료는 인정되나, 대표자 겸직 시설장 급여 및 미지급 퇴직충당금(전용계좌 미이체분)은 실적에서 제외됩니다. 하반기 입소자 변동으로 연간 비율 미달이 예상되면 명절·처우개선 수당 및 퇴직적립금 납입으로 연말 전 보완해야 합니다.",
        "extra_blocks": [],
    },
    "기타전출금": {
        "title": "기타전출금 적법 집행 및 보건복지부 매뉴얼 4대 기준",
        "basis": "「노인장기요양보험법」 제35조의2 · 「장기요양기관 재무·회계 규칙」 별표 2 (`관: 전출금 / 항: 전출금 / 목: 412·준용 512`) · 보건복지부 재무·회계 규칙 매뉴얼",
        "rules": [
            "개인 또는 일반(기타) 법인 설치 시설만 사용 가능(**사회복지법인은 사용 불가 — 법인전출금만 가능**).",
            "고시 제11조의2 **인건비 의무비율 선(先)충족** 및 **후원금·보조금·비급여 식재료비·퇴직적립금 제외** 후 순수 운영 잉여금 범위 내에서만 집행.",
            "예산 미편성 선(先)인출·초과 인출·가지급금 후 연말정산·타 장기요양기관 직접 이체 시 **전액 환입(반환) 명령 및 행정처분** 대상.",
        ],
        "case_title": "보건복지부 「장기요양기관 재무·회계 규칙 매뉴얼」 세출예산과목 공식 해설",
        "case_body": "세입·세출 결산상 잉여가 예상되는 범위 내에서 사전에 본예산 또는 추경으로 편성하여 지출결의서로 적법하게 전출한 이후, 대표자 개인의 사적 지출 범위에 대해서는 별도의 제한 규정이 없습니다.",
        "extra_blocks": [
            ("1) 계정과목 체계", "관: 전출금 → 항: 전출금 → 목: 412(준용 512) 기타전출금 (기타 법인·개인 등 설치·운영자로의 전출금)"),
            ("2) 3대 선결 요건", "① 개인·일반법인 허용(사회복지법인 제외) · ② 인건비 의무비율 선편성 및 연말 결산 충족 · ③ 후원금·보조금 전출 엄격 금지"),
            ("3) 4단계 표준 절차", "본예산·추경 편성 및 희망이음 제출 → 운영위원회 보고(시설급여) → 지출결의서 집행(월 분할/일시 가능) → 익년 3월 31일 결산보고 및 20일 이내 공시"),
            ("4) 지자체 주요 지적 기준", "① 예산 미편성·초과 인출 시 전액 환입 · ② 가지급금 처리 후 연말 일괄 정산 금지 · ③ 하반기 인건비 미달 시 초과 전출금 시설회계 반환·보전 · ④ 타 장기요양기관 계좌 직접 전출 금지"),
        ],
    },
    "부당이득 환수": {
        "title": "장기요양급여 부당청구 환수 및 업무정지·지정취소 기준",
        "basis": "「노인장기요양보험법」 제37조(지정취소 등) · 제43조(부당이득의 징수) · 시행규칙 별표 2(행정처분 기준)",
        "rules": [
            "거짓이나 그 밖의 부정한 방법으로 급여비용을 청구한 경우 공단은 **부당이득 전액을 징수(환수)**하며, 부당비율·금액에 따라 **업무정지·과징금·지정취소 및 명단 공표** 처분.",
            "대표적 부당청구 유형: ① 인력배치기준 미달·미신고, ② 실제 미제공 서비스·시간 부풀리기 청구, ③ 수급자 입원·외박 기간 정상 청구, ④ 본인부담금 불법 면제·할인.",
            "단순 착오라도 법정 신고의무 위반이 반복되면 행정처분 감경이 어려우므로 월말 청구 전 출근부·급여제공기록지 대조 필수.",
        ],
        "case_title": "대법원 2020두40284 등 장기요양급여 부당이득 징수처분 주요 판례 법리",
        "case_body": "대법원은 장기요양기관이 인력배치기준이나 급여제공기준을 위반하여 급여비용을 청구한 경우, 설령 일부 서비스가 제공되었더라도 법령상 감산·부당청구 요건에 해당하면 공단의 부당이득 징수 및 지자체의 업무정지 처분이 적법하다고 일관되게 판시하고 있습니다.",
        "extra_blocks": [],
    },
    "인력배치·가산": {
        "title": "직종별 법정 인력배치기준 및 인력 추가배치 가산금 요건",
        "basis": "「노인복지법 시행규칙」 별표 4·별표 9 · 「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제48조~제54조",
        "rules": [
            "입소·이용 수급자 현원 대비 직종별 법정 배치인원(요양보호사·사회복지사·간호(조무)사·조리원 등)을 **월 기준근무시간** 이상 상근 유지해야 감산(10~30% 이상)을 예방.",
            "법정 최소 인력을 초과하여 요양보호사·간호(조무)사·사회복지사·물리치료사 등을 추가 배치하면 **인력추가배치 가산금**을 수령할 수 있으나, 1명이라도 기준근무시간 미달 시 해당 월 전체 가산이 배제됨.",
            "입·퇴사자 및 장기휴가(출산·병가 등) 발생 시 **장기요양정보시스템 즉시 변경신고** 누락이 현지조사 환수 1순위 사유.",
        ],
        "case_title": "행정법원 인력배치기준 위반 감산 및 가산금 환수 관련 실무 판례 요지",
        "case_body": "종사자의 실제 근무시간이 월 기준근무시간에 미달하거나, 타 업무 겸직·허위 등재가 확인된 경우 해당 인원은 배치인원에서 제외되며, 이로 인해 추가배치 가산 요건이 깨지면 가산금 전액 환수 및 인력미달 감산이 동시 적용됩니다.",
        "extra_blocks": [],
    },
    "겸직·특수관계인": {
        "title": "대표자·시설장 겸직 허용 범위 및 자녀·가족(특수관계인) 채용 기준",
        "basis": "「노인장기요양보험법」 제31조 · 「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제11조의2 · 제48조",
        "rules": [
            "대표자 또는 자녀가 **'시설장' 직책만** 맡는 경우 4대보험 가입과 기관 비용 처리는 가능하나, 고시 제11조의2 **법정 인건비 의무비율 실적에는 불인정**.",
            "자녀·배우자가 요양보호사·사회복지사·간호조무사 자격을 갖추고 실제 상근 근무하면 **일반 직원과 동일하게 100% 법정 인건비 인정**.",
            "특수관계인은 공단 현지조사 1순위 점검 대상이므로 **지문·비콘 출퇴근 기록, 일일 업무수행일지, 급여 계좌이체 증빙**을 빈틈없이 구비해야 함.",
        ],
        "case_title": "대법원·행정법원 특수관계인(가족) 허위 근무 및 겸직 위반 환수 판례 요지",
        "case_body": "대표자의 가족이 요양보호사 등으로 등재되어 급여를 수령했더라도, 실제 출퇴근 기록이나 구체적 돌봄 수행 증빙이 부족하면 '명의 대여·허위 종사자 등록'으로 보아 해당 기간 급여비용 감산 및 부당이득 전액 환수 처분이 유지됩니다.",
        "extra_blocks": [],
    },
    "퇴직적립금·노무": {
        "title": "종사자 퇴직적립금 의무 적립 및 필수 노무관리 (근로계약·임금명세서·연차)",
        "basis": "「근로기준법」 제17조·제48조·제60조 · 「근로자퇴직급여 보장법」 제4조·제8조 · 「사회복지시설 재무·회계 규칙」",
        "rules": [
            "주 소정근로시간 **15시간 이상** & **1년 이상** 계속근로 종사자는 퇴직급여 지급 대상이며, 장기요양기관은 매월 퇴직적립금을 **별도 전용계좌**에 적립·관리해야 함(타 용도 전용 및 기타전출금 포함 절대 금지).",
            "입사 즉시 **서면 근로계약서 교부**(미교부 시 과태료), 매월 급여지급일 **임금명세서(산출식 포함) 교부** 의무.",
            "방문요양 시급제 요양보호사도 주 15시간 이상 개근 시 **주휴수당**과 **연차유급휴가(수당)**가 발생하므로 시급 설계 시 포괄·분리 산정표를 명확히 서면화해야 함.",
        ],
        "case_title": "대법원 시급제 요양보호사 주휴수당·연차수당·퇴직금 산정 판례 요지",
        "case_body": "판례는 방문요양보호사가 시급제라 하더라도 4주 평균 주 15시간 이상 근로를 제공한 기간에 대해서는 근로기준법상 주휴수당·연차휴가수당 및 퇴직금 청구권이 인정되며, 포괄임금 약정이 있더라도 법정 최저임금·수당 기준에 미달하면 차액 지급 의무가 있다고 판시합니다.",
        "extra_blocks": [],
    },
}

def _build_core_briefing_a4_html(chip_key, agency_info=None):
    card = CORE_BRIEFING_CARDS_6[chip_key]
    org_nm = html.escape((agency_info or {}).get("name") or "장기요양기관")
    today_s = date.today().strftime("%Y년 %m월 %d일")
    rules_li = "".join(
        f"<li style='margin-bottom:5px;'>{re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html.escape(r))}</li>"
        for r in card["rules"]
    )
    extra_html = ""
    if card.get("extra_blocks"):
        rows_tr = "".join(
            f"<tr><th style='width:24%;'>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>"
            for k, v in card["extra_blocks"]
        )
        extra_html = f"""
        <div class="print-box">
            <h3>4. 보건복지부 매뉴얼 4대 실무 기준</h3>
            <table><tbody>{rows_tr}</tbody></table>
        </div>
        """
    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title" style="font-size:clamp(16px, 1.75vw, 20px); white-space:nowrap; letter-spacing:-0.6px;">[핵심 브리핑] {html.escape(card['title'])}</h1>
        <div class="doc-sub">노인요양기관 원장님 상담 · 지도점검 대비 핵심 요약서</div>
        <div class="doc-meta"><span>기관명: {org_nm}</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>출력일: {today_s}</span></div>
    </div>
    <div class="print-box">
        <h3>1. 근거 법령 · 고시</h3>
        <div class="clause-box"><strong>{html.escape(card['basis'])}</strong></div>
    </div>
    <div class="print-box">
        <h3>2. 핵심 실무 기준</h3>
        <div class="clause-box"><ul style="margin:0; padding-left:18px;">{rules_li}</ul></div>
    </div>
    <div class="print-box">
        <h3>3. 관련 대표 판례 · 유권해석 1선</h3>
        <div class="clause-box">
            <div style="font-weight:700; color:#0F2942; margin-bottom:5px;">⚖️ {html.escape(card['case_title'])}</div>
            <div>{html.escape(card['case_body'])}</div>
        </div>
    </div>
    {extra_html}
    """
    html_out = wrap_a4_html(inner, agency_info=agency_info)
    return html_out.replace("A4 공식 문서 즉시 인쇄 (관공서·보관용)", "🖨️ 핵심 요약 A4 즉시 인쇄")

def _render_core_briefing_card(chip_key, agency_info=None, on_close_callback=None):
    card = CORE_BRIEFING_CARDS_6[chip_key]
    a4_key = f"show_briefing_a4_{chip_key}"
    if a4_key not in st.session_state:
        st.session_state[a4_key] = False

    with st.container(border=True):
        bh1, bh2, bh3 = st.columns([0.58, 0.24, 0.18], vertical_alignment="center")
        with bh1:
            st.markdown(
                f"""
                <div style="font-size:15.5px; font-weight:800; color:#F5D08A; line-height:1.35;">
                    📘 [원클릭 핵심 브리핑] {html.escape(card['title'])}
                </div>
                <div style="font-size:12px; color:#94A3B8; margin-top:2px;">
                    상담 실무자 · 원장님 즉시 설명용 1페이지 요약 카드
                </div>
                """,
                unsafe_allow_html=True,
            )
        with bh2:
            is_a4 = bool(st.session_state.get(a4_key, False))
            if st.button(
                "🖨️ A4 미리보기 닫기" if is_a4 else "🖨️ 핵심 요약 A4 인쇄",
                key=f"btn_briefing_a4_{chip_key}",
                type=("primary" if is_a4 else "secondary"),
                use_container_width=True,
            ):
                st.session_state[a4_key] = not is_a4
                st.rerun()
        with bh3:
            st.button(
                "↩️ 닫기",
                key=f"btn_briefing_close_{chip_key}",
                on_click=on_close_callback,
                use_container_width=True,
            )

        rules_md = "\n".join(f"- {r}" for r in card["rules"])
        st.markdown(
            f"""
            <div style="background:rgba(15,61,62,0.45); border:1px solid rgba(52,211,153,0.4); border-radius:9px; padding:9px 13px; margin:6px 0 10px 0;">
                <span style="color:#6EE7B7; font-weight:800; font-size:12.5px;">📜 근거 법령 · 고시</span><br>
                <span style="color:#F8FAFC; font-size:13px; font-weight:600;">{html.escape(card['basis'])}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        bc1, bc2 = st.columns([0.54, 0.46])
        with bc1:
            with st.container(border=True):
                st.markdown("##### 💡 핵심 실무 기준")
                st.markdown(rules_md)
        with bc2:
            with st.container(border=True):
                st.markdown(f"##### ⚖️ 관련 대표 판례 · 유권해석 1선")
                st.markdown(f"**{card['case_title']}**")
                st.markdown(card["case_body"])

        if card.get("extra_blocks"):
            eb_c1, eb_c2 = st.columns(2)
            for idx_e, (ek, ev) in enumerate(card["extra_blocks"]):
                with (eb_c1 if idx_e % 2 == 0 else eb_c2):
                    with st.container(border=True):
                        st.markdown(f"**{ek}**  \n{ev}")

        if st.session_state.get(a4_key, False):
            components.html(_build_core_briefing_a4_html(chip_key, agency_info=agency_info), height=880, scrolling=True)


AI_CONSULT_DISCLAIMER = "※ 본 AI 자문 안내는 실무 참고용이며, 구체적인 현지조사 소명 및 행정처분 대응은 케어인사이트 컨설팅 정식 자문을 권장합니다."

AI_RECOMMENDED_QUESTIONS = [
    ("📊 현재 우리 기관 인건비 비율·수익 진단", "현재 우리 기관의 월 총매출, 급여매출, 비급여매출, 인건비, 법정 인건비 의무비율(충족/미달 및 과부족액), 대표자 시설장 겸직 여부를 바탕으로 재무·인건비 현황을 정밀 진단하고 개선 방안을 제시해 주세요."),
    ("💰 기타전출금 적법 집행·예산 편성 절차", "우리 기관 유형과 현재 인건비 의무비율·예상 순수익을 기준으로 기타전출금 적법 집행 가능 여부, 보건복지부 재무·회계 규칙 매뉴얼의 3대 선결 요건과 예산 편성·집행 4단계 절차를 안내해 주세요."),
    ("👨‍👩‍👧 가족·자녀 채용 및 겸직 시 공단 점검 포인트", "대표자의 자녀나 가족(특수관계인)을 시설장 또는 요양보호사·사회복지사·간호조무사로 채용하거나 겸직할 때 법정 인건비 인정 기준과 건보공단 현지조사 핵심 점검·증빙 포인트를 정리해 주세요."),
    ("📋 지자체·건보공단 현지조사 대비 필수 체크리스트", "우리 기관 유형 기준으로 지자체 지도점검 및 건강보험공단 현지조사 시 부당이득 환수·업무정지를 예방하기 위해 매월 반드시 점검해야 할 회계·인력·급여제공 필수 체크리스트를 정리해 주세요."),
]

def _find_key_recursive(mapping_obj, target_lower="gemini_api_key"):
    from collections.abc import Mapping
    if not isinstance(mapping_obj, Mapping):
        return ""
    # 1) 현재 계층에서 대소문자 무관 검색
    for k, v in mapping_obj.items():
        if str(k).strip().lower() == target_lower and isinstance(v, str) and v.strip():
            return v.strip()
    # 2) 하위 섹션([gcp_service_account], [clients] 등) 재귀 순회
    for _, v in mapping_obj.items():
        if isinstance(v, Mapping):
            found = _find_key_recursive(v, target_lower=target_lower)
            if found:
                return found
    return ""

def _get_gemini_api_key():
    import os
    # 0) 팝업에서 사용자가 직접 입력해 즉시 연결한 세션 키 우선
    user_key = str(st.session_state.get("user_gemini_api_key", "") or "").strip()
    if user_key:
        return user_key
    # 1) 환경변수 확인
    for env_k in ("GEMINI_API_KEY", "gemini_api_key"):
        val = str(os.environ.get(env_k, "") or "").strip()
        if val:
            return val
    # 2) st.secrets 최상위 루트 및 모든 하위 섹션(dict) 자동 탐색
    try:
        for root_k in ("GEMINI_API_KEY", "gemini_api_key"):
            val = str(st.secrets.get(root_k, "") or "").strip()
            if val:
                return val
        nested_val = _find_key_recursive(st.secrets, target_lower="gemini_api_key")
        if nested_val:
            return nested_val
    except Exception:
        pass
    return ""

def _build_ai_system_prompt(ai_ctx):
    c = ai_ctx or {}
    org_nm = str(c.get("agency_name") or "장기요양기관")
    fac_type = str(c.get("facility_type") or "노인요양공동생활가정")
    cur_n = int(c.get("current_n") or 0)
    tot_rev = int(c.get("total_revenue") or 0)
    care_rev = int(c.get("total_care_revenue") or 0)
    non_cov = int(c.get("non_covered_revenue") or 0)
    tot_lab = int(c.get("total_labor_cost") or 0)
    dir_lab = int(c.get("direct_labor_cost") or 0)
    dir_ratio = float(c.get("direct_ratio_val") or 0.0)
    mand_ratio = float(c.get("mandatory_ratio_pct") or 0.0)
    req_amt = int(c.get("required_amt") or 0)
    diff_amt = int(c.get("diff_amt") or 0)
    net_prof = int(c.get("net_profit") or 0)
    owner_conc = bool(c.get("owner_concurrent", False))
    dir_pay = int(c.get("director_gross_pay") or 0)
    ratio_state = f"충족 (여유액 +{diff_amt:,}원)" if diff_amt >= 0 else f"미달 (부족액 {diff_amt:,}원)"

    return f"""당신은 대한민국 노인장기요양기관 및 일반 법률·회계·노무·세무·부동산·행정 실무를 폭넓게 자문하는 '케어인사이트(Care Insight) 컨설팅' 수석 전문 컨설턴트입니다.

[참고용 현재 기관 배경 데이터 — 사용자가 '우리 기관' 또는 '현재 설정된 시설'을 직접 언급할 때만 선택 인용]
- 기관명: {org_nm}
- 기관유형: {fac_type} (현재 수급자 현원: {cur_n}명)
- 월 총매출 (비급여·가산 포함): {tot_rev:,}원 / 순수 장기요양급여매출: {care_rev:,}원 / 비급여매출: {non_cov:,}원
- 월 전체 총인건비: {tot_lab:,}원 (공단 인정 직접인건비: {dir_lab:,}원)
- 법정 인건비 의무비율: 현재 {dir_ratio:.1f}% vs 법정 기준 {mand_ratio:.1f}% → {ratio_state} (의무 기준액 {req_amt:,}원)
- 월 예상 순수익: {net_prof:,}원
- 대표자 시설장 겸직 여부: {"겸직 (시설장 급여 포함: 월 " + f"{dir_pay:,}원)" if owner_conc else "시설장 급여 제외 설정"}

[핵심 답변 원칙]
1. 주제 집중 및 심층 해설: 사용자가 이번에 질문한 법률·회계·노무·세무·부동산·행정 등 해당 주제 자체에만 집중하여 정확하고 깊이 있게 해설하십시오. 질문과 무관한 다른 주제(예: 기타전출금, 인건비 의무비율, RFID 등)는 사용자가 묻지 않는 한 절대 언급하거나 섞지 마십시오.
2. 기관 배경 데이터 선택 활용: 위 [참고용 현재 기관 배경 데이터]는 사용자가 "우리 기관", "현재 설정된 시설" 등 본 기관의 현황을 직접 언급하거나 물었을 때만 인용하고, 일반 법령·실무 질문에는 불필요하게 끼워 넣지 마십시오.
3. 충분한 상세 설명: 짧은 요약에 그치지 말고 질문의 성격에 맞는 자연스러운 소제목과 단정한 격식체(합쇼체)를 사용하여, **법적 근거(관련 법령·조문), 예외 조항, 실무 적용 사례, 현장 주의사항**까지 충분히 상세하고 체계적으로 설명하십시오.
4. 정확성: 현행 대한민국 법령·고시·판례의 검증된 기준만 인용하고, 존재하지 않는 조문이나 불확실한 추측은 기재하지 마십시오.
"""

def _discover_available_gemini_models(api_key):
    """현재 API 키에서 실제 generateContent를 지원하는 최신 Gemini 모델 목록을 자동 조회."""
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        r = requests.get(url, timeout=15)
        if r.status_code != 200:
            return []
        models = r.json().get("models") or []
        valid = []
        for m in models:
            methods = m.get("supportedGenerationMethods") or []
            name = str(m.get("name", "") or "").replace("models/", "").strip()
            if "generateContent" not in methods or not name:
                continue
            low = name.lower()
            if "gemini" not in low or "embedding" in low or "imagen" in low or "veo" in low or "tts" in low or "audio" in low:
                continue
            # 최신 flash 계열 우선 정렬
            prio = 0
            if "2.5-flash" in low and "preview" not in low and "lite" not in low:
                prio = 100
            elif "flash-latest" in low:
                prio = 95
            elif "2.5-flash-lite" in low:
                prio = 90
            elif "3" in low and "flash" in low:
                prio = 88
            elif "flash" in low:
                prio = 70
            elif "pro" in low:
                prio = 40
            valid.append((prio, name))
        valid.sort(key=lambda x: (-x[0], x[1]))
        return [n for _, n in valid[:8]]
    except Exception:
        return []

def _parse_uploaded_attachments(uploaded_files):
    """업로드된 사진·PDF·엑셀·CSV·TXT 파일을 Gemini 멀티모달 파트 및 요약 메타로 변환."""
    import base64
    import io
    parsed = []
    if not uploaded_files:
        return parsed
    files_list = uploaded_files if isinstance(uploaded_files, list) else [uploaded_files]
    mime_map = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "pdf": "application/pdf",
    }
    for uf in files_list[:4]:
        try:
            fname = str(getattr(uf, "name", "") or "첨부파일").strip()
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            raw_bytes = uf.getvalue()
            if not raw_bytes:
                continue
            if ext in mime_map:
                mtype = mime_map[ext]
                thumb_b64 = ""
                if ext != "pdf" and len(raw_bytes) <= 2_500_000:
                    thumb_b64 = f"data:{mtype};base64,{base64.b64encode(raw_bytes).decode('ascii')}"
                parsed.append({
                    "kind": "binary",
                    "name": fname,
                    "ext": ext,
                    "mime_type": mtype,
                    "bytes": raw_bytes,
                    "thumb_b64": thumb_b64,
                })
            elif ext in ("xlsx", "xls"):
                extracted = ""
                try:
                    sheets = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=None)
                    parts_txt = []
                    for sname, sdf in sheets.items():
                        parts_txt.append(f"[시트: {sname} (총 {len(sdf)}행)]\n" + sdf.head(60).to_csv(index=False))
                    extracted = "\n\n".join(parts_txt)[:12000]
                except Exception as ex_e:
                    extracted = f"(엑셀 표 자동 파싱 실패: {ex_e})"
                parsed.append({"kind": "text", "name": fname, "ext": ext, "text": extracted, "thumb_b64": ""})
            elif ext == "csv":
                extracted = ""
                for enc in ("utf-8-sig", "cp949", "euc-kr", "utf-8"):
                    try:
                        df_csv = pd.read_csv(io.BytesIO(raw_bytes), encoding=enc)
                        extracted = f"[CSV 표 (총 {len(df_csv)}행)]\n" + df_csv.head(80).to_csv(index=False)
                        extracted = extracted[:12000]
                        break
                    except Exception:
                        continue
                if not extracted:
                    extracted = raw_bytes.decode("utf-8", errors="ignore")[:12000]
                parsed.append({"kind": "text", "name": fname, "ext": ext, "text": extracted, "thumb_b64": ""})
            else:
                extracted = ""
                for enc in ("utf-8-sig", "cp949", "euc-kr", "utf-8"):
                    try:
                        extracted = raw_bytes.decode(enc)[:12000]
                        break
                    except Exception:
                        continue
                if not extracted:
                    extracted = raw_bytes.decode("utf-8", errors="ignore")[:12000]
                parsed.append({"kind": "text", "name": fname, "ext": ext, "text": extracted, "thumb_b64": ""})
        except Exception:
            continue
    return parsed

def _call_gemini_consult(question, ai_ctx, history=None, attachments=None):
    import base64
    api_key = _get_gemini_api_key()
    if not api_key:
        raise RuntimeError("MISSING_GEMINI_API_KEY")

    sys_prompt = _build_ai_system_prompt(ai_ctx)
    atts = attachments or []
    text_att_sections = []
    binary_atts = []
    for a in atts:
        if a.get("kind") == "binary" and a.get("bytes"):
            binary_atts.append(a)
        elif a.get("kind") == "text" and a.get("text"):
            text_att_sections.append(f"[첨부 문서: {a['name']}]\n{a['text']}")

    prompt_body = f"[현재 자문 질문]\n{str(question or '').strip()}"
    if text_att_sections:
        prompt_body += "\n\n[첨부 문서 추출 데이터]\n" + "\n\n".join(text_att_sections)
    if binary_atts:
        b_names = ", ".join(a["name"] for a in binary_atts)
        prompt_body += f"\n\n[첨부 이미지·PDF 파일: {b_names}] — 첨부된 이미지·PDF 원문의 글자·표·금액·조항을 정밀 판독하여 질문에 상세히 답변해 주십시오."

    models_to_try = ["gemini-2.5-flash", "gemini-3-flash-preview", "gemini-2.5-flash-lite", "gemini-flash-latest"]
    errs = []

    def _try_rest(m_list):
        rest_parts = [{"text": prompt_body}]
        for ba in binary_atts:
            rest_parts.append({
                "inlineData": {
                    "mimeType": ba["mime_type"],
                    "data": base64.b64encode(ba["bytes"]).decode("ascii"),
                }
            })
        for m_name in m_list:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m_name}:generateContent?key={api_key}"
                payload = {
                    "systemInstruction": {"parts": [{"text": sys_prompt}]},
                    "contents": [{"role": "user", "parts": rest_parts}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 8192},
                }
                r = requests.post(url, json=payload, timeout=55)
                if r.status_code == 200:
                    j = r.json()
                    cands = j.get("candidates") or []
                    if cands:
                        parts = (cands[0].get("content") or {}).get("parts") or []
                        txt = "".join(str(p.get("text", "")) for p in parts).strip()
                        if txt:
                            return txt, m_name
                    errs.append(f"{m_name}: empty response")
                else:
                    errs.append(f"{m_name}: HTTP {r.status_code} ({r.text[:140]})")
            except Exception as e:
                errs.append(f"{m_name}: {e}")
        return None, None

    # 1) google-genai SDK 우선 시도 (설치된 경우: Part.from_bytes 멀티모달 직접 전달)
    try:
        from google import genai
        from google.genai import types as genai_types
        client = genai.Client(api_key=api_key)
        sdk_contents = [prompt_body]
        for ba in binary_atts:
            sdk_contents.append(genai_types.Part.from_bytes(data=ba["bytes"], mime_type=ba["mime_type"]))
        for m_name in models_to_try:
            try:
                resp = client.models.generate_content(
                    model=m_name,
                    contents=sdk_contents,
                    config=genai_types.GenerateContentConfig(
                        system_instruction=sys_prompt,
                        temperature=0.3,
                        max_output_tokens=8192,
                    ),
                )
                txt = getattr(resp, "text", None) or ""
                if txt.strip():
                    return txt.strip(), m_name
            except Exception as e:
                errs.append(f"sdk/{m_name}: {e}")
    except ImportError:
        pass
    except Exception as e:
        errs.append(f"sdk: {e}")

    # 2) 표준 Gemini REST API 호출 (기본 우선 모델)
    txt, used = _try_rest(models_to_try)
    if txt:
        return txt, used

    # 3) 기본 모델 실패 시 현재 API 키의 실제 가용 모델 자동 조회(ListModels) 후 재시도
    discovered = [m for m in _discover_available_gemini_models(api_key) if m not in models_to_try]
    if discovered:
        txt, used = _try_rest(discovered)
        if txt:
            return txt, used

    raise RuntimeError("Gemini API 호출 실패 — " + " | ".join(errs[-3:]))

def _md_to_opinion_html(md_txt):
    """AI 자문 마크다운 응답을 A4 공문서용 고대비 HTML(표·소제목·목록·강조박스)로 변환."""
    raw_lines = str(md_txt or "").splitlines()
    out = []
    i = 0
    n = len(raw_lines)

    def _inline_fmt(text_s):
        esc = html.escape(text_s)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
        esc = re.sub(r"`([^`]+)`", r"<code style='background:#F1F5F9; padding:1px 4px; border-radius:3px; font-size:9.5pt; color:#0F2942;'>\1</code>", esc)
        return esc

    while i < n:
        s = raw_lines[i].strip()
        if not s:
            i += 1
            continue

        # 수평선
        if re.match(r"^[-*_]{3,}$", s):
            out.append("<hr style='border:none; border-top:1px solid #CBD5E1; margin:10px 0;'/>")
            i += 1
            continue

        # 마크다운 표 감지 (| ... |)
        if s.startswith("|") and s.endswith("|") and (i + 1 < n) and re.match(r"^\|[\s:\-|]+\|$", raw_lines[i + 1].strip()):
            hdr_cells = [c.strip() for c in s.strip("|").split("|")]
            i += 2
            body_rows = []
            while i < n and raw_lines[i].strip().startswith("|") and raw_lines[i].strip().endswith("|"):
                row_cells = [c.strip() for c in raw_lines[i].strip().strip("|").split("|")]
                body_rows.append(row_cells)
                i += 1
            ths = "".join(
                f"<th style='border:1px solid #334155; background:#F1F5F9; color:#0F2942; font-weight:700; padding:6px 8px; text-align:left; font-size:9.5pt;'>{_inline_fmt(hc)}</th>"
                for hc in hdr_cells
            )
            trs = []
            for r_cells in body_rows:
                tds = "".join(
                    f"<td style='border:1px solid #475569; background:#FFFFFF; color:#0F172A; padding:6px 8px; text-align:left; font-size:9.5pt; line-height:1.5;'>{_inline_fmt(rc)}</td>"
                    for rc in r_cells
                )
                trs.append(f"<tr style='break-inside:avoid; page-break-inside:avoid;'>{tds}</tr>")
            out.append(
                "<table style='width:100%; border-collapse:collapse; margin:8px 0 10px 0; background:#FFFFFF;'>"
                f"<thead><tr style='break-inside:avoid; page-break-inside:avoid;'>{ths}</tr></thead>"
                f"<tbody>{''.join(trs)}</tbody></table>"
            )
            continue

        # 인용/강조 박스 (> ...)
        if s.startswith(">"):
            q_lines = []
            while i < n and raw_lines[i].strip().startswith(">"):
                q_lines.append(_inline_fmt(raw_lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append(
                "<div class='ai-print-callout' style='background:#F8FAFC; border:1px solid #CBD5E1; border-left:3.5px solid #0F2942; "
                "padding:8px 12px; margin:8px 0; color:#0F172A; font-size:10pt; line-height:1.6; break-inside:avoid; page-break-inside:avoid;'>"
                f"{'<br>'.join(q_lines)}</div>"
            )
            continue

        # 소제목 (#, ##, ###, ####)
        if s.startswith("#### "):
            out.append(f"<h4 style='margin:10px 0 4px 0; color:#0F2942; font-size:10.5pt; font-weight:700; break-after:avoid; page-break-after:avoid;'>{_inline_fmt(s[5:])}</h4>")
            i += 1
            continue
        if s.startswith("### "):
            out.append(f"<h3 style='margin:12px 0 5px 0; color:#0F2942; font-size:11pt; font-weight:800; border-left:3.5px solid #0F2942; padding-left:8px; break-after:avoid; page-break-after:avoid;'>{_inline_fmt(s[4:])}</h3>")
            i += 1
            continue
        if s.startswith("## "):
            out.append(f"<h2 style='margin:14px 0 6px 0; color:#0F2942; font-size:12pt; font-weight:800; border-bottom:1px solid #CBD5E1; padding-bottom:3px; break-after:avoid; page-break-after:avoid;'>{_inline_fmt(s[3:])}</h2>")
            i += 1
            continue
        if s.startswith("# "):
            out.append(f"<h2 style='margin:14px 0 6px 0; color:#0F2942; font-size:12.5pt; font-weight:800; border-bottom:1.5px solid #0F2942; padding-bottom:3px; break-after:avoid; page-break-after:avoid;'>{_inline_fmt(s[2:])}</h2>")
            i += 1
            continue

        # 불릿 리스트 (- / *)
        if s.startswith("- ") or s.startswith("* ") or s.startswith("• "):
            li_items = []
            while i < n and (raw_lines[i].strip().startswith("- ") or raw_lines[i].strip().startswith("* ") or raw_lines[i].strip().startswith("• ")):
                item_txt = raw_lines[i].strip()[2:].strip()
                li_items.append(f"<li style='margin:3px 0; color:#0F172A; font-size:10.5pt; line-height:1.65;'>{_inline_fmt(item_txt)}</li>")
                i += 1
            out.append(f"<ul style='margin:4px 0 8px 0; padding-left:20px;'>{''.join(li_items)}</ul>")
            continue

        # 번호 리스트 (1. ...)
        if re.match(r"^\d+\.\s+", s):
            ol_items = []
            while i < n and re.match(r"^\d+\.\s+", raw_lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", raw_lines[i].strip())
                ol_items.append(f"<li style='margin:3px 0; color:#0F172A; font-size:10.5pt; line-height:1.65;'>{_inline_fmt(item_txt)}</li>")
                i += 1
            out.append(f"<ol style='margin:4px 0 8px 0; padding-left:22px;'>{''.join(ol_items)}</ol>")
            continue

        # 일반 문단
        out.append(f"<p style='margin:4px 0 7px 0; color:#0F172A; font-size:10.5pt; line-height:1.65;'>{_inline_fmt(s)}</p>")
        i += 1

    return "".join(out)


def _build_ai_opinion_inner_html(qa_list, ai_ctx, include_footer=False):
    """전문 컨설팅 자문 의견서(A4 공문서) 단일 블록 HTML 생성 (무들여쓰기)."""
    c = ai_ctx or {}
    agency_info = c.get("agency_info") or {"name": c.get("agency_name") or "장기요양기관"}
    org_nm = html.escape(str(c.get("agency_name") or agency_info.get("name") or "장기요양기관"))
    fac_type = html.escape(str(c.get("facility_type") or ""))
    org_with_type = f"{org_nm} ({fac_type})" if fac_type else org_nm
    today_s = date.today().strftime("%Y년 %m월 %d일")

    qa_sections = []
    for idx_q, qa in enumerate(qa_list, 1):
        q_raw = str(qa.get("q", "") or "").strip()
        q_html = html.escape(q_raw).replace("\n", "<br>")
        atts = qa.get("atts") or []
        att_str = ""
        if atts:
            att_names = ", ".join(html.escape(str(a.get("name", "첨부파일"))) for a in atts)
            att_str = f"<div style='margin-top:5px; font-size:9pt; color:#475569;'>📎 첨부 검토자료: {att_names}</div>"
        q_prefix = f" ({idx_q})" if len(qa_list) > 1 else ""
        qa_sections.append(
            f"<div class='ai-print-query-box' style='background:#F8FAFC; border:1px solid #CBD5E1; border-left:3.5px solid #0F2942; "
            f"padding:10px 14px; margin:12px 0 14px 0; break-inside:avoid; page-break-inside:avoid;'>"
            f"<div style='font-size:10pt; font-weight:800; color:#0F2942; margin-bottom:4px; break-after:avoid; page-break-after:avoid;'>[질의 요지{q_prefix}]</div>"
            f"<div style='font-size:10.5pt; color:#0F172A; line-height:1.6;'>{q_html}{att_str}</div>"
            f"</div>"
            f"<div class='ai-print-opinion-body' style='color:#0F172A; font-size:10.5pt; line-height:1.65;'>"
            f"<div style='font-size:11pt; font-weight:800; color:#0F2942; margin:8px 0 8px 0; padding-bottom:4px; "
            f"border-bottom:1.5px solid #0F2942; break-after:avoid; page-break-after:avoid;'>[자문 검토 의견{q_prefix}]</div>"
            f"{_md_to_opinion_html(qa.get('a', ''))}"
            f"</div>"
        )

    header_html = (
        "<div class='ai-print-doc-header' style='margin-bottom:14px; break-inside:avoid; page-break-inside:avoid;'>"
        "<div style='font-size:8.8pt; font-weight:700; color:#475569; letter-spacing:0.4px; text-align:left; margin-bottom:6px;'>"
        "CARE INSIGHT CONSULTING · 장기요양기관 경영·회계·법무 자문 의견서</div>"
        "<h1 style='font-size:18pt; font-weight:900; color:#0F172A; text-align:center; margin:0 0 12px 0; "
        "padding-bottom:8px; border-bottom:2px solid #0F2942; letter-spacing:1.2px; break-after:avoid; page-break-after:avoid;'>"
        "장기요양기관 실무 자문 의견서</h1>"
        "<table style='width:100%; border-collapse:collapse; background:#FFFFFF; border:1px solid #334155; font-size:9.5pt;'>"
        "<tbody>"
        "<tr style='break-inside:avoid; page-break-inside:avoid;'>"
        "<th style='width:18%; border:1px solid #334155; background:#F1F5F9; color:#0F2942; font-weight:700; padding:6px 10px; text-align:left;'>자문 대상 기관</th>"
        f"<td style='width:38%; border:1px solid #334155; background:#FFFFFF; color:#0F172A; padding:6px 10px; text-align:left;'><strong>{org_with_type}</strong></td>"
        "<th style='width:16%; border:1px solid #334155; background:#F1F5F9; color:#0F2942; font-weight:700; padding:6px 10px; text-align:left;'>자문 일자</th>"
        f"<td style='width:28%; border:1px solid #334155; background:#FFFFFF; color:#0F172A; padding:6px 10px; text-align:left;'>{today_s}</td>"
        "</tr>"
        "<tr style='break-inside:avoid; page-break-inside:avoid;'>"
        "<th style='border:1px solid #334155; background:#F1F5F9; color:#0F2942; font-weight:700; padding:6px 10px; text-align:left;'>자문 담당</th>"
        "<td style='border:1px solid #334155; background:#FFFFFF; color:#0F172A; padding:6px 10px; text-align:left;'>케어인사이트(Care Insight) 컨설팅 · 대표 신동근</td>"
        "<th style='border:1px solid #334155; background:#F1F5F9; color:#0F2942; font-weight:700; padding:6px 10px; text-align:left;'>문서 분류</th>"
        "<td style='border:1px solid #334155; background:#FFFFFF; color:#0F172A; padding:6px 10px; text-align:left;'>경영·회계·인사 실무 자문</td>"
        "</tr>"
        "</tbody></table>"
        "</div>"
    )

    disclaimer_html = (
        "<div style='margin-top:14px; padding:7px 10px; background:#F8FAFC; border:1px solid #CBD5E1; "
        "font-size:8.8pt; color:#475569; line-height:1.45; break-inside:avoid; page-break-inside:avoid;'>"
        f"{html.escape(AI_CONSULT_DISCLAIMER)}</div>"
    )

    footer_block = ""
    if include_footer:
        raw_footer = build_official_footer_html(agency_info=agency_info, override_name=str(c.get("agency_name") or ""))
        footer_block = re.sub(r"\n\s+", "", raw_footer).strip()

    return f"{header_html}{''.join(qa_sections)}{disclaimer_html}{footer_block}"


def _build_ai_consult_a4_html(qa_list, ai_ctx):
    c = ai_ctx or {}
    agency_info = c.get("agency_info") or {"name": c.get("agency_name") or "장기요양기관"}
    inner = _build_ai_opinion_inner_html(qa_list, ai_ctx, include_footer=False)
    html_out = wrap_a4_html(inner, agency_info=agency_info, override_name=str(c.get("agency_name") or ""))
    return html_out.replace("A4 공식 문서 즉시 인쇄 (관공서·보관용)", "🖨️ 자문 의견서 A4 즉시 인쇄")

def _is_valid_ai_prompt(text):
    """빈 문자열이나 </div> 같은 HTML 태그 조각만 남은 잘못된 입력 차단."""
    raw = str(text or "").strip()
    if not raw:
        return False
    stripped = re.sub(r"<[^>]+>", "", raw).strip()
    return bool(stripped)

@st.dialog("✦ 케어인사이트 AI 장기요양 실무 자문", width="large")
def show_ai_consult_dialog(ai_ctx):
    c = ai_ctx or {}
    raw_hist = st.session_state.get("ai_chat_history")
    if raw_hist is None:
        raw_hist = list(st.session_state.get("ai_consult_history") or [])
    # 기존 세션에 잘못 저장된 빈 문자열 / </div> 태그 항목 자동 필터링
    clean_hist = [
        item for item in raw_hist
        if isinstance(item, dict) and _is_valid_ai_prompt(item.get("q", "")) and str(item.get("a", "")).strip()
    ]
    st.session_state["ai_chat_history"] = clean_hist

    if "active_qa_index" not in st.session_state:
        st.session_state["active_qa_index"] = (len(clean_hist) - 1) if clean_hist else None
    if "ai_consult_show_a4" not in st.session_state:
        st.session_state["ai_consult_show_a4"] = False
    if "ai_show_history_drawer" not in st.session_state:
        st.session_state["ai_show_history_drawer"] = False
    if "ai_direct_q_box" not in st.session_state:
        st.session_state["ai_direct_q_box"] = ""
    if "ai_uploader_nonce" not in st.session_state:
        st.session_state["ai_uploader_nonce"] = 0

    uploader_key = f"ai_file_uploader_{st.session_state['ai_uploader_nonce']}"

    def _start_new_question():
        st.session_state["active_qa_index"] = None
        st.session_state["ai_consult_show_a4"] = False
        st.session_state["ai_show_history_drawer"] = False
        st.session_state["ai_direct_q_box"] = ""

    def _toggle_history_drawer():
        st.session_state["ai_show_history_drawer"] = not bool(st.session_state.get("ai_show_history_drawer", False))

    def _submit_rec_question(q_text):
        q_clean = str(q_text or "").strip()
        if _is_valid_ai_prompt(q_clean):
            st.session_state["ai_pending_prompt"] = q_clean
            st.session_state["ai_pending_attachments"] = []
            st.session_state["ai_direct_q_box"] = ""
            st.session_state["ai_show_history_drawer"] = False

    def _submit_direct_question():
        q_val = str(st.session_state.get("ai_direct_q_box", "") or "").strip()
        raw_uploads = st.session_state.get(uploader_key)
        parsed_atts = _parse_uploaded_attachments(raw_uploads) if raw_uploads else []
        if not _is_valid_ai_prompt(q_val):
            q_val = ""
        if not q_val and parsed_atts:
            q_val = "첨부된 문서(또는 사진)의 핵심 내용을 판독하고, 관련 법령 및 실무 조치사항을 상세히 자문해 주세요."
        if _is_valid_ai_prompt(q_val):
            st.session_state["ai_pending_prompt"] = q_val
            st.session_state["ai_pending_attachments"] = parsed_atts
            st.session_state["ai_direct_q_box"] = ""
            st.session_state["ai_uploader_nonce"] = int(st.session_state.get("ai_uploader_nonce", 0)) + 1
            st.session_state["ai_show_history_drawer"] = False

    def _select_past_qa(idx_val):
        st.session_state["active_qa_index"] = idx_val
        st.session_state["ai_consult_show_a4"] = False
        st.session_state["ai_show_history_drawer"] = False

    def _clear_all_ai_history():
        st.session_state["ai_chat_history"] = []
        st.session_state["active_qa_index"] = None
        st.session_state["ai_consult_show_a4"] = False
        st.session_state["ai_show_history_drawer"] = False

    st.markdown(
        "<style>"
        "[class*='st-key-ai_hist_item_'] button { justify-content: flex-start !important; text-align: left !important; padding: 8px 13px !important; font-size: 13px !important; border-left: 3px solid #38bdf8 !important; border-radius: 9px !important; }"
        "[class*='st-key-ai_hist_item_'] button p { text-align: left !important; width: 100% !important; white-space: nowrap !important; overflow: hidden !important; text-overflow: ellipsis !important; }"
        ".st-key-btn_ai_new_q button, .st-key-btn_ai_consult_a4 button, .st-key-btn_ai_hist_toggle button { border-radius: 999px !important; background: rgba(30, 41, 59, 0.72) !important; border: 1px solid rgba(148, 163, 184, 0.28) !important; padding: 4px 12px !important; min-height: 32px !important; backdrop-filter: blur(8px); }"
        ".st-key-btn_ai_new_q button:hover, .st-key-btn_ai_consult_a4 button:hover, .st-key-btn_ai_hist_toggle button:hover { border-color: rgba(52, 211, 153, 0.55) !important; background: rgba(15, 61, 62, 0.55) !important; }"
        ".st-key-btn_ai_new_q button p, .st-key-btn_ai_consult_a4 button p, .st-key-btn_ai_hist_toggle button p { white-space: nowrap !important; font-size: 12px !important; font-weight: 600 !important; }"
        "[class*='st-key-ai_rec_q_'] button { border-radius: 14px !important; border: 1px solid rgba(148, 163, 184, 0.24) !important; background: linear-gradient(145deg, rgba(15,23,42,0.85), rgba(23,32,51,0.85)) !important; padding: 12px 14px !important; text-align: left !important; justify-content: flex-start !important; transition: all 0.18s ease !important; }"
        "[class*='st-key-ai_rec_q_'] button:hover { border-color: rgba(52, 211, 153, 0.65) !important; background: linear-gradient(145deg, rgba(15,61,62,0.55), rgba(14,116,144,0.35)) !important; transform: translateY(-1px); }"
        "[class*='st-key-ai_rec_q_'] button p { font-size: 13px !important; font-weight: 600 !important; color: #F1F5F9 !important; text-align: left !important; }"
        ".gem-answer-marker + div { border-radius: 16px !important; border: 1px solid rgba(148, 163, 184, 0.2) !important; background: linear-gradient(180deg, rgba(15,23,42,0.88) 0%, rgba(17,24,39,0.94) 100%) !important; padding: 20px 24px !important; }"
        ".gem-answer-marker + div p, .gem-answer-marker + div li { font-size: 15px !important; line-height: 1.72 !important; color: #E2E8F0 !important; }"
        ".gem-answer-marker + div h1, .gem-answer-marker + div h2, .gem-answer-marker + div h3, .gem-answer-marker + div h4 { color: #F8FAFC !important; margin-top: 14px !important; margin-bottom: 6px !important; }"
        ".gem-capsule-marker + div { border-radius: 20px !important; border: 1px solid rgba(148, 163, 184, 0.25) !important; background: linear-gradient(145deg, #0f172a 0%, #131d31 100%) !important; padding: 12px 16px 10px 16px !important; box-shadow: 0 8px 28px rgba(2, 6, 23, 0.45) !important; }"
        ".st-key-ai_direct_q_box textarea { background: transparent !important; border: none !important; box-shadow: none !important; color: #F8FAFC !important; font-size: 14.5px !important; line-height: 1.6 !important; padding: 4px 2px !important; }"
        ".st-key-ai_direct_q_box [data-baseweb='textarea'] { background: transparent !important; border: none !important; }"
        "[class*='st-key-ai_file_uploader_'] [data-testid='stFileUploaderDropzone'] { padding: 4px 10px !important; min-height: 36px !important; background: rgba(30, 41, 59, 0.62) !important; border: 1px dashed rgba(148, 163, 184, 0.32) !important; border-radius: 999px !important; display: flex !important; align-items: center !important; justify-content: flex-start !important; gap: 8px !important; }"
        "[class*='st-key-ai_file_uploader_'] [data-testid='stFileUploaderDropzoneInstructions'] { display: none !important; }"
        "[class*='st-key-ai_file_uploader_'] [data-testid='stFileUploaderDropzone'] button { font-size: 12px !important; padding: 3px 10px !important; border-radius: 999px !important; background: rgba(15, 61, 62, 0.7) !important; border: 1px solid rgba(52, 211, 153, 0.45) !important; color: #A7F3D0 !important; }"
        "[class*='st-key-ai_file_uploader_'] small { font-size: 11px !important; color: #64748B !important; }"
        ".st-key-btn_send_ai_question button { border-radius: 999px !important; min-height: 36px !important; font-weight: 700 !important; }"
        "@media screen { .ai-print-report { display: none !important; } }"
        "@media print {"
        " @page { size: A4 portrait; margin: 14mm 14mm 15mm 14mm; }"
        " html, body { background: #FFFFFF !important; margin: 0 !important; padding: 0 !important; height: auto !important; max-height: none !important; overflow: visible !important; }"
        " body:has(.ai-print-report) * { visibility: hidden !important; }"
        " body:has(.ai-print-report) > *:not(:has(.ai-print-report)),"
        " #root:has(.ai-print-report) > *:not(:has(.ai-print-report)),"
        " .stApp:has(.ai-print-report) > *:not(:has(.ai-print-report)),"
        " [data-testid='stAppViewContainer']:not(:has(.ai-print-report)),"
        " [data-testid='stSidebar'], [data-testid='stHeader'], [data-testid='stToolbar'], [data-testid='stDecoration'], [data-testid='stStatusWidget'], .stDeployButton,"
        " [data-baseweb='modal'] > div:not(:has(.ai-print-report)),"
        " div[role='dialog'] > div:not(:has(.ai-print-report)),"
        " div[role='dialog'] button[aria-label='Close'],"
        " div[role='dialog'] [data-testid='stElementContainer']:not(:has(.ai-print-report)),"
        " div[role='dialog'] [data-testid='stHorizontalBlock']:not(:has(.ai-print-report)),"
        " div[role='dialog'] [data-testid='stVerticalBlockBorderWrapper']:not(:has(.ai-print-report)) { display: none !important; }"
        " div[data-testid='stDialog'], div[role='dialog'], [data-baseweb='modal'], [data-baseweb='modal'] > div:has(.ai-print-report),"
        " div[role='dialog'] > div:has(.ai-print-report), div[role='dialog'] [data-testid='stVerticalBlock']:has(.ai-print-report) {"
        " position: static !important; inset: auto !important; display: block !important; width: 100% !important; max-width: 100% !important;"
        " height: auto !important; max-height: none !important; overflow: visible !important; margin: 0 !important; padding: 0 !important;"
        " background: #FFFFFF !important; border: none !important; box-shadow: none !important; transform: none !important; }"
        " .ai-print-report { visibility: visible !important; display: block !important; position: static !important; width: 100% !important;"
        " margin: 0 !important; padding: 0 !important; background: #FFFFFF !important; color: #0F172A !important;"
        " font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif !important; }"
        " .ai-print-report * { visibility: visible !important; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }"
        " .ai-print-report h1, .ai-print-report h2, .ai-print-report h3, .ai-print-report h4 { break-after: avoid !important; page-break-after: avoid !important; }"
        " .ai-print-report tr, .ai-print-report .ai-print-query-box, .ai-print-report .ai-print-callout, .ai-print-report .official-footer { break-inside: avoid !important; page-break-inside: avoid !important; }"
        " .ai-print-report .official-footer { margin-top: 20px !important; }"
        "}"
        "</style>",
        unsafe_allow_html=True,
    )

    hist = st.session_state.get("ai_chat_history") or []
    act_idx = st.session_state.get("active_qa_index")
    if act_idx is not None and (act_idx < 0 or act_idx >= len(hist)):
        act_idx = (len(hist) - 1) if hist else None
        st.session_state["active_qa_index"] = act_idx
    active_qa = hist[act_idx] if (act_idx is not None and hist) else None

    # ==========================================================================
    # [1단] 상단 슬림 헤더 바 (기관 상태 배지 + 글래스모피즘 필 버튼 3종)
    # ==========================================================================
    dir_ratio = float(c.get("direct_ratio_val") or 0.0)
    mand_ratio = float(c.get("mandatory_ratio_pct") or 0.0)
    hdr_l, hdr_b1, hdr_b2, hdr_b3 = st.columns([0.48, 0.16, 0.18, 0.18], vertical_alignment="center")
    with hdr_l:
        org_badge_html = (
            "<div style='display:flex; align-items:center; gap:6px; flex-wrap:wrap;'>"
            "<span style='font-size:12px; font-weight:600; color:#A7F3D0; background:rgba(16,185,129,0.14); "
            "border:1px solid rgba(52,211,153,0.36); border-radius:999px; padding:4px 12px; backdrop-filter:blur(6px);'>"
            f"🏥 {html.escape(str(c.get('agency_name') or '장기요양기관'))} · 인건비 {dir_ratio:.1f}%/{mand_ratio:.1f}%"
            "</span></div>"
        )
        st.markdown(org_badge_html, unsafe_allow_html=True)
    with hdr_b1:
        st.button("+ 새 질문", key="btn_ai_new_q", on_click=_start_new_question, use_container_width=True)
    with hdr_b2:
        is_a4_open = bool(st.session_state.get("ai_consult_show_a4", False))
        if st.button(
            "🖨️ 닫기" if is_a4_open else "🖨️ A4 인쇄",
            key="btn_ai_consult_a4",
            disabled=(active_qa is None),
            use_container_width=True,
        ):
            st.session_state["ai_consult_show_a4"] = not is_a4_open
    with hdr_b3:
        st.button(
            f"🗂️ 기록 ({len(hist)})",
            key="btn_ai_hist_toggle",
            on_click=_toggle_history_drawer,
            use_container_width=True,
        )

    api_key = _get_gemini_api_key()
    if not api_key:
        st.info(
            "🔑 **Gemini API 키가 아직 등록되지 않았습니다.**\n\n"
            "`Streamlit Cloud > Settings > Secrets`에 `GEMINI_API_KEY`를 등록하거나, "
            "아래 입력창에 키를 붙여넣고 **[즉시 연결]**을 누르면 지금 바로 AI 실무 자문을 사용하실 수 있습니다."
        )
        with st.form("ai_direct_key_form", clear_on_submit=False):
            kc1, kc2 = st.columns([0.76, 0.24], vertical_alignment="bottom")
            with kc1:
                direct_key_in = st.text_input(
                    "🔑 Gemini API 키 직접 입력 (AIza...)",
                    type="password",
                    placeholder="AIzaSy... 형식의 Gemini API 키 붙여넣기",
                    key="ai_dialog_direct_key",
                )
            with kc2:
                connect_clicked = st.form_submit_button("즉시 연결", type="primary", use_container_width=True)
        if connect_clicked:
            cleaned_k = str(direct_key_in or "").strip().strip('"').strip("'")
            if cleaned_k:
                st.session_state["user_gemini_api_key"] = cleaned_k
                api_key = cleaned_k
                st.success("✅ Gemini API 키가 연결되었습니다.")
            else:
                st.warning("유효한 Gemini API 키(AIza...)를 입력해 주세요.")
        if not api_key:
            return

    # 단일 활성 질문(Single-Turn) + 첨부파일 1회 소비 및 API 호출
    active_user_prompt = st.session_state.pop("ai_pending_prompt", None)
    pending_atts = st.session_state.pop("ai_pending_attachments", [])
    if active_user_prompt and _is_valid_ai_prompt(active_user_prompt):
        with st.spinner("✦ 케어인사이트 AI 수석 컨설턴트가 질문과 첨부자료를 심층 분석 중입니다..."):
            try:
                ans_txt, used_model = _call_gemini_consult(active_user_prompt, c, attachments=pending_atts)
                att_meta = [
                    {"name": a["name"], "ext": a.get("ext", ""), "thumb_b64": a.get("thumb_b64", "")}
                    for a in pending_atts
                ]
                st.session_state["ai_chat_history"].append({
                    "q": active_user_prompt,
                    "a": ans_txt,
                    "atts": att_meta,
                    "model": used_model,
                    "ts": datetime.now().strftime("%H:%M"),
                })
                hist = st.session_state["ai_chat_history"]
                act_idx = len(hist) - 1
                st.session_state["active_qa_index"] = act_idx
                active_qa = hist[act_idx]
                st.session_state["ai_consult_show_a4"] = False
            except Exception as e:
                st.error(f"AI 자문 응답을 생성하지 못했습니다. 잠시 후 다시 시도해 주세요. ({e})")

    # 상단 [기록 (N)] 토글 시 접이식 서랍 표시
    if st.session_state.get("ai_show_history_drawer", False):
        with st.container(border=True):
            hc_l, hc_r = st.columns([0.74, 0.26], vertical_alignment="center")
            with hc_l:
                st.markdown(
                    f"<div style='font-size:13px; font-weight:700; color:#F8FAFC;'>🗂️ 이전 자문 기록 ({len(hist)}건) "
                    f"<span style='font-size:11.5px; font-weight:400; color:#64748B;'>· 항목을 클릭하면 메인 화면으로 불러옵니다.</span></div>",
                    unsafe_allow_html=True,
                )
            with hc_r:
                if hist:
                    st.button("🗑️ 기록 전체 삭제", key="btn_ai_consult_clear", on_click=_clear_all_ai_history, use_container_width=True)
            if not hist:
                st.markdown("<div style='font-size:11.5px; color:#64748B;'>아직 저장된 자문 기록이 없습니다.</div>", unsafe_allow_html=True)
            else:
                for orig_idx in range(len(hist) - 1, -1, -1):
                    qa_item = hist[orig_idx]
                    is_cur = (orig_idx == act_idx)
                    raw_q = re.sub(r"\s+", " ", str(qa_item.get("q", "") or "")).strip()
                    short_q = (raw_q[:46].rstrip() + "...") if len(raw_q) > 46 else raw_q
                    att_tag = f" 📎{len(qa_item.get('atts') or [])}" if qa_item.get("atts") else ""
                    lbl = f"{'✅ ' if is_cur else ''}[{qa_item.get('ts', '')}] {short_q}{att_tag}"
                    st.button(
                        lbl,
                        key=f"ai_hist_item_{orig_idx}",
                        type=("primary" if is_cur else "secondary"),
                        on_click=_select_past_qa,
                        args=(orig_idx,),
                        use_container_width=True,
                    )

    # ==========================================================================
    # [2단] 중앙 메인 대화 캔버스 (초기 환영+4칩 OR 단일 Q&A 말풍선 + 보고서)
    # ==========================================================================
    if active_qa is None:
        welcome_html = (
            "<div style='text-align:center; padding:26px 14px 18px 14px;'>"
            "<div style='font-size:23px; font-weight:800; letter-spacing:-0.02em; "
            "background:linear-gradient(90deg,#6EE7B7,#93C5FD,#F5D08A); -webkit-background-clip:text; "
            "-webkit-text-fill-color:transparent; margin-bottom:8px;'>✦ 무엇을 도와드릴까요?</div>"
            "<div style='font-size:13px; color:#94A3B8; line-height:1.55;'>"
            "법령·회계·노무 질의나 공문·영수증·장부 사진을 첨부해 자문받으실 수 있습니다.</div>"
            "</div>"
        )
        st.markdown(welcome_html, unsafe_allow_html=True)
        for row_s in (0, 2):
            qcols = st.columns(2)
            for ci, idx_q in enumerate(range(row_s, row_s + 2)):
                btn_lbl, full_q = AI_RECOMMENDED_QUESTIONS[idx_q]
                with qcols[ci]:
                    st.button(
                        btn_lbl,
                        key=f"ai_rec_q_{idx_q}",
                        on_click=_submit_rec_question,
                        args=(full_q,),
                        use_container_width=True,
                    )
    else:
        if st.session_state.get("ai_consult_show_a4", False):
            components.html(_build_ai_consult_a4_html([active_qa], c), height=620, scrolling=True)

        # (1) 사용자 질문 말풍선 (무들여쓰기 단일 블록 HTML — </div> 노출 원천 차단)
        att_badges = []
        for am in (active_qa.get("atts") or []):
            nm_esc = html.escape(str(am.get("name", "첨부파일")))
            if am.get("thumb_b64"):
                att_badges.append(
                    f"<span style='display:inline-flex; align-items:center; gap:5px; background:rgba(15,23,42,0.75); "
                    f"border:1px solid rgba(148,163,184,0.35); border-radius:8px; padding:2px 7px; margin:4px 4px 0 0; "
                    f"font-size:11.5px; color:#E2E8F0;'><img src='{am['thumb_b64']}' style='width:22px; height:22px; "
                    f"object-fit:cover; border-radius:4px;'/>{nm_esc}</span>"
                )
            else:
                att_badges.append(
                    f"<span style='display:inline-block; background:rgba(15,23,42,0.75); border:1px solid rgba(148,163,184,0.35); "
                    f"border-radius:8px; padding:2px 8px; margin:4px 4px 0 0; font-size:11.5px; color:#A7F3D0;'>📄 {nm_esc}</span>"
                )
        att_row = f"<div style='margin-top:6px;'>{''.join(att_badges)}</div>" if att_badges else ""
        q_escaped = html.escape(str(active_qa.get("q", ""))).replace("\n", "<br>")
        bubble_html = (
            "<div style='display:flex; justify-content:flex-end; margin:10px 0 14px 0;'>"
            "<div style='max-width:84%; background:linear-gradient(135deg,#0f3d3e 0%,#164e63 100%); "
            "border:1px solid rgba(52,211,153,0.42); border-radius:18px 18px 4px 18px; padding:12px 16px; "
            "color:#F8FAFC; font-size:14.5px; line-height:1.62; box-shadow:0 4px 12px rgba(2,6,23,0.28);'>"
            f"{q_escaped}{att_row}"
            "</div></div>"
        )
        st.markdown(bubble_html, unsafe_allow_html=True)

        # (2) AI 상세 답변 (좌측 ✦ 시그니처 + 여유로운 20px 24px 보고서 본문 + 11.5px 보조 메타/면책)
        st.markdown("<div class='gem-answer-marker' style='display:none;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            ai_hdr_html = (
                "<div style='display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; "
                "padding-bottom:8px; border-bottom:1px solid rgba(148,163,184,0.18);'>"
                "<span style='font-size:14px; font-weight:800; color:#6EE7B7;'>✦ 케어인사이트 AI 수석 컨설턴트</span>"
                f"<span style='font-size:11.5px; color:#64748B;'>{html.escape(str(active_qa.get('ts', '')))} · {html.escape(str(active_qa.get('model', 'gemini')))}</span>"
                "</div>"
            )
            st.markdown(ai_hdr_html, unsafe_allow_html=True)
            st.markdown(active_qa["a"])
            disc_html = (
                "<div style='margin-top:14px; padding-top:8px; border-top:1px dashed rgba(148,163,184,0.24); "
                f"font-size:11.5px; color:#64748B; line-height:1.45;'>{html.escape(AI_CONSULT_DISCLAIMER)}</div>"
            )
            st.markdown(disc_html, unsafe_allow_html=True)

        # (3) 브라우저 직접 인쇄(Ctrl+P) 전용 A4 공식 자문 의견서 DOM (화면 숨김, 인쇄 시 1페이지 최상단 단독 출력)
        print_report_html = f"<div class='ai-print-report'>{_build_ai_opinion_inner_html([active_qa], c, include_footer=True)}</div>"
        st.markdown(print_report_html, unsafe_allow_html=True)

    # ==========================================================================
    # [3단] 하단 일체형 캡슐 입력창 (text_area + 하단 툴바: 좌측 컴팩트 파일첨부 / 우측 전송)
    # ==========================================================================
    st.markdown("<div class='gem-capsule-marker' style='margin-top:12px; display:none;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.text_area(
            "자문 질문 입력",
            height=88,
            placeholder="여기에 자문 내용을 입력하세요 (Enter로 줄바꿈, 첨부파일과 함께 질문 가능)...",
            key="ai_direct_q_box",
            label_visibility="collapsed",
        )
        tb_l, tb_r = st.columns([0.72, 0.28], vertical_alignment="center")
        with tb_l:
            up_files = st.file_uploader(
                "📎 파일 첨부",
                type=["png", "jpg", "jpeg", "webp", "pdf", "xlsx", "xls", "csv", "txt"],
                accept_multiple_files=True,
                key=uploader_key,
                label_visibility="collapsed",
            )
        with tb_r:
            st.button(
                "✦ 질문 전송",
                key="btn_send_ai_question",
                type="primary",
                on_click=_submit_direct_question,
                use_container_width=True,
            )

        if up_files:
            img_files = [f for f in up_files if str(f.name).lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
            doc_files = [f for f in up_files if f not in img_files]
            if img_files:
                tcols = st.columns(min(len(img_files), 4))
                for ti, imf in enumerate(img_files[:4]):
                    with tcols[ti]:
                        st.image(imf, width=84, caption=imf.name[:14])
            if doc_files:
                doc_badges = " · ".join(f"📄 {html.escape(df.name)}" for df in doc_files[:4])
                st.markdown(f"<div style='font-size:11.5px; color:#94A3B8; margin-top:4px;'>{doc_badges}</div>", unsafe_allow_html=True)

        st.markdown(
            "<div style='font-size:11.5px; color:#64748B; margin-top:6px; text-align:left;'>"
            "공문·영수증·근로계약서 사진·PDF·엑셀 첨부 가능 · Enter 줄바꿈</div>",
            unsafe_allow_html=True,
        )


def render_accounting_law_tab(agency_info=None, ai_ctx=None):
    ESSENTIAL_ANNEXES_8[2]["form_kind"] = "budget_form"
    ESSENTIAL_ANNEXES_8[6]["form_kind"] = "donation_form"
    ESSENTIAL_ANNEXES_8[7]["form_kind"] = "paystub_form"

    # 세션 상태 초기화
    if "law_search_scope" not in st.session_state:
        st.session_state["law_search_scope"] = "전체 (법령 + 판례)"
    if "law_briefing_chip" not in st.session_state:
        st.session_state["law_briefing_chip"] = None
    if "law_search_query" not in st.session_state:
        st.session_state["law_search_query"] = ""
    if "law_search_input_box" not in st.session_state:
        st.session_state["law_search_input_box"] = st.session_state["law_search_query"]
    if "law_selected_result_idx" not in st.session_state:
        st.session_state["law_selected_result_idx"] = None
    if "law_show_more_results" not in st.session_state:
        st.session_state["law_show_more_results"] = False
    if "selected_core_law" not in st.session_state:
        st.session_state["selected_core_law"] = None

    def _reset_law_search():
        st.session_state["law_briefing_chip"] = None
        st.session_state["law_search_query"] = ""
        st.session_state["law_search_input_box"] = ""
        st.session_state["law_selected_result_idx"] = None
        st.session_state["law_show_more_results"] = False

    def _close_briefing_card():
        st.session_state["law_briefing_chip"] = None

    def _toggle_briefing_chip(chip_kw):
        cur = st.session_state.get("law_briefing_chip")
        st.session_state["law_search_query"] = ""
        st.session_state["law_search_input_box"] = ""
        st.session_state["law_selected_result_idx"] = None
        st.session_state["law_show_more_results"] = False
        st.session_state["law_briefing_chip"] = None if (cur == chip_kw) else chip_kw

    def _execute_law_search():
        q_val = str(st.session_state.get("law_search_input_box", "") or "").strip()
        st.session_state["law_search_query"] = q_val
        st.session_state["law_briefing_chip"] = None
        st.session_state["law_selected_result_idx"] = None
        st.session_state["law_show_more_results"] = False

    def _close_search_detail():
        st.session_state["law_selected_result_idx"] = None

    def _close_core_law_detail():
        st.session_state["selected_core_law"] = None

    # ==========================================================================
    # [상단 메인] 🔍 국가 법령 · 판례 통합 검색기 (원클릭 핵심 브리핑 6선 + 상위 5건 정밀 검색)
    # ==========================================================================
    with st.container(border=True):
        th1, th2, th3 = st.columns([0.62, 0.19, 0.19], vertical_alignment="center")
        with th1:
            st.markdown('<div class="section-title" style="margin-bottom:4px;"><span class="section-num" style="background:linear-gradient(135deg,#0f3d3e,#134e4a); border:1px solid #10b981; color:#F5D08A;">🔍</span> 국가 법령 · 판례 통합 검색기</div>', unsafe_allow_html=True)
        with th2:
            if st.button(
                "✦ AI 실무 자문",
                key="btn_open_ai_consult_law_tab",
                type="primary",
                use_container_width=True,
            ):
                show_ai_consult_dialog(ai_ctx or st.session_state.get("live_ai_context") or {"agency_info": agency_info, "agency_name": (agency_info or {}).get("name", "")})
        with th3:
            st.button(
                "↩️ 검색 초기화",
                key="btn_reset_law_search_top",
                on_click=_reset_law_search,
                use_container_width=True,
            )

        search_scope = st.radio(
            "검색 대상 선택",
            ["전체 (법령 + 판례)", "📜 국가 법령·행정규칙", "⚖️ 대법원·하급심 판례"],
            horizontal=True,
            key="law_search_scope",
            label_visibility="collapsed",
        )

        # 대표 키워드 칩 (1줄 6개 고정) + 전문가형 좌측 정렬 검색 결과 목록 CSS
        st.markdown(
            """
            <style>
            .st-key-btn_reset_law_search_top button,
            .st-key-btn_reset_law_search_top button p,
            .st-key-btn_open_ai_consult_law_tab button,
            .st-key-btn_open_ai_consult_law_tab button p,
            .st-key-btn_open_ai_consult_top button,
            .st-key-btn_open_ai_consult_top button p {
                white-space: nowrap !important;
            }
            .law-chip-row-marker + div [data-testid="stButton"] button,
            .law-chip-row-marker + div [data-testid="stButton"] button p {
                white-space: nowrap !important;
                overflow: hidden !important;
                text-overflow: ellipsis !important;
                font-size: 13px !important;
                line-height: 1.25 !important;
            }
            [class*="st-key-law_res_card_"] button {
                justify-content: flex-start !important;
                text-align: left !important;
                padding: 11px 16px !important;
                font-size: 14px !important;
                font-weight: 500 !important;
                border-left: 3px solid #38bdf8 !important;
            }
            [class*="st-key-law_res_card_"] button p {
                text-align: left !important;
                width: 100% !important;
                white-space: nowrap !important;
                overflow: hidden !important;
                text-overflow: ellipsis !important;
            }
            [class*="st-key-law_res_card_prec_"] button {
                border-left: 3px solid #10b981 !important;
            }
            </style>
            <div class="law-chip-row-marker" style="display:none;"></div>
            """,
            unsafe_allow_html=True,
        )
        REC_CHIPS = ["인건비 지출비율", "기타전출금", "부당이득 환수", "인력배치·가산", "겸직·특수관계인", "퇴직적립금·노무"]
        active_chip = st.session_state.get("law_briefing_chip")
        chip_cols = st.columns(len(REC_CHIPS))
        for idx_c, chip_kw in enumerate(REC_CHIPS):
            is_chip_on = (active_chip == chip_kw)
            with chip_cols[idx_c]:
                st.button(
                    chip_kw,
                    key=f"law_chip_{idx_c}",
                    type=("primary" if is_chip_on else "secondary"),
                    on_click=_toggle_briefing_chip,
                    args=(chip_kw,),
                    use_container_width=True,
                )

        sq1, sq2 = st.columns([0.80, 0.20], vertical_alignment="bottom")
        with sq1:
            st.text_input(
                "법령·고시·판례 키워드 직접 검색",
                placeholder="예: 근로기준법, 헌법, 인력배치, 겸직, 허위청구, 퇴직금, 부당이득 징수 판례",
                key="law_search_input_box",
            )
        with sq2:
            st.button(
                "🔍 통합 검색",
                key="btn_run_law_search",
                type="primary",
                on_click=_execute_law_search,
                use_container_width=True,
            )

        # 1) 대표 키워드 칩 선택 시: [원클릭 핵심 브리핑 카드] 1장만 깔끔하게 출력
        if active_chip and active_chip in CORE_BRIEFING_CARDS_6:
            _render_core_briefing_card(active_chip, agency_info=agency_info, on_close_callback=_close_briefing_card)

        # 2) 직접 키워드 검색 시: 정확도 상위 5건 압축 표시 + 더 보기 토글 + 클릭 시 상세/재클릭 닫기
        active_query = str(st.session_state.get("law_search_query", "") or "").strip()
        if active_query:
            if ("기타전출금" in active_query) or ("전출금" in active_query):
                _render_core_briefing_card("기타전출금", agency_info=agency_info, on_close_callback=_reset_law_search)

            with st.spinner(f"'{active_query}' 국가 법령 및 대법원·하급심 판례를 정밀 조회 중..."):
                law_res = search_laws_and_rules_ranked(active_query) if search_scope in ("전체 (법령 + 판례)", "📜 국가 법령·행정규칙") else []
                prec_res = search_precedents_ranked(active_query) if search_scope in ("전체 (법령 + 판례)", "⚖️ 대법원·하급심 판례") else []

            if search_scope == "📜 국가 법령·행정규칙":
                combined = law_res
            elif search_scope == "⚖️ 대법원·하급심 판례":
                combined = prec_res
            else:
                # 전체 모드: 정확·접두 일치 기본 법령(예: 주택임대차보호법, 시행령) 최상단 고정 후 나머지 법령·판례 병합
                priority_laws = [x for x in law_res if x.get("score", 0) >= 850]
                law_rest = [x for x in law_res if x.get("score", 0) < 850]
                combined = list(priority_laws)
                max_len = max(len(law_rest), len(prec_res))
                for i in range(max_len):
                    if i < len(law_rest):
                        combined.append(law_rest[i])
                    if i < len(prec_res):
                        combined.append(prec_res[i])

            if not combined:
                st.warning(f"'{active_query}'에 대한 현행 법령·판례 검색 결과가 없습니다. 다른 핵심 키워드로 검색해 보세요.")
            else:
                total_cnt = len(combined)
                show_all = bool(st.session_state.get("law_show_more_results", False))
                visible_items = combined[:20] if show_all else combined[:5]
                st.caption(
                    f"🔍 **'{active_query}'** ({search_scope}) 검색 결과 총 **{total_cnt}건** 중 상위 **{len(visible_items)}건** 표시 "
                    f"— 카드를 클릭하면 원문이 열리며, **같은 카드를 한 번 더 클릭하면 닫힙니다.**"
                )

                cur_res_idx = st.session_state.get("law_selected_result_idx")
                if cur_res_idx is not None and (cur_res_idx < 0 or cur_res_idx >= len(visible_items)):
                    cur_res_idx = None
                    st.session_state["law_selected_result_idx"] = None

                for r_idx, it in enumerate(visible_items):
                    is_card_sel = (cur_res_idx == r_idx)
                    raw_title = re.sub(r"\s+", " ", str(it.get("title", "") or "")).strip()
                    short_title = (raw_title[:48].rstrip() + "...") if len(raw_title) > 48 else raw_title
                    if it["kind"] == "prec":
                        cno_part = f" · {it['case_no']}" if it.get("case_no") else ""
                        card_lbl = f"{'✅ ' if is_card_sel else ''}[판례 · {it['ef_date']}] {short_title} ({it['court']}{cno_part})"
                        btn_key = f"law_res_card_prec_{r_idx}"
                    else:
                        card_lbl = f"{'✅ ' if is_card_sel else ''}[{it['badge']}] {short_title} ({it['ef_date']})"
                        btn_key = f"law_res_card_law_{r_idx}"
                    if st.button(
                        card_lbl,
                        key=btn_key,
                        type=("primary" if is_card_sel else "secondary"),
                        use_container_width=True,
                    ):
                        st.session_state["law_selected_result_idx"] = None if is_card_sel else r_idx
                        st.rerun()

                if total_cnt > 5:
                    more_lbl = f"🔼 상위 5건만 간략히 보기" if show_all else f"+ 검색 결과 더 보기 (총 {total_cnt}건)"
                    if st.button(more_lbl, key="btn_law_toggle_more", use_container_width=True):
                        st.session_state["law_show_more_results"] = not show_all
                        st.rerun()

                picked_pos = st.session_state.get("law_selected_result_idx")
                if picked_pos is not None and 0 <= picked_pos < len(visible_items):
                    picked_obj = visible_items[picked_pos]
                    if picked_obj["kind"] == "prec":
                        _render_prec_detail_panel(
                            picked_obj,
                            close_key="btn_close_search_detail",
                            on_close_callback=_close_search_detail,
                            agency_info=agency_info,
                        )
                    else:
                        _render_law_detail_panel(
                            picked_obj,
                            highlight_kw=active_query,
                            close_key="btn_close_search_detail",
                            on_close_callback=_close_search_detail,
                            in_expander=False,
                        )

    # ==========================================================================
    # [하단 접이식 영역] 📚 장기요양기관 회계·감사 전용 실무 서고 (모두 기본 접힘)
    # ==========================================================================
    st.markdown(
        """
        <div style="margin:18px 0 10px 0; padding-top:12px; border-top:1px solid rgba(148,163,184,0.22);">
            <div style="font-size:15.5px; font-weight:800; color:#F5D08A; letter-spacing:-0.01em;">📚 장기요양기관 회계·감사 전용 실무 서고</div>
            <div style="font-size:12px; color:#94A3B8; margin-top:2px;">필요한 항목만 클릭해 펼쳐 보세요. (모든 서식·법령은 재클릭 시 닫힘 토글 지원)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # [접이식 1] 장기요양 회계·감사 필수 별표·별지 서식 8선 (실제 양식 출력 · A4 인쇄)
    with st.expander("📑 1. 장기요양 회계·감사 필수 별표·별지 서식 8선 (실제 양식 출력 · A4 인쇄)", expanded=False):
        st.caption("※ 버튼을 누르면 해당 별표·별지 서식의 실제 표준 양식 본문이 바로 화면에 출력되며, **이미 선택된 버튼을 한 번 더 클릭하면 닫힙니다.**")
        for row_s in (0, 4):
            c8 = st.columns(4)
            for ci, idx8 in enumerate(range(row_s, row_s + 4)):
                ax_item = ESSENTIAL_ANNEXES_8[idx8]
                is_sel = (st.session_state.get("law_annex8_idx") == idx8)
                with c8[ci]:
                    if st.button(ax_item["btn"], key=f"btn_annex8_{idx8}", type=("primary" if is_sel else "secondary"), use_container_width=True):
                        st.session_state["law_annex8_idx"] = None if is_sel else idx8
                        st.rerun()

        sel_ax8 = st.session_state.get("law_annex8_idx")
        if sel_ax8 is not None and 0 <= sel_ax8 < len(ESSENTIAL_ANNEXES_8):
            ax = ESSENTIAL_ANNEXES_8[sel_ax8]
            h1, h2, h3 = st.columns([0.52, 0.24, 0.24], vertical_alignment="center")
            with h1:
                st.markdown(f"**{ax['title']}**  \n<span style='color:#94A3B8; font-size:12px;'>근거: {ax['basis']}</span>", unsafe_allow_html=True)
            with h2:
                st.link_button("🔗 법령정보센터 원문 보기", ax["law_url"], use_container_width=True)
            with h3:
                if st.button("↩️ 닫기 · 원래 메뉴로", key="btn_annex8_close_back", use_container_width=True):
                    st.session_state["law_annex8_idx"] = None
                    st.rerun()
            components.html(_build_annex_a4_html(ax, agency_info), height=920, scrolling=True)

    # [접이식 2] 장기요양 회계·인사 핵심 법령·고시 6선 원문 조회 (조문 + 별표단위 · 토글 복귀)
    with st.expander("⚖️ 2. 장기요양 회계·인사 핵심 법령·고시 6선 원문 조회", expanded=False):
        st.caption("※ 클릭 시 국가법령정보센터(law.go.kr)에서 본문 조문과 별표·서식을 실시간 추출하며, **선택된 버튼을 한 번 더 클릭하면 닫힙니다.**")
        for row_start in (0, 3):
            cols6 = st.columns(3)
            for ci, idx_l in enumerate(range(row_start, row_start + 3)):
                lbl, kind, q_exact, focus_kws = ESSENTIAL_CARE_LAWS[idx_l]
                is_active = (st.session_state.get("selected_core_law") == idx_l)
                with cols6[ci]:
                    if st.button(lbl, key=f"btn_quick_law_{idx_l}", type=("primary" if is_active else "secondary"), use_container_width=True):
                        st.session_state["selected_core_law"] = None if is_active else idx_l
                        st.rerun()

        active_qidx = st.session_state.get("selected_core_law")
        if active_qidx is not None and 0 <= active_qidx < len(ESSENTIAL_CARE_LAWS):
            lbl, kind, q_exact, focus_kws = ESSENTIAL_CARE_LAWS[active_qidx]
            try:
                if kind == "law":
                    hits = search_laws(q_exact, search_scope="1", display="10")
                    hits = sorted(hits, key=lambda r: 0 if str(r.get("법령명한글", "")).strip() == q_exact else 1)
                    if hits:
                        h0 = hits[0]
                        picked_item = {
                            "kind": "law", "badge": "법령", "id": str(h0.get("법령일련번호", "")),
                            "title": str(h0.get("법령명한글", q_exact)), "dept": str(h0.get("소관부처명", "-")),
                            "ef_date": fmt_ymd(h0.get("시행일자")),
                        }
                        _render_law_detail_panel(
                            picked_item,
                            highlight_kw=focus_kws,
                            close_key="btn_close_core_law_detail",
                            on_close_callback=_close_core_law_detail,
                            in_expander=True,
                        )
                    else:
                        st.info(f"'{q_exact}' 검색 결과를 찾지 못했습니다.")
                else:
                    hits = search_admruls(q_exact, search_scope="1", display="10")
                    hits = [r for r in hits if "폐지" not in str(r.get("현행연혁구분", ""))]
                    hits = sorted(hits, key=lambda r: (0 if str(r.get("행정규칙명", "")).strip() == q_exact else 1, -int(str(r.get("시행일자", "0") or "0"))))
                    if hits:
                        h0 = hits[0]
                        picked_item = {
                            "kind": "admrul", "badge": str(h0.get("행정규칙종류", "고시")),
                            "id": str(h0.get("행정규칙일련번호", "") or h0.get("행정규칙ID", "")),
                            "title": str(h0.get("행정규칙명", q_exact)), "dept": str(h0.get("소관부처명", "-")),
                            "ef_date": fmt_ymd(h0.get("시행일자") or h0.get("발령일자")),
                        }
                        _render_law_detail_panel(
                            picked_item,
                            highlight_kw=focus_kws,
                            close_key="btn_close_core_law_detail",
                            on_close_callback=_close_core_law_detail,
                            in_expander=True,
                        )
                    else:
                        st.info(f"'{q_exact}' 고시 검색 결과를 찾지 못했습니다.")
            except Exception as e:
                ec1, ec2 = st.columns([0.78, 0.22], vertical_alignment="center")
                with ec2:
                    if st.button("↩️ 닫기 · 원래 메뉴로", key="btn_close_core_law_outer_err", use_container_width=True):
                        st.session_state["selected_core_law"] = None
                        st.rerun()
                law_error_box(e, f"https://www.law.go.kr/lsSc.do?query={q_exact}")

    # [접이식 3] 원장님 브리핑용 회계·감사 핵심 실무 요약 (예산 · 인건비 · 전출금 · 행정처분)
    with st.expander("📋 3. 원장님 브리핑용 회계·감사 핵심 실무 요약 (예산 · 인건비 · 전출금 · 행정처분)", expanded=False):
        sc_l, sc_r = st.columns(2)
        with sc_l:
            with st.container(border=True):
                st.markdown("##### ① 세입·세출 예산과목 구분 (별표 7·8 및 비급여 전용 금지)")
                st.markdown(
                    "- **세입(별표 7)**: 장기요양급여수입(공단부담금·본인부담금), 비급여수입(식재료비·상급침실료), 보조금·후원금수입 등으로 구분 기장합니다.\n"
                    "- **세출(별표 8)**: 인건비(급여·제수당·퇴직급여·사회보험부담금), 운영비, 사업비(생계비/식재료비), 재산조성비, 전출금 등으로 명확히 분리합니다.\n"
                    "- **비급여 전용 금지**: 수급자에게 징수한 **식재료비·간식비**는 100% 급식 목적(식자재 구매 등)으로만 집행해야 하며, 인건비·임대료·전출금 전용 시 행정처분 대상입니다."
                )
            with st.container(border=True):
                st.markdown("##### ③ 기타전출금 적법 집행 4대 요건 (지도점검 핵심)")
                st.markdown(
                    "1. **법정 인건비 의무비율 충족**: 고시 기준(공동생활가정 64.9%, 요양원 62.6%, 주간보호 49.4%, 방문요양 86.6%) 미달 시 집행 보류.\n"
                    "2. **전용 불가 재원 제외**: 비급여 식재료비·지정후원금·퇴직적립금은 전출 재원에서 반드시 제외.\n"
                    "3. **세출 예산 편성 및 품의 결재**: 연간 세출예산(`기타전출금`) 범위 내에서 지출 품의서(예산 잔액·지급 계좌 명시) 결재.\n"
                    "4. **운영위원회 사전 보고 및 회의록 보관**: 보고 안건서·회의록·참석자 서명부를 회계 철과 함께 5년 이상 보관."
                )
        with sc_r:
            with st.container(border=True):
                st.markdown("##### ② 직종별 인건비 의무비율 및 인정 범위 (고시 제11조의2)")
                st.markdown(
                    "- **의무 지출비율(급여비용 대비 직접인건비)**: 노인요양공동생활가정 **64.9%**, 요양원 **62.6%**, 주간보호 **49.4%**, 방문요양 **86.6%**.\n"
                    "- **인정 범위**: 직접 서비스 제공 종사자(요양보호사, 사회복지사, 간호(조무)사, 물리·작업치료사 등)의 급여, 제수당, 퇴직적립금, 기관부담 4대보험료.\n"
                    "- **주의사항**: 기관장(시설장) 급여는 대표자 본인·자녀·외부채용 여부와 무관하게 법정 인건비 실적에서 제외됩니다."
                )
            with st.container(border=True):
                st.markdown("##### ④ 현지조사 주요 부당청구·행정처분 기준 (환수·업무정지)")
                st.markdown(
                    "- **인력배치기준 위반(감산·환수)**: 월 기준근무시간 미달, 휴가·퇴사자 미신고, 겸직 위반 시 급여비용 감산 및 부당이득 전액 환수.\n"
                    "- **본인부담금 불법 면제·할인**: 노인장기요양보험법 위반으로 지정취소 또는 업무정지 + 과태료 대상.\n"
                    "- **허위·증량 청구**: 미제공 급여 청구, 입원·외박 기간 정상 청구 시 부당청구 비율에 따라 업무정지·지정취소 및 명단 공표."
                )

def _clean_prec_query(query):
    q = re.sub(r"판례", " ", str(query or ""))
    q = re.sub(r"[·,/|]+", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    return q or str(query or "").strip()

def search_precedents(query):
    cleaned = _clean_prec_query(query)
    if not cleaned:
        return []
    compact = cleaned.replace(" ", "")
    if re.fullmatch(r"\d{2,4}[가-힣]{1,3}\d+", compact):
        params = (("target", "prec"), ("nb", compact), ("sort", "ddes"), ("display", "20"))
        data = law_api_request("lawSearch.do", params)
        return _aslist(data.get("PrecSearch", {}).get("prec"))

    # 판례 본문·판시사항·판결요지 전체 검색(search=2) + 최신 선고일자순(sort=ddes) 강제 적용
    data = law_api_request(
        "lawSearch.do",
        (("target", "prec"), ("query", cleaned), ("search", "2"), ("sort", "ddes"), ("display", "20")),
    )
    items = _aslist(data.get("PrecSearch", {}).get("prec"))

    # 복합 키워드 0건 시 핵심 명사(또는 첫 두 단어)로 1회 자동 재검색(Fallback)
    if not items:
        tokens = [w for w in cleaned.split() if len(w) >= 2]
        fallback_q = ""
        if len(tokens) >= 3:
            fallback_q = " ".join(tokens[:2])
        elif len(tokens) == 2:
            fallback_q = max(tokens, key=len)
        if fallback_q and fallback_q != cleaned:
            data = law_api_request(
                "lawSearch.do",
                (("target", "prec"), ("query", fallback_q), ("search", "2"), ("sort", "ddes"), ("display", "20")),
            )
            items = _aslist(data.get("PrecSearch", {}).get("prec"))
    return items

@st.cache_data(ttl=86400, show_spinner=False)
def search_precedents_ranked(query):
    """판례 전문 검색(search=2, sort=ddes) 결과를 통합 검색 카드 표준 포맷으로 반환."""
    q = str(query or "").strip()
    if not q:
        return []
    try:
        raw_items = search_precedents(q)
    except Exception:
        return []
    out = []
    seen = set()
    for r in raw_items:
        pid = str(r.get("판례일련번호", "")).strip()
        if not pid or pid in seen:
            continue
        seen.add(pid)
        case_name = str(r.get("사건명", "")).strip() or "판례"
        case_no = str(r.get("사건번호", "")).strip()
        court = str(r.get("법원명", "")).strip() or "법원"
        raw_dt = str(r.get("선고일자", "") or "").strip()
        dt_int = int(re.sub(r"[^0-9]", "", raw_dt) or "0")
        out.append({
            "kind": "prec",
            "badge": "판례",
            "id": pid,
            "title": case_name,
            "case_no": case_no,
            "court": court,
            "dept": court,
            "ef_date": fmt_ymd(raw_dt),
            "dt_int": dt_int,
        })
    out.sort(key=lambda x: x["dt_int"], reverse=True)
    return out

def get_precedent_detail(prec_id):
    data = law_api_request("lawService.do", (("target", "prec"), ("ID", str(prec_id))))
    return data.get("PrecService", {})

def _build_prec_a4_html(item, detail, agency_info=None):
    org_nm = html.escape((agency_info or {}).get("name") or "장기요양기관")
    today_s = date.today().strftime("%Y년 %m월 %d일")
    case_title = html.escape(str(detail.get("사건명") or item.get("title") or "판례"))
    case_no = html.escape(str(detail.get("사건번호") or item.get("case_no") or "-"))
    court = html.escape(str(detail.get("법원명") or item.get("court") or "-"))
    judg_dt = html.escape(fmt_ymd(detail.get("선고일자") or item.get("ef_date")))
    holdings = clean_html_text(detail.get("판시사항") or "") or "판시사항 정보 없음"
    summary = clean_html_text(detail.get("판결요지") or "") or "판결요지 정보 없음"
    ref_laws = clean_html_text(detail.get("참조조문") or "") or "-"

    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title" style="font-size:clamp(16px, 1.75vw, 20px); white-space:nowrap; letter-spacing:-0.6px;">판례 핵심 요지 브리핑 ({case_no})</h1>
        <div class="doc-sub">{court} · 선고일 {judg_dt} · 국가법령정보센터 판례 원문 추출</div>
        <div class="doc-meta"><span>기관명: {org_nm}</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>출력일: {today_s}</span></div>
    </div>
    <div class="print-box">
        <h3>1. 사건 개요</h3>
        <table>
            <tr><th style="width:18%;">사건명</th><td colspan="3"><strong>{case_title}</strong></td></tr>
            <tr><th>사건번호</th><td style="width:32%;">{case_no}</td><th style="width:18%;">법원 / 선고일</th><td style="width:32%;">{court} ({judg_dt})</td></tr>
        </table>
    </div>
    <div class="print-box">
        <h3>2. 판시사항</h3>
        <div class="clause-box">{html.escape(holdings).replace(chr(10), '<br>')}</div>
    </div>
    <div class="print-box">
        <h3>3. 판결요지</h3>
        <div class="clause-box">{html.escape(summary).replace(chr(10), '<br>')}</div>
    </div>
    <div class="print-box">
        <h3>4. 참조조문</h3>
        <div class="clause-box">{html.escape(ref_laws).replace(chr(10), '<br>')}</div>
    </div>
    """
    html_out = wrap_a4_html(inner, agency_info=agency_info)
    return html_out.replace("A4 공식 문서 즉시 인쇄 (관공서·보관용)", "🖨️ 판례 요지 A4 즉시 인쇄")

def _render_prec_detail_panel(item, close_key="btn_close_prec_detail", on_close_callback=None, agency_info=None):
    oc = get_law_oc()
    html_link = f"{LAW_API_BASE}/lawService.do?OC={oc}&target=prec&ID={item['id']}&type=HTML"
    a4_key = f"show_prec_a4_{item['id']}"
    if a4_key not in st.session_state:
        st.session_state[a4_key] = False
    try:
        detail = get_precedent_detail(item["id"])
        case_title = str(detail.get("사건명") or item.get("title") or "판례")
        case_no = str(detail.get("사건번호") or item.get("case_no") or "-")
        court = str(detail.get("법원명") or item.get("court") or "-")
        judg_dt = fmt_ymd(detail.get("선고일자") or item.get("ef_date"))
        holdings = clean_html_text(detail.get("판시사항") or "")
        summary = clean_html_text(detail.get("판결요지") or "")
        ref_laws = clean_html_text(detail.get("참조조문") or "")
        ref_precs = clean_html_text(detail.get("참조판례") or "")
        full_body = clean_html_text(detail.get("판례내용") or "")

        hc1, hc2, hc3 = st.columns([0.58, 0.22, 0.20], vertical_alignment="center")
        with hc1:
            st.markdown(
                f"""
                <div class="bonus-bar bonus-none" style="margin:6px 0; padding:10px 14px;">
                    <div style="font-size:15px; font-weight:800; color:#F5D08A;">⚖️ [{html.escape(judg_dt)} · {html.escape(court)}] {html.escape(case_title)}</div>
                    <div style="font-size:12px; color:#94A3B8; margin-top:3px;">사건번호: <b>{html.escape(case_no)}</b> · 국가법령정보센터 판례 실시간 조회</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with hc2:
            is_a4_on = bool(st.session_state.get(a4_key, False))
            if st.button(
                "🖨️ A4 미리보기 닫기" if is_a4_on else "🖨️ 판례 요지 A4 인쇄",
                key=f"btn_prec_a4_{item['id']}",
                type=("primary" if is_a4_on else "secondary"),
                use_container_width=True,
            ):
                st.session_state[a4_key] = not is_a4_on
                st.rerun()
        with hc3:
            if st.button("↩️ 닫기", key=close_key, use_container_width=True):
                st.session_state[a4_key] = False
                if on_close_callback:
                    on_close_callback()
                st.rerun()

        st.link_button("🔗 국가법령정보센터 판례 원문 전체 보기", html_link)

        # 판시사항 · 판결요지 강조 박스
        st.markdown(
            f"""
            <div style="background:linear-gradient(145deg,#0f172a,#172033); border:1.5px solid rgba(245,158,11,0.45); border-radius:11px; padding:13px 16px; margin:8px 0;">
                <div style="font-size:13.5px; font-weight:800; color:#FDE68A; margin-bottom:6px;">📌 판시사항</div>
                <div style="font-size:12.8px; color:#E2E8F0; line-height:1.68; margin-bottom:12px;">{html.escape(holdings or '등록된 판시사항이 없습니다. 아래 판례 전문을 참고해 주세요.').replace(chr(10), '<br>')}</div>
                <div style="font-size:13.5px; font-weight:800; color:#6EE7B7; margin-bottom:6px; padding-top:8px; border-top:1px solid rgba(148,163,184,0.2);">⚖️ 판결요지</div>
                <div style="font-size:12.8px; color:#F1F5F9; line-height:1.7;">{html.escape(summary or '등록된 판결요지가 없습니다. 아래 판례 전문을 참고해 주세요.').replace(chr(10), '<br>')}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if ref_laws or ref_precs:
            ref_txt = ""
            if ref_laws:
                ref_txt += f"[참조조문]\n{ref_laws}\n\n"
            if ref_precs:
                ref_txt += f"[참조판례]\n{ref_precs}"
            _render_article_accordion_html("📚 참조조문 · 참조판례 보기", ref_txt.strip(), opened=False)
        if full_body:
            _render_article_accordion_html("📄 판례 전문 보기", full_body[:15000], opened=False)

        if st.session_state.get(a4_key, False):
            components.html(_build_prec_a4_html(item, detail, agency_info=agency_info), height=880, scrolling=True)
    except Exception as e:
        if close_key:
            ec1, ec2 = st.columns([0.80, 0.20])
            with ec2:
                if st.button("↩️ 닫기", key=f"{close_key}_err", use_container_width=True):
                    if on_close_callback:
                        on_close_callback()
                    st.rerun()
        law_error_box(e, html_link)

def law_error_box(err, fallback_url):
    st.warning(f"법령정보센터 API 응답을 가져오지 못했습니다. 잠시 후 다시 시도해 주세요. ({type(err).__name__})")
    st.link_button("🔗 국가법령정보센터에서 직접 보기", fallback_url)

@st.dialog("📜 법령 조회", width="large")
def law_dialog(query, exact=False):
    fallback = f"https://www.law.go.kr/lsSc.do?query={requests.utils.quote(query)}"
    try:
        results = search_laws(query)
    except Exception as e:
        law_error_box(e, fallback)
        return
    if not results:
        st.info(f"'{query}'에 해당하는 법령을 찾지 못했습니다.")
        st.link_button("🔗 국가법령정보센터에서 직접 검색", fallback)
        return
    if exact:
        results = sorted(results, key=lambda r: 0 if str(r.get("법령명한글", "")).strip() == query else 1)
    idx = 0
    if len(results) > 1:
        labels = [f"{n + 1}. {r.get('법령명한글', '')} · {r.get('법령구분명', '')} · 시행 {fmt_ymd(r.get('시행일자'))}" for n, r in enumerate(results)]
        idx = labels.index(st.selectbox("법령 선택", labels, key=f"law_sel_{query}"))
    chosen = results[idx]
    mst = chosen.get("법령일련번호")
    law_name = chosen.get("법령명한글", query)
    html_link = f"{LAW_API_BASE}/lawService.do?OC={get_law_oc()}&target=law&MST={mst}&type=HTML"
    try:
        detail = get_law_detail(mst)
    except Exception as e:
        law_error_box(e, html_link)
        return
    basic = detail.get("기본정보", {})
    st.subheader(law_name)
    st.caption(f"소관부처 {chosen.get('소관부처명', '-')} · 시행 {fmt_ymd(basic.get('시행일자') or chosen.get('시행일자'))} · 공포 {fmt_ymd(basic.get('공포일자') or chosen.get('공포일자'))} · {chosen.get('제개정구분명', '')}")
    lc1, lc2 = st.columns(2)
    with lc1:
        st.link_button("🔗 원문 보기 (법령정보센터)", html_link, use_container_width=True)
    with lc2:
        st.link_button("🔗 법령 페이지 열기", f"https://www.law.go.kr/법령/{requests.utils.quote(law_name)}", use_container_width=True)
    articles = [a for a in _aslist(detail.get("조문", {}).get("조문단위")) if a.get("조문여부") == "조문"]
    kw = st.text_input("🔎 조문 필터 (키워드·조 번호)", placeholder="예: 인력, 제31조, 환수", key=f"law_filter_{mst}").strip()
    rows = []
    for a in articles:
        no = str(a.get("조문번호", "")).strip()
        title = str(a.get("조문제목", "")).strip()
        body = article_to_text(a)
        label_match = re.match(r"^\s*(제\d+조(?:의\d+)?)", body)
        art_label = label_match.group(1) if label_match else f"제{no}조"
        if kw:
            kw_compact = kw.replace(" ", "")
            hit = kw in title or kw in body or (kw_compact.startswith("제") and art_label.startswith(kw_compact) and (len(art_label) == len(kw_compact) or not art_label[len(kw_compact)].isdigit()))
            if not hit:
                continue
        rows.append((art_label, title, body))
    st.caption(f"조문 {len(rows)}건 / 전체 {len(articles)}건" + (" · 상위 40건 표시" if len(rows) > 40 else ""))
    for art_label, title, body in rows[:40]:
        with st.expander(f"{art_label} {('(' + title + ')') if title else ''}", expanded=bool(kw) and len(rows) <= 3):
            st.markdown(body.replace("\n", "  \n"))

@st.dialog("⚖️ 판례 조회", width="large")
def prec_dialog(query):
    fallback = f"https://www.law.go.kr/precSc.do?query={requests.utils.quote(query)}"
    try:
        results = search_precedents(query)
    except Exception as e:
        law_error_box(e, fallback)
        return
    if not results:
        st.info(f"'{query}'에 해당하는 판례를 찾지 못했습니다.")
        st.link_button("🔗 국가법령정보센터에서 직접 검색", fallback)
        return
    st.caption(f"검색 결과 {len(results)}건 (최대 20건 표시)")
    table = pd.DataFrame([{
        "사건명": clean_html_text(r.get("사건명", "")),
        "사건번호": r.get("사건번호", ""),
        "선고일자": r.get("선고일자", ""),
        "법원명": r.get("법원명", ""),
    } for r in results])
    st.dataframe(table, hide_index=True, use_container_width=True, height=min(300, 38 + 35 * len(table)))
    labels = [f"{n + 1}. {r.get('사건번호', '')} · {r.get('법원명', '')} · {r.get('선고일자', '')} · {clean_html_text(r.get('사건명', ''))[:40]}" for n, r in enumerate(results)]
    picked_label = st.selectbox("상세 보기할 판례 선택", labels, index=None, placeholder="판례를 선택하세요", key=f"prec_sel_{query}")
    pick = labels.index(picked_label) if picked_label in labels else None
    if pick is None:
        return
    chosen = results[pick]
    prec_id = chosen.get("판례일련번호")
    html_link = f"{LAW_API_BASE}/lawService.do?OC={get_law_oc()}&target=prec&ID={prec_id}&type=HTML"
    try:
        detail = get_precedent_detail(prec_id)
    except Exception as e:
        law_error_box(e, html_link)
        return
    st.markdown("---")
    st.subheader(clean_html_text(detail.get("사건명") or chosen.get("사건명", ""))[:120])
    st.caption(f"{detail.get('법원명') or chosen.get('법원명', '')} · {detail.get('사건번호') or chosen.get('사건번호', '')} · 선고 {detail.get('선고일자') or chosen.get('선고일자', '')} · {detail.get('판결유형') or chosen.get('판결유형', '')}")
    st.link_button("🔗 판례 원문 보기 (국가법령정보센터)", html_link)
    summary = clean_html_text(detail.get("판시사항", ""))
    gist = clean_html_text(detail.get("판결요지", ""))
    st.markdown("**📌 판시사항**")
    st.markdown((summary or "등록된 판시사항이 없습니다.").replace("\n", "  \n"))
    st.markdown("**📝 판결요지**")
    st.markdown((gist or "등록된 판결요지가 없습니다.").replace("\n", "  \n"))
    refs = clean_html_text(detail.get("참조조문", ""))
    if refs:
        with st.expander("참조조문"):
            st.markdown(refs.replace("\n", "  \n"))

def render_law_popover():
    with st.popover("📜 법령·판례 조회", use_container_width=True):
        st.markdown("**📚 기본 관계법령**")
        for i in range(0, len(BASIC_LAWS), 2):
            cols = st.columns(2)
            for j, name in enumerate(BASIC_LAWS[i:i + 2]):
                with cols[j]:
                    if st.button(name, key=f"law_basic_{name}", use_container_width=True):
                        law_dialog(name, True)
        st.markdown("---")
        st.markdown("**🏛️ 일반 법령**")
        for i in range(0, len(COMMON_LAWS), 2):
            cols = st.columns(2)
            for j, name in enumerate(COMMON_LAWS[i:i + 2]):
                with cols[j]:
                    if st.button(name, key=f"law_common_{name}", use_container_width=True):
                        law_dialog(name, True)
        with st.form("law_keyword_form", border=False):
            law_kw = st.text_input("🔍 일반법령 키워드 검색", placeholder="법령명 또는 키워드")
            law_submit = st.form_submit_button("법령 검색", use_container_width=True)
        if law_submit:
            if law_kw.strip():
                law_dialog(law_kw.strip(), False)
            else:
                st.warning("검색어를 입력해 주세요.")
        st.markdown("---")
        st.markdown("**⚖️ 판례 검색**")
        for i in range(0, len(COMMON_PREC_KEYWORDS), 2):
            cols = st.columns(2)
            for j, name in enumerate(COMMON_PREC_KEYWORDS[i:i + 2]):
                with cols[j]:
                    if st.button(name, key=f"prec_kw_{name}", use_container_width=True):
                        prec_dialog(name)
        with st.form("prec_keyword_form", border=False):
            prec_kw = st.text_input("⚖️ 판례 키워드 검색", placeholder="키워드 또는 사건번호 (예: 2024두55723)")
            prec_submit = st.form_submit_button("판례 검색", use_container_width=True)
        if prec_submit:
            if prec_kw.strip():
                prec_dialog(prec_kw.strip())
            else:
                st.warning("검색어를 입력해 주세요.")

GRADE_CRITERIA_ROWS = [
    ("1등급", "95점 이상", "전적으로 다른 사람의 도움이 필요한 상태"),
    ("2등급", "75점 이상 ~ 95점 미만", "상당 부분 다른 사람의 도움이 필요한 상태"),
    ("3등급", "60점 이상 ~ 75점 미만", "부분적으로 다른 사람의 도움이 필요한 상태"),
    ("4등급", "51점 이상 ~ 60점 미만", "일정 부분 다른 사람의 도움이 필요한 상태"),
    ("5등급", "45점 이상 ~ 51점 미만", "치매환자 (노인장기요양보험법 시행령 제7조)"),
    ("인지지원등급", "45점 미만", "치매환자 (인지기능 유지·악화 방지)"),
]

FALLBACK_LAW_ARTICLES = {
    "노인장기요양보험법 시행령 제7조": (
        "제7조(장기요양등급의 판정기준) 법 제15조제2항에 따른 장기요양등급은 심신의 기능상태에 따라 "
        "일상생활에서 도움이 얼마나 필요한지를 지표화한 장기요양인정점수를 기준으로 다음과 같이 구분한다.\n"
        "1. 장기요양 1등급: 장기요양인정점수가 95점 이상인 자\n"
        "2. 장기요양 2등급: 장기요양인정점수가 75점 이상 95점 미만인 자\n"
        "3. 장기요양 3등급: 장기요양인정점수가 60점 이상 75점 미만인 자\n"
        "4. 장기요양 4등급: 장기요양인정점수가 51점 이상 60점 미만인 자\n"
        "5. 장기요양 5등급: 치매환자로서 장기요양인정점수가 45점 이상 51점 미만인 자\n"
        "6. 장기요양 인지지원등급: 치매환자로서 장기요양인정점수가 45점 미만인 자"
    ),
    "노인장기요양보험법 제15조": (
        "제15조(등급판정 등) ① 공단은 제14조에 따른 조사가 완료된 때에는 조사결과서, 신청서, 의사소견서, "
        "그 밖에 심의에 필요한 자료를 등급판정위원회에 제출하여야 한다.\n"
        "② 등급판정위원회는 신청인이 6개월 이상 동안 혼자서 일상생활을 수행하기 어렵다고 인정하는 경우 "
        "심신상태 및 장기요양이 필요한 정도 등 대통령령으로 정하는 등급판정기준에 따라 장기요양급여를 받을 자(수급자)로 판정한다."
    ),
}

def grade_facility_eligibility(grade, facility_type):
    if facility_type in ["요양원", "노인요양공동생활가정"]:
        if grade in ["1등급", "2등급"]:
            return ("✅ 입소 가능 (시설급여)", "ok")
        if grade in ["3등급", "4등급", "5등급"]:
            return ("⚠️ 조건부 입소 (예외 인정 시)", "warn")
        if grade == "인지지원등급":
            return ("❌ 입소 불가 (주간보호 권장)", "no")
        return ("❌ 장기요양급여 대상 외", "no")
    if facility_type == "주간보호":
        if grade in ["1등급", "2등급", "3등급", "4등급", "5등급", "인지지원등급"]:
            return ("✅ 이용 가능 (주야간보호)", "ok")
        return ("❌ 장기요양급여 대상 외", "no")
    # 방문요양
    if grade in ["1등급", "2등급", "3등급", "4등급"]:
        return ("✅ 이용 가능 (방문요양)", "ok")
    if grade == "5등급":
        return ("✅ 이용 가능 (인지활동형 중심)", "ok")
    if grade == "인지지원등급":
        return ("⚠️ 일반 방문요양 불가 (주간보호)", "warn")
    return ("❌ 장기요양급여 대상 외", "no")

def fetch_specific_law_article(law_name, article_no):
    results = search_laws(law_name)
    if not results:
        raise RuntimeError(f"{law_name} 검색 결과 없음")
    results = sorted(results, key=lambda r: 0 if str(r.get("법령명한글", "")).strip() == law_name else 1)
    chosen = results[0]
    mst = chosen.get("법령일련번호")
    detail = get_law_detail(mst)
    basic = detail.get("기본정보", {})
    articles = [a for a in _aslist(detail.get("조문", {}).get("조문단위")) if a.get("조문여부") == "조문"]
    matched = [a for a in articles if str(a.get("조문번호", "")).strip() == str(article_no)]
    if not matched:
        raise RuntimeError(f"제{article_no}조를 찾지 못했습니다")
    body = "\n\n".join(article_to_text(a) for a in matched)
    html_link = f"{LAW_API_BASE}/lawService.do?OC={get_law_oc()}&target=law&MST={mst}&type=HTML"
    return {
        "law_name": chosen.get("법령명한글", law_name),
        "ef_date": fmt_ymd(basic.get("시행일자") or chosen.get("시행일자")),
        "body": body,
        "link": html_link,
    }

def render_grade_law_articles_inline():
    targets = [
        ("노인장기요양보험법 시행령", "7", "노인장기요양보험법 시행령 제7조", "https://www.law.go.kr/법령/노인장기요양보험법시행령"),
        ("노인장기요양보험법", "15", "노인장기요양보험법 제15조", "https://www.law.go.kr/법령/노인장기요양보험법"),
    ]
    for law_name, art_no, fallback_key, fallback_url in targets:
        try:
            res = fetch_specific_law_article(law_name, art_no)
            with st.expander(f"📜 {res['law_name']} 제{art_no}조 (시행 {res['ef_date']} · 실시간 원문)", expanded=True):
                st.markdown(res["body"].replace("\n", "  \n"))
                st.link_button(f"🔗 {res['law_name']} 원문 보기", res["link"])
        except Exception as e:
            with st.expander(f"📜 {fallback_key} (API 지연으로 기본 요약 표시 · {type(e).__name__})", expanded=True):
                st.markdown(FALLBACK_LAW_ARTICLES[fallback_key].replace("\n", "  \n"))
                st.link_button(f"🔗 {law_name} 국가법령정보센터 바로가기", fallback_url)

@st.dialog("⚖️ 등급판정 근거 법령 실시간 조회", width="large")
def show_grade_law_dialog():
    st.caption("국가법령정보센터 Open API (law.go.kr) 실시간 연동 · 시행령 제7조 & 법 제15조")
    render_grade_law_articles_inline()

LTC_BODY_ITEMS = [
    "옷 벗고 입기", "세수하기", "양치질하기", "목욕하기",
    "식사하기", "체위변경하기", "일어나 앉기", "옮겨 앉기",
    "방 밖으로 나오기", "화장실 사용하기", "대변 조절하기", "소변 조절하기",
]
LTC_COG_ITEMS = [
    "단기 기억장애", "날짜 불인지", "장소 불인지", "나이·생년월일 불인지",
    "지시 불이행", "상황 판단력 저하", "의사소통 장애",
]
LTC_BEH_ITEMS = [
    "망상", "환각", "슬픔·우울", "수면장애·밤낮 바뀜",
    "도움 저항", "배회·서성거림", "길 잃음", "폭언·폭행",
    "밖으로 나가려 함", "물건 망가뜨림", "의미 없는 행동",
    "물건 감춤·돈 계산 착오", "부적절한 옷 입기", "대소변 불결행위",
]
LTC_NURSE_ITEMS = [
    "기관지 절개관 간호", "흡인(석션)", "산소요법", "욕창 간호",
    "경관 영양(콧줄·위루관)", "암성 통증 간호", "도뇨 관리(소변줄)",
    "장루 간호", "투석 간호",
]
LTC_REHAB_MOTOR_ITEMS = [
    "오른쪽 상지", "왼쪽 상지", "오른쪽 하지", "왼쪽 하지",
]
LTC_REHAB_JOINT_ITEMS = [
    "어깨관절", "팔꿈치관절", "손목·수지관절", "고관절", "무릎관절", "발목관절",
]

LTC_BODY_OPTS = ["자립(0)", "부분도움(1)", "완전도움(2)"]
LTC_MOTOR_OPTS = ["정상(0)", "불완전마비(1)", "완전마비(2)"]
LTC_JOINT_OPTS = ["제한없음(0)", "한쪽 제한(1)", "양쪽 제한(2)"]

LTC_BODY_VAL = {"자립(0)": 0, "부분도움(1)": 1, "완전도움(2)": 2}
LTC_MOTOR_VAL = {"정상(0)": 0, "불완전마비(1)": 1, "완전마비(2)": 2}
LTC_JOINT_VAL = {"제한없음(0)": 0, "한쪽 제한(1)": 1, "양쪽 제한(2)": 2}

def _apply_52_preset(key_prefix, preset_name):
    # Initialize all 52 items to 0 / False first
    for i in range(len(LTC_BODY_ITEMS)):
        st.session_state[f"{key_prefix}_b_{i}"] = LTC_BODY_OPTS[0]
    for i in range(len(LTC_COG_ITEMS)):
        st.session_state[f"{key_prefix}_c_{i}"] = False
    for i in range(len(LTC_BEH_ITEMS)):
        st.session_state[f"{key_prefix}_h_{i}"] = False
    for i in range(len(LTC_NURSE_ITEMS)):
        st.session_state[f"{key_prefix}_n_{i}"] = False
    for i in range(len(LTC_REHAB_MOTOR_ITEMS)):
        st.session_state[f"{key_prefix}_rm_{i}"] = LTC_MOTOR_OPTS[0]
    for i in range(len(LTC_REHAB_JOINT_ITEMS)):
        st.session_state[f"{key_prefix}_rj_{i}"] = LTC_JOINT_OPTS[0]
    st.session_state[f"{key_prefix}_dementia"] = False

    if preset_name == "reset":
        return

    if preset_name == "grade5":
        # 초기 치매(5등급) 예시: 인지·행동 저하 중심 + 경도 신체 도움 + 치매 진단
        for idx in [0, 1, 2, 4, 6, 7, 8, 9, 11]:
            st.session_state[f"{key_prefix}_b_{idx}"] = LTC_BODY_OPTS[1]
        st.session_state[f"{key_prefix}_b_3"] = LTC_BODY_OPTS[2]  # 목욕하기 완전도움
        for idx in [0, 1, 2, 3, 5, 6]:
            st.session_state[f"{key_prefix}_c_{idx}"] = True
        for idx in [2, 3, 5, 6, 8, 11, 12]:
            st.session_state[f"{key_prefix}_h_{idx}"] = True
        for idx in [0, 4]:
            st.session_state[f"{key_prefix}_rj_{idx}"] = LTC_JOINT_OPTS[1]
        st.session_state[f"{key_prefix}_dementia"] = True

    elif preset_name == "grade3":
        # 중등도 거동불편(3등급) 예시: 일상생활 부분·완전도움 + 일부 간호·재활
        for idx in [0, 3, 5, 8, 9, 11]:
            st.session_state[f"{key_prefix}_b_{idx}"] = LTC_BODY_OPTS[2]
        for idx in [1, 2, 4, 6, 7, 10]:
            st.session_state[f"{key_prefix}_b_{idx}"] = LTC_BODY_OPTS[1]
        for idx in [0, 1, 5, 6]:
            st.session_state[f"{key_prefix}_c_{idx}"] = True
        for idx in [2, 3, 4, 5, 11]:
            st.session_state[f"{key_prefix}_h_{idx}"] = True
        for idx in [3, 6, 2]:
            st.session_state[f"{key_prefix}_n_{idx}"] = True
        for idx in [0, 1, 2, 3]:
            st.session_state[f"{key_prefix}_rm_{idx}"] = LTC_MOTOR_OPTS[1]
        for idx in [0, 3, 4, 5]:
            st.session_state[f"{key_prefix}_rj_{idx}"] = LTC_JOINT_OPTS[1]
        st.session_state[f"{key_prefix}_rj_4"] = LTC_JOINT_OPTS[2]
        st.session_state[f"{key_prefix}_rj_3"] = LTC_JOINT_OPTS[2]
        st.session_state[f"{key_prefix}_dementia"] = False

    elif preset_name == "grade12":
        # 중증 와상·간호(1~2등급) 예시: 전 항목 완전도움 + 전문 간호처치 + 마비·관절구축
        for i in range(len(LTC_BODY_ITEMS)):
            st.session_state[f"{key_prefix}_b_{i}"] = LTC_BODY_OPTS[2]
        for idx in [0, 1, 2, 4, 5, 6]:
            st.session_state[f"{key_prefix}_c_{idx}"] = True
        for idx in [2, 3, 4, 10, 13]:
            st.session_state[f"{key_prefix}_h_{idx}"] = True
        for idx in [1, 3, 4, 6]:  # 흡인, 욕창, 경관영양, 도뇨
            st.session_state[f"{key_prefix}_n_{idx}"] = True
        for idx in [0, 1, 2]:
            st.session_state[f"{key_prefix}_rm_{idx}"] = LTC_MOTOR_OPTS[2]
        st.session_state[f"{key_prefix}_rm_3"] = LTC_MOTOR_OPTS[1]
        for idx in [0, 3, 4]:
            st.session_state[f"{key_prefix}_rj_{idx}"] = LTC_JOINT_OPTS[2]
        for idx in [1, 2, 5]:
            st.session_state[f"{key_prefix}_rj_{idx}"] = LTC_JOINT_OPTS[1]
        st.session_state[f"{key_prefix}_dementia"] = True

def _calc_52_scores(key_prefix):
    body_vals = [LTC_BODY_VAL.get(st.session_state.get(f"{key_prefix}_b_{i}", LTC_BODY_OPTS[0]), 0) for i in range(len(LTC_BODY_ITEMS))]
    cog_vals = [1 if st.session_state.get(f"{key_prefix}_c_{i}", False) else 0 for i in range(len(LTC_COG_ITEMS))]
    beh_vals = [1 if st.session_state.get(f"{key_prefix}_h_{i}", False) else 0 for i in range(len(LTC_BEH_ITEMS))]
    nurse_vals = [1 if st.session_state.get(f"{key_prefix}_n_{i}", False) else 0 for i in range(len(LTC_NURSE_ITEMS))]
    motor_vals = [LTC_MOTOR_VAL.get(st.session_state.get(f"{key_prefix}_rm_{i}", LTC_MOTOR_OPTS[0]), 0) for i in range(len(LTC_REHAB_MOTOR_ITEMS))]
    joint_vals = [LTC_JOINT_VAL.get(st.session_state.get(f"{key_prefix}_rj_{i}", LTC_JOINT_OPTS[0]), 0) for i in range(len(LTC_REHAB_JOINT_ITEMS))]
    has_dementia = bool(st.session_state.get(f"{key_prefix}_dementia", False))

    sum_body = sum(body_vals)
    cnt_body = sum(1 for v in body_vals if v > 0)
    sum_cog = sum(cog_vals)
    sum_beh = sum(beh_vals)
    sum_nurse = sum(nurse_vals)
    sum_rehab = sum(motor_vals) + sum(joint_vals)
    cnt_rehab = sum(1 for v in motor_vals + joint_vals if v > 0)

    s_body = round((sum_body / 24.0) * 42.0, 1)
    s_cog = round((sum_cog / 7.0) * 15.0, 1)
    s_beh = round((sum_beh / 14.0) * 18.0, 1)
    s_nurse = round((sum_nurse / 9.0) * 15.0, 1)
    s_rehab = round((sum_rehab / 20.0) * 10.0, 1)

    ratios = (sum_body / 24.0, sum_cog / 7.0, sum_beh / 14.0, sum_nurse / 9.0, sum_rehab / 20.0)
    active_domains = sum(1 for r in ratios if r >= 0.35)
    severe_domains = sum(1 for r in ratios if r >= 0.65)
    nurse_bonus = 6.0 if sum_nurse >= 4 else (4.0 if sum_nurse >= 3 else (2.0 if sum_nurse >= 2 else 0.0))
    synergy = round(max(0, active_domains - 2) * 2.5 + severe_domains * 2.5 + nurse_bonus, 1)

    est_score = min(100.0, round(s_body + s_cog + s_beh + s_nurse + s_rehab + synergy, 1))
    if est_score >= 95.0:
        est_grade = "1등급"
    elif est_score >= 75.0:
        est_grade = "2등급"
    elif est_score >= 60.0:
        est_grade = "3등급"
    elif est_score >= 51.0:
        est_grade = "4등급"
    elif est_score >= 45.0 and has_dementia:
        est_grade = "5등급"
    elif has_dementia:
        est_grade = "인지지원등급"
    else:
        est_grade = "등급 외 (미인정)"

    return {
        "cnt_body": cnt_body, "s_body": s_body,
        "cnt_cog": sum_cog, "s_cog": s_cog,
        "cnt_beh": sum_beh, "s_beh": s_beh,
        "cnt_nurse": sum_nurse, "s_nurse": s_nurse,
        "cnt_rehab": cnt_rehab, "s_rehab": s_rehab,
        "synergy": synergy, "est_score": est_score,
        "est_grade": est_grade, "has_dementia": has_dementia,
    }

def render_52_item_simulator(facility_type, key_prefix="gsim52_main"):
    init_flag = f"{key_prefix}_initialized"
    if not st.session_state.get(init_flag, False):
        _apply_52_preset(key_prefix, "grade3")
        st.session_state[init_flag] = True

    # 상단 원클릭 상태 프리셋 버튼 4종 (on_click 콜백으로 팝업 닫힘 없이 즉시 반영)
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        st.button("🔄 전체 초기화", key=f"{key_prefix}_pre_reset", use_container_width=True, on_click=_apply_52_preset, args=(key_prefix, "reset"))
    with p2:
        st.button("🧠 초기치매 (5등급)", key=f"{key_prefix}_pre_g5", use_container_width=True, on_click=_apply_52_preset, args=(key_prefix, "grade5"))
    with p3:
        st.button("🦯 거동불편 (3등급)", key=f"{key_prefix}_pre_g3", use_container_width=True, on_click=_apply_52_preset, args=(key_prefix, "grade3"))
    with p4:
        st.button("🛏️ 중증와상 (1~2등급)", key=f"{key_prefix}_pre_g12", use_container_width=True, on_click=_apply_52_preset, args=(key_prefix, "grade12"))

    # 영역별 Expander 제목을 고정하여 항목 클릭 시 절대 접히지 않도록 처리
    sc_now = _calc_52_scores(key_prefix)

    # ① 신체기능영역 (12항목)
    with st.expander("① 신체기능영역 (12항목 · 만점 42점)", expanded=False):
        bc1, bc2 = st.columns(2)
        for i, item in enumerate(LTC_BODY_ITEMS):
            with (bc1 if i % 2 == 0 else bc2):
                st.selectbox(item, LTC_BODY_OPTS, key=f"{key_prefix}_b_{i}")
        sc_live = _calc_52_scores(key_prefix)
        st.markdown(f'<div style="margin-top:6px; padding:6px 10px; border-radius:6px; background:rgba(30,58,138,0.35); border:1px solid rgba(96,165,250,0.35); font-size:12px; color:#BFDBFE;">▸ 신체기능영역 소계: 도움 필요 <b>{sc_live["cnt_body"]}/12항목</b> · 환산 <b>{sc_live["s_body"]:.1f} / 42.0점</b></div>', unsafe_allow_html=True)

    # ② 인지기능영역 (7항목)
    with st.expander("② 인지기능영역 (7항목 · 만점 15점)", expanded=False):
        cc1, cc2 = st.columns(2)
        for i, item in enumerate(LTC_COG_ITEMS):
            with (cc1 if i % 2 == 0 else cc2):
                st.checkbox(item, key=f"{key_prefix}_c_{i}")
        sc_live = _calc_52_scores(key_prefix)
        st.markdown(f'<div style="margin-top:6px; padding:6px 10px; border-radius:6px; background:rgba(30,58,138,0.35); border:1px solid rgba(96,165,250,0.35); font-size:12px; color:#BFDBFE;">▸ 인지기능영역 소계: 해당 <b>{sc_live["cnt_cog"]}/7항목</b> · 환산 <b>{sc_live["s_cog"]:.1f} / 15.0점</b></div>', unsafe_allow_html=True)

    # ③ 행동변화영역 (14항목)
    with st.expander("③ 행동변화영역 (14항목 · 만점 18점)", expanded=False):
        hc1, hc2 = st.columns(2)
        for i, item in enumerate(LTC_BEH_ITEMS):
            with (hc1 if i % 2 == 0 else hc2):
                st.checkbox(item, key=f"{key_prefix}_h_{i}")
        sc_live = _calc_52_scores(key_prefix)
        st.markdown(f'<div style="margin-top:6px; padding:6px 10px; border-radius:6px; background:rgba(30,58,138,0.35); border:1px solid rgba(96,165,250,0.35); font-size:12px; color:#BFDBFE;">▸ 행동변화영역 소계: 해당 <b>{sc_live["cnt_beh"]}/14항목</b> · 환산 <b>{sc_live["s_beh"]:.1f} / 18.0점</b></div>', unsafe_allow_html=True)

    # ④ 간호처치영역 (9항목 - 최근 2주간)
    with st.expander("④ 간호처치영역 (9항목 · 최근 2주 · 만점 15점)", expanded=False):
        nc1, nc2 = st.columns(2)
        for i, item in enumerate(LTC_NURSE_ITEMS):
            with (nc1 if i % 2 == 0 else nc2):
                st.checkbox(item, key=f"{key_prefix}_n_{i}")
        sc_live = _calc_52_scores(key_prefix)
        st.markdown(f'<div style="margin-top:6px; padding:6px 10px; border-radius:6px; background:rgba(30,58,138,0.35); border:1px solid rgba(96,165,250,0.35); font-size:12px; color:#BFDBFE;">▸ 간호처치영역 소계: 해당 <b>{sc_live["cnt_nurse"]}/9항목</b> · 환산 <b>{sc_live["s_nurse"]:.1f} / 15.0점</b></div>', unsafe_allow_html=True)

    # ⑤ 재활영역 (10항목: 운동장애 4 + 관절제한 6)
    with st.expander("⑤ 재활영역 (10항목 · 운동 4 + 관절 6 · 만점 10점)", expanded=False):
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:4px;">▸ 운동장애 (4항목)</div>', unsafe_allow_html=True)
        mc1, mc2 = st.columns(2)
        for i, item in enumerate(LTC_REHAB_MOTOR_ITEMS):
            with (mc1 if i % 2 == 0 else mc2):
                st.selectbox(item, LTC_MOTOR_OPTS, key=f"{key_prefix}_rm_{i}")
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin:8px 0 4px 0;">▸ 관절제한 (6항목)</div>', unsafe_allow_html=True)
        jc1, jc2 = st.columns(2)
        for i, item in enumerate(LTC_REHAB_JOINT_ITEMS):
            with (jc1 if i % 2 == 0 else jc2):
                st.selectbox(item, LTC_JOINT_OPTS, key=f"{key_prefix}_rj_{i}")
        sc_live = _calc_52_scores(key_prefix)
        st.markdown(f'<div style="margin-top:6px; padding:6px 10px; border-radius:6px; background:rgba(30,58,138,0.35); border:1px solid rgba(96,165,250,0.35); font-size:12px; color:#BFDBFE;">▸ 재활영역 소계: 이상 <b>{sc_live["cnt_rehab"]}/10항목</b> · 환산 <b>{sc_live["s_rehab"]:.1f} / 10.0점</b></div>', unsafe_allow_html=True)

    st.checkbox("🧠 의사소견서상 치매 진단 있음 (5등급 · 인지지원등급 판정 필수 요건)", key=f"{key_prefix}_dementia")

    # 최종 점수 및 결과 카드 계산
    sc = _calc_52_scores(key_prefix)
    elig_txt, elig_kind = grade_facility_eligibility(sc["est_grade"], facility_type)
    res_cls = "bonus-ok" if elig_kind == "ok" else ("bonus-none" if elig_kind == "warn" else "bonus-blocked")
    except_note = ""
    if facility_type in ["요양원", "노인요양공동생활가정"] and sc["est_grade"] in ["3등급", "4등급", "5등급"]:
        except_note = '<div style="margin-top:6px; font-size:11.5px; color:#FDE68A;">※ 3~5등급 시설급여 예외 인정(가족 수발곤란·주거환경 열악·치매 문제행동 등) 시 입소 가능</div>'

    st.markdown(
        f"""
        <div class="bonus-bar {res_cls}" style="margin-top:6px; padding:12px 14px;">
            <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; font-size:11.5px;">
                <span style="background:rgba(15,23,42,0.55); border:1px solid rgba(148,163,184,0.3); border-radius:6px; padding:2px 8px;">① 신체 <b>{sc['s_body']:.1f}</b>/42</span>
                <span style="background:rgba(15,23,42,0.55); border:1px solid rgba(148,163,184,0.3); border-radius:6px; padding:2px 8px;">② 인지 <b>{sc['s_cog']:.1f}</b>/15</span>
                <span style="background:rgba(15,23,42,0.55); border:1px solid rgba(148,163,184,0.3); border-radius:6px; padding:2px 8px;">③ 행동 <b>{sc['s_beh']:.1f}</b>/18</span>
                <span style="background:rgba(15,23,42,0.55); border:1px solid rgba(148,163,184,0.3); border-radius:6px; padding:2px 8px;">④ 간호 <b>{sc['s_nurse']:.1f}</b>/15</span>
                <span style="background:rgba(15,23,42,0.55); border:1px solid rgba(148,163,184,0.3); border-radius:6px; padding:2px 8px;">⑤ 재활 <b>{sc['s_rehab']:.1f}</b>/10</span>
                <span style="background:rgba(30,58,138,0.55); border:1px solid rgba(96,165,250,0.4); border-radius:6px; padding:2px 8px;">중증·복합 보정 <b>+{sc['synergy']:.1f}</b></span>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>🎯 52항목 모의 산정 결과: <b style="font-size:15px;">예상 {sc['est_score']:.1f}점</b> → <b style="font-size:16px;">{sc['est_grade']}</b></div>
                <div>현재 기관({facility_type}): <b>{elig_txt}</b></div>
            </div>
            {except_note}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("※ 5개 영역 52개 조사표 항목 기반 상담용 모의 추정치이며, 실제 등급은 국민건강보험공단 방문조사·의사소견서 및 등급판정위원회 의결로 최종 확정됩니다.")

@st.dialog("🏅 장기요양 등급판정 기준 · 52개 항목 정밀 시뮬레이터", width="large")
def show_grade_criteria_dialog(facility_type):
    st.caption(f"현재 선택 기관: **{facility_type}** · 노인장기요양보험법 시행령 제7조 & 공단 방문조사 52항목 기준")
    dtab1, dtab2 = st.tabs(["🧮 52개 전 항목 모의 판정 시뮬레이터", "📋 등급 판정 기준표 · 근거 법령"])
    with dtab1:
        render_52_item_simulator(facility_type, key_prefix="gsim52_dlg")
    with dtab2:
        rows = []
        for g, rng, desc in GRADE_CRITERIA_ROWS:
            elig_txt, _ = grade_facility_eligibility(g, facility_type)
            rows.append({"등급": g, "요양인정점수 구간": rng, "심신 상태 기준": desc, f"{facility_type} 이용 여부": elig_txt})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        if facility_type in ["요양원", "노인요양공동생활가정"]:
            st.info("🏥 **3~5등급 시설급여 예외 인정 사유**: ① 동일 세대 가족의 수발 곤란(직장·질병·고령 등), ② 주거환경 열악, ③ 치매 문제행동(배회·폭력 등)으로 재가 보호 곤란, ④ 기타 등급판정위원회 인정 사유")
        st.markdown("---")
        st.markdown("**⚖️ 근거 법령 최신 원문 (국가법령정보 API 실시간 연동)**")
        render_grade_law_articles_inline()

def render_grade_criteria_section(facility_type):
    with st.container(border=True):
        st.markdown('<div class="section-title-flat"><span class="section-num">3</span> 장기요양 1~5등급 결정 기준 및 점수 산정 과정 (법령 API 연동)</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

        left_c, right_c = st.columns([1.15, 0.85], gap="medium")

        with left_c:
            with st.container(border=True):
                st.markdown(f'<div class="section-title" style="font-size:15px;">📋 등급별 요양인정점수 구간표 · <span style="color:#60A5FA;">{facility_type}</span> 이용 기준</div>', unsafe_allow_html=True)
                tbl_rows_html = ""
                for g, rng, desc in GRADE_CRITERIA_ROWS:
                    elig_txt, elig_kind = grade_facility_eligibility(g, facility_type)
                    pill_cls = "g-pill-ok" if elig_kind == "ok" else ("g-pill-warn" if elig_kind == "warn" else "g-pill-no")
                    tbl_rows_html += (
                        f"<tr><td class='g-grade'>{g}</td><td class='g-rng'>{rng}</td>"
                        f"<td class='g-desc'>{desc}</td><td class='g-elig'><span class='g-pill {pill_cls}'>{elig_txt}</span></td></tr>"
                    )
                st.markdown(
                    f"""
                    <table class="grade-dark-tbl">
                        <thead><tr><th style="width:18%;">등급</th><th style="width:26%;">인정점수 구간</th><th style="width:28%;">상태 기준</th><th style="width:28%;">{facility_type}</th></tr></thead>
                        <tbody>{tbl_rows_html}</tbody>
                    </table>
                    """,
                    unsafe_allow_html=True,
                )
                if facility_type in ["요양원", "노인요양공동생활가정"]:
                    st.markdown(
                        """
                        <div class="bonus-bar bonus-none" style="margin-top:10px; font-size:12.5px; line-height:1.6;">
                            <strong style="color:#93C5FD;">🏥 3~5등급 시설급여 예외 인정 사유 (요양원 · 공동생활가정)</strong><br>
                            • 동일 세대 가족의 수발 곤란 (직장·질병·고령·장애 등)<br>
                            • 주거환경 열악 (난방·위생·안전 등 재가 생활 곤란)<br>
                            • 치매 문제행동 (배회·폭력·화재 위험 등)으로 가정 보호 불가<br>
                            • 기타 등급판정위원회가 시설 입소가 불가피하다고 인정한 경우
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="bonus-bar bonus-none" style="margin-top:10px; font-size:12.5px; line-height:1.55;">
                            <strong style="color:#6EE7B7;">💡 {facility_type} 상담 핵심 안내</strong><br>
                            • 1~5등급 수급자는 월 한도액 범위 내에서 재가급여(방문요양·주간보호·방문목욕·방문간호)를 조합하여 이용할 수 있습니다.<br>
                            • 인지지원등급(45점 미만 치매)은 주간보호(주야간보호) 및 인지활동형 프로그램 이용이 핵심입니다.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

        with right_c:
            with st.container(border=True):
                st.markdown('<div class="section-title" style="font-size:15px;">🧭 요양인정점수 산정 4단계 요약 &amp; 정밀 모의 판정</div>', unsafe_allow_html=True)
                st.markdown(
                    """
                    <div class="step-flow">
                        <div class="step-chip"><span>① 공단 방문조사</span><small>5개 영역 52항목</small></div>
                        <div class="step-arrow">→</div>
                        <div class="step-chip"><span>② 의사소견서</span><small>질병·치매 확인</small></div>
                        <div class="step-arrow">→</div>
                        <div class="step-chip"><span>③ 서비스군 환산</span><small>8개 군 알고리즘</small></div>
                        <div class="step-arrow">→</div>
                        <div class="step-chip"><span>④ 위원회 의결</span><small>최종 등급 결정</small></div>
                    </div>
                    <div class="bonus-bar bonus-none" style="margin:10px 0 12px 0; font-size:12.5px; line-height:1.65;">
                        <strong style="color:#E2E8F0;">📌 공단 방문조사 5개 영역 (총 52개 항목)</strong><br>
                        • <b>① 신체기능</b>(12항목 · 42점) · <b>② 인지기능</b>(7항목 · 15점)<br>
                        • <b>③ 행동변화</b>(14항목 · 18점) · <b>④ 간호처치</b>(9항목 · 15점)<br>
                        • <b>⑤ 재활영역</b>(운동장애 4 + 관절제한 6 · 10점)<br>
                        <span style="color:#94A3B8; font-size:11.8px;">※ 아래 버튼으로 넓은 전용 팝업에서 52개 전 항목 체크 및 프리셋 모의 판정을 바로 진행할 수 있습니다.</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button("🧮 52항목 정밀 판정 시뮬레이터 열기", key=f"btn_sec3_open_sim_{facility_type}", type="primary", use_container_width=True):
                    show_grade_criteria_dialog(facility_type)
                if st.button("⚖️ 근거 법령 실시간 조회 (시행령 제7조 · 법 제15조)", key=f"btn_grade_law_api_{facility_type}", use_container_width=True):
                    show_grade_law_dialog()

FORM_ARCHIVE_COLUMNS = ["ID", "저장일시", "문서번호", "기관명", "기관유형", "서식종류", "대상자/제목", "주요금액요약", "상세JSON데이터"]

A4_BASE_CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap');
@page { size: A4 portrait; margin: 14mm 14mm 15mm 14mm; }
* { box-sizing: border-box; }
body { font-family: 'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif; margin: 0; padding: 12px 14px; background: #E2E8F0; color: #0F172A; font-size: 13px; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.no-print { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; max-width: 210mm; margin: 0 auto 12px auto; padding: 10px 14px; background: linear-gradient(135deg, #0F172A 0%, #162033 100%); border: 1px solid #2A3A54; border-radius: 10px; box-shadow: 0 4px 14px rgba(2,6,23,0.22); }
.print-meta-chip { color: #CBD5E1; font-size: 12px; font-weight: 600; display: inline-flex; align-items: center; gap: 6px; }
.print-meta-chip b { color: #6EE7B7; }
.print-btn { background: linear-gradient(135deg, #0f3d3e 0%, #134e4a 100%); color: #fff; border: 1px solid #10b981; height: 38px; padding: 0 18px; font-size: 13.5px; font-weight: 700; border-radius: 8px; cursor: pointer; box-shadow: 0 3px 10px rgba(16,185,129,0.24); letter-spacing: -0.01em; }
.print-btn:hover { filter: brightness(1.08); transform: translateY(-1px); }
.a4-sheet { width: 100%; max-width: 210mm; min-height: 277mm; margin: 0 auto; background: #fff; padding: 13mm 13mm; border: 1.5px solid #CBD5E1; border-top: 6px solid #1F4E78; box-shadow: 0 6px 22px rgba(15,23,42,0.16); border-radius: 4px; display: flex; flex-direction: column; }
.print-box { break-inside: avoid; page-break-inside: avoid; margin-bottom: 10px; }
.official-footer { margin-top: 18px !important; break-inside: avoid !important; page-break-inside: avoid !important; }
.doc-header { text-align: center; padding: 6px 4px 12px 4px; margin-bottom: 12px; border-bottom: 2.5px solid #1F4E78; background: linear-gradient(180deg, #F8FBFF 0%, #FFFFFF 100%); break-after: avoid; page-break-after: avoid; }
.doc-title { font-size: clamp(16px, 1.8vw, 20px); font-weight: 800; color: #0F2942; margin: 0; letter-spacing: -0.6px; line-height: 1.3; white-space: nowrap; text-align: center; }
.doc-sub { display: inline-block; font-size: 11.5px; font-weight: 600; color: #1F4E78; background: #E8F1FA; border: 1px solid #BFDBFE; border-radius: 999px; padding: 3px 14px; margin-top: 6px; }
.doc-meta { display: flex; justify-content: space-between; align-items: center; margin-top: 8px; padding-top: 7px; border-top: 1px solid #CBD5E1; font-size: 11.5px; color: #334155; font-weight: 600; }
h1, h2, h3, .section-header { break-after: avoid; page-break-after: avoid; }
h3 { font-size: 14.5px; color: #0F2942; margin: 12px 0 6px 0; border-left: 5px solid #1F4E78; padding: 3px 0 3px 10px; background: #F1F6FB; }
table { width: 100%; border-collapse: collapse; border: 1.5px solid #334155 !important; font-size: 12.5px; margin-bottom: 10px; }
thead { display: table-header-group; }
tr, .clause-box, .kpi-strip, .kpi-box, .sign-grid, .sign-card, .approval-wrap, .warn-banner, .footer-note { break-inside: avoid; page-break-inside: avoid; }
th, td { border: 1px solid #475569 !important; padding: 6px 9px; line-height: 1.42; vertical-align: middle; }
th { background: #EDF4FA; font-weight: 700; text-align: center; color: #0F172A; white-space: nowrap; }
.num { text-align: right; white-space: nowrap; } .center { text-align: center; } .nowrap { white-space: nowrap; }
.total-row { background: #E2EEF9; font-weight: 700; }
.kpi-strip { display: flex; gap: 10px; margin: 10px 0; }
.kpi-box { flex: 1; border: 1.5px solid #475569; border-top: 4px solid #1F4E78; border-radius: 6px; padding: 8px 12px; background: #F8FAFC; text-align: center; }
.kpi-box .kl { font-size: 11px; color: #475569; font-weight: 700; }
.kpi-box .kv { font-size: 16px; font-weight: 800; color: #0F172A; margin-top: 3px; white-space: nowrap; }
.clause-box { border: 1.5px solid #475569; border-radius: 6px; padding: 10px 12px; background: #F8FAFC; font-size: 12.2px; line-height: 1.65; margin-bottom: 10px; }
.badge-ok { color: #0B6E4F; font-weight: 700; }
.badge-warn { color: #C0392B; font-weight: 700; }
.sign-grid { margin-top: 14px; display: flex; justify-content: space-between; gap: 12px; font-size: 12.2px; }
.sign-card { flex: 1; border: 1.5px solid #475569; padding: 10px 12px; border-radius: 6px; line-height: 1.85; background: #FFFFFF; }
.approval-wrap { display: flex; justify-content: flex-end; margin-bottom: 10px; }
.approval-tbl { width: 54%; border: 1.5px solid #334155 !important; }
.approval-tbl td { height: 38px; text-align: center; }
.footer-note { margin-top: 10px; font-size: 11px; color: #475569; line-height: 1.5; border-top: 1.5px dashed #94A3B8; padding-top: 6px; }
.mobile-zoom-hint, .mobile-zoom-bar { display: none; }
html, body, .a4-preview-wrapper, .a4-sheet, .print-container { touch-action: pan-x pan-y pinch-zoom !important; }
@media screen and (max-width: 768px) {
    body { padding: 6px !important; }
    .mobile-zoom-bar { display: flex !important; justify-content: center; align-items: center; gap: 6px; position: sticky; top: 0; z-index: 999; background: linear-gradient(135deg, #0F172A 0%, #172033 100%); border: 1px solid rgba(52, 211, 153, 0.4); border-radius: 10px; padding: 6px 8px; margin: 0 auto 6px auto; box-shadow: 0 4px 12px rgba(2,6,23,0.35); }
    .mobile-zoom-bar .mz-btn { flex: 1; background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 7px; padding: 7px 6px; font-size: 12px; font-weight: 700; cursor: pointer; white-space: nowrap; }
    .mobile-zoom-bar .mz-reset { background: #0F3D3E; border-color: #10B981; color: #A7F3D0; }
    .mobile-zoom-hint { display: block !important; background: #0F172A; color: #CBD5E1; border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 11px; font-weight: 600; text-align: center; margin: 0 auto 8px auto; line-height: 1.45; }
    .a4-preview-wrapper, .a4-sheet, .print-container { width: 100% !important; max-width: 100% !important; min-height: auto !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; padding: 14px 12px !important; box-sizing: border-box !important; touch-action: pan-x pan-y pinch-zoom !important; }
    .doc-title, h1, h2, h3, th { white-space: normal !important; word-break: keep-all !important; overflow-wrap: break-word !important; }
    .doc-title { font-size: 16px !important; line-height: 1.35 !important; letter-spacing: -0.3px !important; }
    .doc-meta { flex-direction: column !important; align-items: flex-start !important; gap: 3px !important; font-size: 11px !important; }
    table { display: block !important; overflow-x: auto !important; -webkit-overflow-scrolling: touch !important; width: 100% !important; font-size: 12px !important; }
    th, td { min-width: 68px; }
    .kpi-strip, .sign-grid { flex-direction: column !important; gap: 8px !important; }
    .approval-tbl { width: 100% !important; }
}
@media print {
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], .main, .block-container {
        overflow: visible !important;
        height: auto !important;
        max-height: none !important;
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    html, body { width: 100% !important; background: #fff !important; margin: 0 !important; padding: 0 !important; font-size: 10pt !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .no-print, .mobile-zoom-hint, .mobile-zoom-bar { display: none !important; }
    .a4-sheet { display: block !important; width: 100% !important; max-width: none !important; min-height: auto !important; height: auto !important; padding: 0 !important; margin: 0 !important; border: none !important; border-top: 4px solid #1F4E78 !important; box-shadow: none !important; border-radius: 0 !important; overflow: visible !important; }
    .doc-header { padding: 4px 2px 10px 2px !important; margin-bottom: 10px !important; }
    .doc-title { font-size: 17.5px !important; white-space: nowrap !important; letter-spacing: -0.6px !important; text-align: center !important; }
    h1, h2, h3, .section-header { break-after: avoid !important; page-break-after: avoid !important; }
    h3 { font-size: 11pt !important; margin: 10px 0 6px 0 !important; }
    table { font-size: 9.5pt !important; margin-bottom: 10px !important; }
    th, td { padding: 5px 8px !important; line-height: 1.38 !important; }
    .print-box, .clause-box, .kpi-strip, .kpi-box, .sign-grid, .sign-card, .approval-wrap, .warn-banner, .official-footer, tr { break-inside: avoid !important; page-break-inside: avoid !important; }
    .clause-box { padding: 8px 12px !important; margin-bottom: 10px !important; font-size: 9.5pt !important; line-height: 1.55 !important; }
    .print-box { margin-bottom: 10px !important; }
    .official-footer { margin-top: 18px !important; }
}
"""

def build_official_footer_html(agency_info=None, override_name=None, doc_no=None):
    info = agency_info or {}
    name = (override_name or info.get("name") or "장기요양기관").strip()
    code = format_ltc_org_code(info.get("code") or "")
    rep = str(info.get("rep") or "-").strip() or "-"
    addr = str(info.get("addr") or "").strip()
    tel = format_korean_phone(info.get("tel") or "")
    fax = format_korean_phone(info.get("fax") or "")
    today_kor = date.today().strftime("%Y년 %m월 %d일")

    org_disp = html.escape(name)
    if code:
        org_disp = f"{org_disp} <span style='font-weight:500; color:#475569; white-space:nowrap;'>(기호: {html.escape(code)})</span>"

    addr_disp = html.escape(addr) if addr else "-"
    phone_parts = []
    if tel:
        phone_parts.append(f"<span style='white-space:nowrap; font-weight:600; color:#0F172A;'>TEL {html.escape(tel)}</span>")
    if fax:
        phone_parts.append(f"<span style='white-space:nowrap; font-weight:600; color:#0F172A;'>FAX {html.escape(fax)}</span>")
    phone_disp = " <span style='color:#94A3B8; margin:0 4px;'>·</span> ".join(phone_parts) if phone_parts else "-"

    right_bottom_cell = (
        f"<div style='font-size:8pt; color:#64748B; font-weight:600; margin-bottom:2px;'>문서관리번호</div>"
        f"<div style='font-size:9pt; font-weight:800; color:#0F2942; white-space:nowrap;'>{html.escape(str(doc_no))}</div>"
        if doc_no else
        "<div style='display:flex; justify-content:space-between; align-items:center; gap:8px; white-space:nowrap;'>"
        "<span style='color:#475569; font-weight:600; font-size:8.8pt;'>확인 필</span>"
        "<strong style='color:#0F2942; font-size:9pt; letter-spacing:0.3px;'>(서명 또는 인)</strong>"
        "</div>"
    )

    disclaimer_text = "※ 본 서식 및 산출 자료는 노인장기요양보험법 및 재무·회계 규칙에 근거한 경영·행정 참고용이며, 최종 법령 해석 및 관할 지자체·공단 신고 책임은 해당 기관에 있습니다."

    return (
        "<div class='official-footer' style='margin-top:18px; break-inside:avoid; page-break-inside:avoid;'>"
        "<table style='width:100%; border-collapse:collapse; background:#FFFFFF; border:1.2px solid #1E293B !important; margin-bottom:6px; font-size:9pt;'>"
        "<tbody>"
        "<tr>"
        "<td style='border:1px solid #1E293B !important; background:#F8FAFC; padding:7px 11px; text-align:left; line-height:1.55; width:68%;'>"
        f"<div><span style='color:#475569; font-weight:600;'>기관명:</span> <strong style='color:#0F2942;'>{org_disp}</strong>"
        f"&nbsp;<span style='color:#CBD5E1;'>|</span>&nbsp;"
        f"<span style='white-space:nowrap;'><span style='color:#475569; font-weight:600;'>대표자(시설장):</span> <strong style='color:#0F172A;'>{html.escape(rep)}</strong></span></div>"
        f"<div><span style='color:#475569; font-weight:600;'>소재지:</span> <span style='color:#1E293B;'>{addr_disp}</span></div>"
        f"<div><span style='color:#475569; font-weight:600;'>연락처:</span> {phone_disp}</div>"
        "</td>"
        "<td style='border:1px solid #1E293B !important; background:#FFFFFF; padding:7px 11px; text-align:left; vertical-align:middle; width:32%;'>"
        "<div style='font-size:7.8pt; color:#64748B; font-weight:700; letter-spacing:0.5px; margin-bottom:2px;'>출력일 (ISSUED)</div>"
        f"<div style='font-size:9.6pt; font-weight:800; color:#0F172A; white-space:nowrap;'>{today_kor}</div>"
        "</td>"
        "</tr>"
        "<tr>"
        "<td style='border:1px solid #1E293B !important; border-left:4px solid #0F2942 !important; background:linear-gradient(90deg,#F8FAFC 0%,#FFFFFF 100%); padding:8px 12px; text-align:left; vertical-align:middle;'>"
        "<div style='display:flex; align-items:baseline; flex-wrap:nowrap; gap:4px; white-space:nowrap;'>"
        "<span style='color:#B4882E; font-size:10.5pt; line-height:1;'>✦</span>"
        "<strong style='font-size:10.2pt; font-weight:800; color:#0F2942; letter-spacing:-0.3px;'>케어인사이트 컨설팅</strong>"
        "<span style='font-size:7.6pt; font-weight:700; color:#64748B; letter-spacing:0.6px;'>CARE INSIGHT</span>"
        "<span style='color:#CBD5E1; margin:0 3px;'>|</span>"
        "<strong style='font-size:9.8pt; font-weight:800; color:#0F172A;'>대표 신동근</strong>"
        "</div>"
        "<div style='font-size:8.2pt; font-weight:500; color:#475569; letter-spacing:0.15px; margin-top:3px; white-space:nowrap;'>"
        "장기요양기관 경영 · 회계 · 인사 · 감사 전문 자문"
        "</div>"
        "</td>"
        f"<td style='border:1px solid #1E293B !important; background:#FFFFFF; padding:8px 11px; text-align:left; vertical-align:middle;'>{right_bottom_cell}</td>"
        "</tr>"
        "</tbody></table>"
        f"<div style='font-size:8.2pt; color:#64748B; line-height:1.45; text-align:left; padding:0 2px;'>{disclaimer_text}</div>"
        "</div>"
    )

def wrap_a4_html(inner_html, agency_info=None, override_name=None, doc_no=None):
    footer_html = build_official_footer_html(agency_info, override_name=override_name, doc_no=doc_no)
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes"><style>{A4_BASE_CSS}</style></head><body>
    {A4_MOBILE_ZOOM_BAR_HTML}
    <div class="no-print"><span class="print-meta-chip"><span style="color:#F5D08A;">✦</span> <b>문서번호·기관정보·공식 푸터</b> 자동 반영 (A4 관공서 제출 규격)</span><button class="print-btn" onclick="window.print()">A4 공식 문서 즉시 인쇄 (관공서·보관용)</button></div>
    <div class="a4-preview-wrapper"><div class="a4-zoom-stage"><div class="a4-sheet">{inner_html}{footer_html}</div></div></div>{A4_MOBILE_ZOOM_SCRIPT}</body></html>"""

def generate_doc_number(prefix="DOC"):
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{ts}"

def load_saved_forms(gsheets_connected, org_name=None, facility_type=None):
    target_org = (org_name if org_name is not None else st.session_state.get("active_org_name", "")).strip()
    target_fac = (facility_type if facility_type is not None else st.session_state.get("active_facility_type", "")).strip()
    raw_rows = []
    if gsheets_connected:
        try:
            data = fetch_all_sheets(get_apps_script_url())
            sheet_rows = data.get("forms") or data.get("서식_저장내역") or []
            if isinstance(sheet_rows, list):
                raw_rows.extend(sheet_rows)
        except Exception:
            pass
    else:
        db = _ensure_temp_db()
        raw_rows.extend(db.get("forms") or [])

    if target_org and target_fac:
        raw_rows = filter_records_by_org(raw_rows, target_org, target_fac)

    norm_rows = []
    for r in raw_rows:
        if str(r.get("서식종류", "")).strip() == CLIENT_PROFILE_FORM_TYPE:
            continue
        norm_rows.append({
            "ID": str(r.get("ID") or r.get("문서번호") or ""),
            "저장일시": str(r.get("저장일시", "")),
            "문서번호": str(r.get("문서번호", "")),
            "기관명": str(r.get("기관명", "")),
            "기관유형": str(r.get("기관유형", "")),
            "서식종류": str(r.get("서식종류", "")),
            "대상자/제목": str(r.get("대상자_제목") or r.get("대상자/제목") or ""),
            "주요금액요약": str(r.get("주요금액요약", "")),
            "상세JSON데이터": str(r.get("상세JSON") or r.get("상세JSON데이터") or ""),
        })
    if not norm_rows:
        return pd.DataFrame(columns=FORM_ARCHIVE_COLUMNS)
    df = pd.DataFrame(norm_rows)
    return df[FORM_ARCHIVE_COLUMNS].sort_values(by="저장일시", ascending=False).reset_index(drop=True)

def save_form_record(gsheets_connected, facility_type, form_type, target_title, amount_summary, detail_dict, html_content, org_name=None):
    doc_no = generate_doc_number("FORM")
    active_org = (org_name if org_name is not None else st.session_state.get("active_org_name", "")).strip() or f"행복 {facility_type}"
    payload_obj = {"meta": detail_dict, "html": html_content}
    record = {
        "ID": str(uuid.uuid4()),
        "저장일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "문서번호": doc_no,
        "기관명": active_org,
        "기관유형": facility_type,
        "서식종류": form_type,
        "대상자_제목": target_title,
        "주요금액요약": amount_summary,
        "상세JSON": json.dumps(payload_obj, ensure_ascii=False),
    }
    try:
        _, saved_to_sheet = save_record_unified(gsheets_connected, "forms", "saveForm", record)
    except Exception:
        # Fallback to temp_db if remote call fails
        _, saved_to_sheet = save_record_unified(False, "forms", "saveForm", record)
    return doc_no, saved_to_sheet

def delete_form_record(gsheets_connected, record_id_or_doc_no):
    try:
        return delete_record_unified(gsheets_connected, "forms", "deleteForm", record_id_or_doc_no)
    except Exception:
        return delete_record_unified(False, "forms", "deleteForm", record_id_or_doc_no)

def render_feasibility_proposal_a4(
    facility_name, facility_type, current_n, avg_days, total_care_revenue, non_covered_revenue,
    bonus_revenue, penalty_amount, total_revenue, total_labor_cost, fixed_rent, fixed_util,
    total_var_cost, total_expense, net_profit, labor_ratio, bonus_info,
    owner_concurrent, director_gross_pay, direct_labor_cost, direct_ratio, mandatory_ratio_pct,
    variable_caregiver_cost=0, agency_info=None, actual_staff=None, salaries=None, rates=None, custom_memo="",
    facility_grade_summary=None, home_grade_summary=None, doctor_contract_cost=0, fixed_safety_cost=0, property_info=None, director_mode=None
):
    d_mode = _resolve_director_mode(director_mode, owner_concurrent)
    is_hired_dir = (d_mode == DIRECTOR_MODES[0])
    is_owner_paid = (d_mode == DIRECTOR_MODES[1])
    today_str = date.today().strftime("%Y년 %m월 %d일")
    doc_safety_cost = int(doctor_contract_cost or 0) + int(fixed_safety_cost or 0)
    rev_per_n = (total_revenue / current_n) if current_n > 0 else 0.0
    var_total_for_bep = total_var_cost + variable_caregiver_cost
    var_per_n = (var_total_for_bep / current_n) if current_n > 0 else 0.0
    fixed_total_for_bep = max(0, total_expense - var_total_for_bep)
    contrib_margin = rev_per_n - var_per_n
    cap_ref = 9 if facility_type == "노인요양공동생활가정" else (29 if (facility_type == "요양원" and int(current_n) <= 29) else max(int(current_n), 30))
    if contrib_margin > 0:
        bep_exact = fixed_total_for_bep / contrib_margin
        bep_occ_pct = (bep_exact / cap_ref * 100.0) if cap_ref > 0 else 0.0
        bep_n = math.ceil(bep_exact)
        bep_txt = f"{bep_exact:.1f}명 ({bep_occ_pct:.1f}%)"
        margin_txt = f"{current_n - bep_exact:+.1f}명 ({'흑자 구간' if current_n >= bep_exact else '적자 구간'})"
    else:
        bep_n = None
        bep_txt = "산출 불가"
        margin_txt = "-"
    profit_rate = (net_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0
    owner_total = (net_profit + director_gross_pay) if is_owner_paid else net_profit
    required_labor_amt = int(round_half_up(total_care_revenue * (mandatory_ratio_pct / 100.0)))
    shortfall = max(0, required_labor_amt - direct_labor_cost)
    ratio_badge = f"<span class='badge-ok'>충족 ({direct_ratio:.1f}% ≥ {mandatory_ratio_pct:.1f}%)</span>" if direct_ratio >= mandatory_ratio_pct else f"<span class='badge-warn'>미달 경고 ({direct_ratio:.1f}% / 기준 {mandatory_ratio_pct:.1f}% · 부족액 {shortfall:,}원)</span>"
    bonus_txt = f"+{bonus_revenue:,}원 (인정 인원 {bonus_info.get('extra_headcount', 0)}명 · {bonus_info.get('points', 0):.1f}점 · 가산율 {bonus_info.get('rate_pct', 0):.1f}%)" if bonus_revenue > 0 else "0원 (추가배치 가산 미적용)"
    if is_hired_dir:
        owner_desc = f"기관 순수익(대표자 몫) {net_profit:,}원 | 별도 채용 시설장 월 기본급 {director_gross_pay:,}원"
    elif is_owner_paid:
        owner_desc = f"기관 순수익 {net_profit:,}원 + 대표자 시설장 급여 {director_gross_pay:,}원"
    else:
        owner_desc = f"기관 순수익 {net_profit:,}원 전액 대표자 귀속 (대표자 무급 겸직 · 시설장 급여 0원)"

    entity_type_p = str((agency_info or {}).get("entity_type") or "개인사업자 운영")
    entity_guide_p_html = _build_entity_accounting_guide_html(
        entity_type_p, net_profit, director_gross_pay, owner_concurrent, direct_ratio, mandatory_ratio_pct,
        sub_bg="#F1F6FB", accent="#1F4E78", director_mode=d_mode
    )
    scenario_cmp_p_html = _build_scenario_comparison_html(
        facility_type, current_n, total_revenue, bonus_revenue, total_expense, total_var_cost,
        variable_caregiver_cost, salaries, rates, accent="#1F4E78"
    )
    footer_html = build_official_footer_html(agency_info, override_name=facility_name)
    consult_memo_html = _build_consult_memo_html(
        facility_type, current_n, total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
        fixed_rent, fixed_util, total_var_cost, actual_staff, salaries, rates,
        total_labor_cost, labor_ratio, direct_labor_cost, direct_ratio, mandatory_ratio_pct,
        net_profit, owner_concurrent, director_gross_pay, custom_memo=custom_memo, accent="#1F4E78",
        avg_days=avg_days, facility_grade_summary=facility_grade_summary, home_grade_summary=home_grade_summary,
        doctor_contract_cost=doctor_contract_cost, fixed_safety_cost=fixed_safety_cost, variable_caregiver_cost=variable_caregiver_cost,
        property_info=property_info, director_mode=d_mode
    )
    pinfo_p = property_info or {}
    is_owned_p = bool(pinfo_p.get("is_owned", False))
    prop_eq_p = int(pinfo_p.get("equity", 0) or 0)
    prop_ln_p = int(pinfo_p.get("loan", 0) or 0)
    fixed_pnl_lbl_p = "시설 담보대출 이자·공과금·세탁·차량 고정비" if is_owned_p else "임대료·금융·공과금·세탁·차량 고정비"
    if is_owned_p and prop_eq_p > 0:
        _ann_p = int(net_profit) * 12
        _roi_p = (_ann_p / prop_eq_p) * 100.0
        _pb_p = f"약 {(prop_eq_p / _ann_p):.1f}년" if _ann_p > 0 else "산출 불가"
        roi_prop_row_html = (
            f"<tr><th>부동산 권원 · 총투자</th><td class='center'>자가·매입 (자기자본 {prop_eq_p//10000:,}만 · 대출 {prop_ln_p//10000:,}만)</td>"
            f"<th>자기자본 연 수익률 (ROI)</th><td class='center'><strong>{_roi_p:.1f}%</strong> (회수기간 {_pb_p})</td></tr>"
        )
    else:
        roi_prop_row_html = ""
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes"><style>{A4_BASE_CSS}
        @page {{ size: A4 portrait; margin: 10mm 12mm; }}
        .proposal-page-1 {{ width: 100%; }}
        .proposal-page-2 {{ width: 100%; margin-top: 22px; padding-top: 16px; border-top: 2px dashed #CBD5E1; display: flex; flex-direction: column; justify-content: space-between; }}
        .page2-header {{ border-bottom: 2px solid #1F4E78; padding-bottom: 7px; margin-bottom: 10px; break-after: avoid; page-break-after: avoid; }}
        .page2-kicker {{ font-size: 9px; font-weight: 700; color: #64748B; letter-spacing: 0.6px; margin-bottom: 3px; }}
        .page2-title {{ font-size: 16px; font-weight: 800; color: #0F2942; margin: 0; letter-spacing: -0.3px; }}
        .page2-guide-box {{ margin-top: 8px; padding: 11px 14px; border: 1.2px solid #94A3B8; border-left: 4px solid #1F4E78; border-radius: 6px; background: #F1F6FB; font-size: 11.5px; line-height: 1.62; break-inside: avoid !important; page-break-inside: avoid !important; }}
        .consult-memo-box {{ height: auto !important; min-height: 110px; margin-top: 12px; padding: 14px 16px; border: 1.2px solid #94A3B8; border-radius: 6px; background: #FFFFFF; box-sizing: border-box; word-break: keep-all; overflow-wrap: break-word; break-inside: avoid !important; page-break-inside: avoid !important; }}
        .cm-box-title {{ font-size: 13px; font-weight: 800; padding-bottom: 6px; border-bottom: 1.5px solid #CBD5E1; margin-bottom: 8px; }}
        .cm-sec-title {{ font-size: 12.2px; font-weight: 800; color: #0F2942; margin: 7px 0 3px 0; }}
        .cm-item {{ font-size: 12.5px; color: #1E293B; line-height: 1.5; margin-bottom: 4px; }}
        .cm-sub {{ font-size: 11.8px; color: #334155; line-height: 1.46; margin: 0 0 2.5px 10px; }}
        .consult-memo-box code {{ background: #F1F5F9; padding: 1px 4px; border-radius: 3px; font-size: 11.5px; color: #0F2942; }}
        .footer-note {{ margin-top: 8px; font-size: 10px; color: #475569; line-height: 1.45; }}
        @media screen and (max-width: 768px) {{
            .consult-memo-box {{ width: 100% !important; max-width: 100% !important; padding: 12px !important; }}
            .cm-item, .cm-sub {{ font-size: 12px !important; line-height: 1.5 !important; }}
        }}
        @media print {{
            .a4-sheet {{ padding: 0 !important; }}
            .proposal-page-1 .doc-header {{ padding: 4px 6px 6px 6px !important; margin-bottom: 6px !important; }}
            .proposal-page-1 .doc-title {{ font-size: 15.5pt !important; }}
            .proposal-page-1 .doc-sub {{ font-size: 8.5pt !important; padding: 2px 10px !important; margin-top: 3px !important; }}
            .proposal-page-1 .doc-meta {{ font-size: 8.4pt !important; margin-top: 4px !important; padding-top: 4px !important; }}
            .proposal-page-1 .kpi-strip {{ gap: 6px !important; margin: 5px 0 6px 0 !important; }}
            .proposal-page-1 .kpi-box {{ padding: 5px 8px !important; }}
            .proposal-page-1 .kpi-box .kl {{ font-size: 8pt !important; }}
            .proposal-page-1 .kpi-box .kv {{ font-size: 11.5pt !important; margin-top: 1px !important; }}
            .proposal-page-1 h3 {{ font-size: 9.6pt !important; margin: 6px 0 3px 0 !important; padding: 2px 0 2px 8px !important; }}
            .proposal-page-1 table {{ font-size: 8.5pt !important; margin-bottom: 5px !important; }}
            .proposal-page-1 th, .proposal-page-1 td {{ padding: 3px 6px !important; line-height: 1.24 !important; }}
            .proposal-page-1 .clause-box {{ padding: 6px 9px !important; font-size: 8.5pt !important; line-height: 1.38 !important; margin-bottom: 5px !important; }}
            .proposal-page-2 {{
                break-before: page !important;
                page-break-before: always !important;
                display: flex !important;
                flex-direction: column !important;
                justify-content: space-between !important;
                min-height: 266mm !important;
                margin-top: 0 !important;
                padding-top: 2mm !important;
                border-top: none !important;
            }}
            .proposal-page-2 .page2-header {{ padding-bottom: 5px !important; margin-bottom: 6px !important; }}
            .proposal-page-2 .page2-title {{ font-size: 12.5pt !important; }}
            .page2-guide-box {{ padding: 8px 11px !important; margin-top: 5px !important; font-size: 8.6pt !important; line-height: 1.44 !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
            .consult-memo-box {{ padding: 8px 11px !important; margin-top: 6px !important; min-height: auto !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
            .cm-box-title {{ font-size: 9.4pt !important; padding-bottom: 3px !important; margin-bottom: 4px !important; }}
            .cm-sec-title {{ font-size: 8.9pt !important; margin: 4px 0 1.5px 0 !important; }}
            .cm-item {{ font-size: 8.4pt !important; line-height: 1.36 !important; margin-bottom: 2px !important; }}
            .cm-sub {{ font-size: 8.0pt !important; line-height: 1.32 !important; margin: 0 0 1.5px 8px !important; }}
            .consult-memo-box code {{ font-size: 7.9pt !important; }}
            .page2-bottom {{ margin-top: auto !important; break-inside: avoid !important; page-break-inside: avoid !important; }}
            .page2-bottom .official-footer {{ margin-top: 6px !important; }}
        }}
    </style></head><body>
    {A4_MOBILE_ZOOM_BAR_HTML}
    <div class="no-print"><span class="print-meta-chip"><span style="color:#F5D08A;">✦</span> <b>1페이지 핵심 타당성·P&amp;L 요약 · 2페이지 종합 자문 의견 및 공식 하단 서명</b> 자동 구성</span><button class="print-btn" onclick="window.print()">A4 공식 문서 즉시 인쇄 (관공서·보관용)</button></div>
    <div class="a4-preview-wrapper"><div class="a4-zoom-stage"><div class="a4-sheet">
        <div class="proposal-page-1">
            <div class="doc-header">
                <h1 class="doc-title">{html.escape(facility_name)} 창업·인수 타당성 검토 제안서</h1>
                <div class="doc-sub">장기요양기관 수익성 · 손익분기점(BEP) · 가산 최적화 · 감사 리스크 종합 진단</div>
                <div class="doc-meta"><span>기관 유형: {html.escape(facility_type)} (현원 {current_n}명)</span><span>자문: 케어인사이트(Care Insight) 컨설팅 대표 신동근</span><span>작성일: {today_str}</span></div>
            </div>

            <div class="kpi-strip">
                <div class="kpi-box"><div class="kl">월 총매출</div><div class="kv">{total_revenue:,}원</div></div>
                <div class="kpi-box"><div class="kl">월 예상 순수익</div><div class="kv" style="color:{'#0B6E4F' if net_profit>=0 else '#C0392B'};">{net_profit:,}원</div></div>
                <div class="kpi-box"><div class="kl">손익분기점 (BEP)</div><div class="kv">{bep_txt}</div></div>
                <div class="kpi-box"><div class="kl">대표자 월 총수령액</div><div class="kv" style="color:#1F4E78;">{owner_total:,}원</div></div>
            </div>

            <h3>1. 손익분기점(BEP) 및 수익 구조 분석</h3>
            <table>
                <tr><th style="width:22%;">현재 수급자(현원)</th><td class="center" style="width:28%;"><strong>{current_n}명</strong> (월 평균 {avg_days}일)</td><th style="width:22%;">손익분기점(BEP) 수급자</th><td class="center" style="width:28%;"><strong>{bep_txt}</strong> ({margin_txt})</td></tr>
                <tr><th>수급자 1인당 월 매출</th><td class="num">{rev_per_n:,.0f}원</td><th>수급자 1인당 변동비</th><td class="num">{var_per_n:,.0f}원</td></tr>
                <tr><th>1인당 공헌이익</th><td class="num">{contrib_margin:,.0f}원</td><th>월 고정비 합계</th><td class="num">{fixed_total_for_bep:,}원</td></tr>
                {roi_prop_row_html}
            </table>

            <h3>2. 인력 추가배치 가산금 최적화 요약</h3>
            <div class="clause-box">
                • <strong>현재 월 예상 가산금</strong>: {bonus_txt}<br>
                • <strong>인력 미달 감산 리스크</strong>: {f'예상 감산 -{penalty_amount:,}원 발생 (즉시 법정 인원 충원 필요)' if penalty_amount > 0 else '법정 필수 인력 적정 배치 중 (감산 0원)'}<br>
                • <strong>최적화 제언</strong>: 법정 인력 100% 충족을 전제로, 기관 규모별 가산점수 상한 내에서 사회복지사·요양보호사·조리원 추가배치 시 인건비 대비 순가산 효과를 비교 검토하십시오.
            </div>

            <h3>3. 대표자 월 총수령액 및 적법 회계처리 요약</h3>
            <table>
                <tr><th style="width:26%;">대표자 월 총수령액</th><td class="num"><strong>{owner_total:,}원</strong></td><td style="width:46%;">{owner_desc}</td></tr>
                <tr><th>적법 인출 절차</th><td colspan="2">① 시설장 정규 급여(예산서 보수일람표 등재) → ② 기관 순수익은 세출예산 '기타전출금' 편성·운영위원회 보고·지자체 승인·지출결의서 작성 후 이체 (임의 인출 금지)</td></tr>
            </table>

            <h3>4. 법정 인건비 의무비율 및 감사 리스크 점검</h3>
            <table>
                <tr><th style="width:26%;">직접인건비 의무비율</th><td colspan="2">{ratio_badge}</td></tr>
                <tr><th>산출 근거</th><td colspan="2">직접인건비 {direct_labor_cost:,}원 ÷ 장기요양급여매출 {total_care_revenue:,}원 × 100 = {direct_ratio:.1f}% (총매출 대비 전체 인건비 비중 {labor_ratio:.1f}%)</td></tr>
                <tr><th>감사 대비 핵심 점검</th><td colspan="2">① 운영·퇴직적립금·후원금 계좌 분리, ② 희망이음(W4C) 현금출납부 1원 단위 일치, ③ 비급여 식재료비·퇴직적립금 타 용도 전용 금지</td></tr>
            </table>

            <h3>5. 월간 예상 손익계산서 (P&amp;L 요약)</h3>
            <table>
                <thead><tr><th style="width:20%;">구분</th><th style="width:45%;">세부 항목</th><th style="width:20%;">금액 (원)</th><th style="width:15%;">비중 (%)</th></tr></thead>
                <tbody>
                    <tr><td rowspan="3" class="center"><strong>매출</strong></td><td>장기요양 급여매출 (감산 반영)</td><td class="num">{total_care_revenue - penalty_amount:,}</td><td class="num">{((total_care_revenue - penalty_amount)/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr><td>비급여 매출</td><td class="num">{non_covered_revenue:,}</td><td class="num">{(non_covered_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr><td>인력 추가배치 가산금</td><td class="num">+{bonus_revenue:,}</td><td class="num">{(bonus_revenue/total_revenue*100) if total_revenue else 0:.1f}%</td></tr>
                    <tr class="total-row"><td colspan="2" class="center">월 총매출 (A)</td><td class="num">{total_revenue:,}</td><td class="num">100.0%</td></tr>
                    <tr><td rowspan="4" class="center"><strong>지출</strong></td><td>종사자 총 인건비 (4대보험·퇴직금 포함)</td><td class="num">{total_labor_cost:,}</td><td class="num">{(total_labor_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>{fixed_pnl_lbl_p}</td><td class="num">{fixed_rent + fixed_util:,}</td><td class="num">{((fixed_rent + fixed_util)/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>촉탁의사·배상보험·법정점검비</td><td class="num">{doc_safety_cost:,}</td><td class="num">{(doc_safety_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr><td>변동운영비 (식자재·기저귀·소모품)</td><td class="num">{total_var_cost:,}</td><td class="num">{(total_var_cost/total_expense*100) if total_expense else 0:.1f}%</td></tr>
                    <tr class="total-row"><td colspan="2" class="center">월 총지출 (B)</td><td class="num">{total_expense:,}</td><td class="num">100.0%</td></tr>
                    <tr class="total-row"><td colspan="2" class="center">월 예상 순수익 (A - B)</td><td class="num" style="color:{'#0B6E4F' if net_profit>=0 else '#C0392B'};">{net_profit:,}</td><td class="num">수익률 {profit_rate:.1f}%</td></tr>
                </tbody>
            </table>
        </div>
        <div class="proposal-page-2">
            <div class="page2-top">
                <div class="page2-header">
                    <div class="page2-kicker">CARE INSIGHT CONSULTING · 창업·인수 타당성 부속서류</div>
                    <h2 class="page2-title">{html.escape(facility_name)} — 종합 컨설팅 검토 의견 및 실행 확인서</h2>
                </div>
                {entity_guide_p_html}
                {scenario_cmp_p_html}
                {consult_memo_html}
                <div class="footer-note">※ 본 제안서는 2026년 장기요양급여 고시 및 입력된 시뮬레이션 조건을 바탕으로 산출된 컨설팅 검토 자료입니다.</div>
            </div>
            <div class="page2-bottom">
                {footer_html}
            </div>
        </div>
    </div></div></div>{A4_MOBILE_ZOOM_SCRIPT}</body></html>"""

def render_form_contract_a4(d):
    is_15 = float(d["weekly_hours"]) >= 15.0
    row = calc_home_caregiver_row(float(d["weekly_hours"]), int(d["base_wage"]))
    emp_type_lbl = "단시간·상용근로자 (주 15시간 이상)" if is_15 else "초단시간 근로자 (주 15시간 미만)"
    if is_15:
        clause_holiday = "주 소정근로시간이 15시간 이상이므로 1주 소정근로일 개근 시 유급 주휴수당(기본급의 20% 상당)을 지급한다."
        clause_annual = "「근로기준법」 제60조 및 제18조에 따라 통상근로자의 근로시간에 비례하여 연차유급휴가(또는 미사용 연차수당)를 부여한다."
        clause_ins = "국민연금, 건강보험(장기요양 포함), 고용보험, 산재보험 등 4대 사회보험에 의무 가입한다."
        clause_sev = "계속근로기간이 1년 이상이고 4주 평균 1주 소정근로시간이 15시간 이상인 경우 「근로자퇴직급여 보장법」에 따라 법정 퇴직금을 지급한다."
    else:
        clause_holiday = "4주 평균 1주 소정근로시간이 15시간 미만인 초단시간 근로자이므로 「근로기준법」 제18조제3항에 따라 주휴수당 적용 대상에서 제외된다."
        clause_annual = "4주 평균 1주 소정근로시간이 15시간 미만인 초단시간 근로자이므로 「근로기준법」 제18조제3항에 따라 연차유급휴가 적용 대상에서 제외된다."
        clause_ins = "산재보험은 당연 가입하며, 고용보험은 3개월 이상 계속근로 시 가입한다. (국민연금·건강보험은 월 60시간 미만 시 원칙적 적용 제외)"
        clause_sev = "4주 평균 1주 소정근로시간이 15시간 미만이므로 「근로자퇴직급여 보장법」 제4조제1항 단서에 따라 법정 퇴직금 지급 대상에서 제외된다."

    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title">방문요양 요양보호사 표준 근로계약서</h1>
        <div class="doc-sub">{emp_type_lbl}</div>
        <div class="doc-meta"><span>기관명: {html.escape(d['agency_name'])}</span><span>작성일: {date.today().strftime('%Y-%m-%d')}</span></div>
    </div>

    <p style="font-size:11px; line-height:1.6;"><strong>{html.escape(d['agency_name'])}</strong>(이하 "사용자"라 함)과 <strong>{html.escape(d['worker_name'])}</strong>(이하 "근로자"라 함)은 다음과 같이 근로계약을 체결한다.</p>

    <h3>1. 당사자 및 근로조건</h3>
    <table>
        <tr><th style="width:20%;">근로자 성명</th><td style="width:30%;">{html.escape(d['worker_name'])}</td><th style="width:20%;">생년월일</th><td style="width:30%;">{html.escape(d['birth_date'])}</td></tr>
        <tr><th>근로자 주소</th><td colspan="3">{html.escape(d['address'])}</td></tr>
        <tr><th>근무 개시일</th><td class="nowrap">{html.escape(d['start_date'])}</td><th>담당 업무</th><td class="nowrap">방문요양 (신체·가사·인지 지원)</td></tr>
        <tr><th>주 소정근로시간</th><td class="nowrap"><strong>주 {d['weekly_hours']:.1f}시간</strong> (월 {row['monthly_h']}시간)</td><th>기준 기본시급</th><td class="nowrap"><strong>{int(d['base_wage']):,}원</strong> (기본급 {row['base_pay']:,}원)</td></tr>
        <tr><th>임금 지급일</th><td class="nowrap">말일 마감 · 익월 10일 지급</td><th>월 예상 세전급여</th><td class="nowrap"><strong>{row['gross_pay']:,}원</strong> (주휴·연차 포함)</td></tr>
    </table>

    <h3>2. 근로시간 기준 법정 제수당 · 사회보험 · 퇴직금 적용 조항</h3>
    <div class="clause-box">
        <strong>제1조 (주휴수당)</strong> {clause_holiday}<br>
        <strong>제2조 (연차유급휴가)</strong> {clause_annual}<br>
        <strong>제3조 (4대 사회보험)</strong> {clause_ins}<br>
        <strong>제4조 (퇴직급여)</strong> {clause_sev}<br>
        <strong>제5조 (비밀유지 및 노인인권 보호)</strong> 근로자는 업무상 알게 된 수급자 및 가족의 개인정보를 누설하지 않으며, 노인학대 예방 및 인권 보호 의무를 준수한다.
    </div>

    <p style="font-size:11px; text-align:center; margin:14px 0;">위 계약 내용을 확인하고 본 계약서 2부를 작성하여 사용자와 근로자가 각 1부씩 보관한다.</p>
    <p style="font-size:11px; text-align:center; font-weight:bold;">{date.today().strftime('%Y년 %m월 %d일')}</p>

    <div class="sign-grid">
        <div class="sign-card">
            <strong>[사용자 (기관)]</strong><br>
            기관명: {html.escape(d['agency_name'])}<br>
            소재지: {html.escape(d.get('agency_addr') or '-')}<br>
            전화번호: {html.escape(d.get('agency_tel') or '-')}<br>
            대표자(시설장): <strong>{html.escape(d.get('rep_name') or '________________')}</strong> (인)
        </div>
        <div class="sign-card">
            <strong>[근로자 (요양보호사)]</strong><br>
            성명: <strong>{html.escape(d['worker_name'])}</strong> (서명/인)<br>
            연락처: {html.escape(d.get('worker_phone') or '________________')}<br>
            주소: {html.escape(d['address'])}
        </div>
    </div>
    """
    return wrap_a4_html(inner, agency_info=d.get("agency_info"), override_name=d["agency_name"])

def render_form_payslip_a4(d):
    row = calc_home_caregiver_row(float(d["weekly_hours"]), int(d["base_wage"]))
    is_15 = float(d["weekly_hours"]) >= 15.0
    worker_ded = row["gross_pay"] - row["net_pay"]
    s_start = datetime.strptime(d["hire_date"], "%Y-%m-%d").date()
    s_end = datetime.strptime(d["retire_date"], "%Y-%m-%d").date()
    tenure_days = (s_end - s_start).days + 1 if s_end >= s_start else 0
    three_m = row["gross_pay"] * 3
    daily_avg = three_m / 90.0 if three_m > 0 else 0.0
    eligible = is_15 and tenure_days >= 365
    expected_sev = int(round_half_up(daily_avg * 30 * tenure_days / 365.0)) if eligible else 0

    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title">상세 급여명세서 및 퇴직금 산정 정산서</h1>
        <div class="doc-sub">근로기준법 제48조 임금명세서 교부 의무 기준</div>
        <div class="doc-meta"><span>기관명: {html.escape(d['agency_name'])}</span><span>지급 귀속월: {html.escape(d['pay_ym'])}</span></div>
    </div>

    <h3>1. 근로자 인적사항 및 근무 기준</h3>
    <table>
        <tr><th style="width:18%;">성명</th><td style="width:32%;">{html.escape(d['worker_name'])}</td><th style="width:18%;">직종</th><td style="width:32%;">요양보호사 ({'주 15시간 이상' if is_15 else '주 15시간 미만 초단시간'})</td></tr>
        <tr><th>주 소정근로시간</th><td>주 {d['weekly_hours']:.1f}시간 (월 {row['monthly_h']}시간)</td><th>기준 기본시급</th><td>{int(d['base_wage']):,}원 / 시간</td></tr>
    </table>

    <h3>2. 월 급여 지급 및 공제 명세</h3>
    <table>
        <thead><tr><th style="width:26%;">지급 항목</th><th style="width:24%;">지급액 (원)</th><th style="width:26%;">공제 항목</th><th style="width:24%;">공제액 (원)</th></tr></thead>
        <tbody>
            <tr><td>기본급 ({row['monthly_h']}h × {int(d['base_wage']):,}원)</td><td class="num">{row['base_pay']:,}</td><td>4대보험 근로자 부담분 ({'약 9.4%' if is_15 else '고용 약 0.9%'})</td><td class="num">{worker_ded:,}</td></tr>
            <tr><td>주휴수당 ({'기본급 × 20%' if is_15 else '초단시간 제외'})</td><td class="num">{row['holiday_pay']:,}</td><td>소득세·지방소득세 (간이세액 별도)</td><td class="num">0</td></tr>
            <tr><td>연차수당 (월 비례)</td><td class="num">{row['annual_pay']:,}</td><td>기타 공제</td><td class="num">0</td></tr>
            <tr class="total-row"><td>지급 총액 (세전)</td><td class="num">{row['gross_pay']:,}</td><td>공제 합계</td><td class="num">{worker_ded:,}</td></tr>
            <tr class="total-row"><td colspan="2" class="center">예상 차인지급액 (실수령액)</td><td colspan="2" class="num" style="font-size:13px; color:#0B6E4F;">{row['net_pay']:,} 원</td></tr>
        </tbody>
    </table>

    <h3>3. 법정 퇴직금 산정 정산서 (참고 / 퇴사 정산용)</h3>
    <table>
        <tr><th style="width:22%;">입사일 ~ 퇴사예정일</th><td style="width:28%;">{d['hire_date']} ~ {d['retire_date']}</td><th style="width:22%;">총 재직일수</th><td class="num" style="width:28%;"><strong>{tenure_days:,}일</strong> ({tenure_days/365:.2f}년)</td></tr>
        <tr><th>최근 3개월 환산 급여</th><td class="num">{three_m:,}원</td><th>1일 평균임금</th><td class="num">{daily_avg:,.0f}원</td></tr>
        <tr><th>지급 대상 판정</th><td>{'<span class="badge-ok">✅ 법정 퇴직금 지급 대상</span>' if eligible else '<span class="badge-warn">⚠️ 지급 대상 아님 (15h 또는 365일 미만)</span>'}</td><th>예상 법정 퇴직금</th><td class="num" style="font-size:13px; font-weight:bold; color:#1F4E78;">{expected_sev:,}원</td></tr>
    </table>
    <div class="footer-note">※ 기관 사업주 부담 참고: 4대보험 사업주 부담금 약 {row['employer_ins']:,}원 + 월 퇴직급여충당금 {row['severance']:,}원 → 기관 총부담액 {row['agency_total']:,}원 (실질 시급 {row['effective_hourly']:,}원).</div>
    """
    return wrap_a4_html(inner, agency_info=d.get("agency_info"), override_name=d["agency_name"])

def wrap_a4_pages_html(pages_list, agency_info=None, override_name=None, doc_no=None):
    footer_html = build_official_footer_html(agency_info, override_name=override_name, doc_no=doc_no)
    sheets = []
    last_idx = len(pages_list) - 1
    for idx, inner in enumerate(pages_list):
        cls = "a4-sheet page-break" if idx > 0 else "a4-sheet"
        page_footer = footer_html if idx == last_idx else ""
        sheets.append(f'<div class="{cls}">{inner}{page_footer}</div>')
    extra_css = """
    .page-break { margin-top: 18px; }
    .warn-banner { border: 2px solid #C0392B; background: #FEF2F2; color: #991B1B; padding: 10px 13px; border-radius: 6px; font-size: 12.5px; font-weight: 700; line-height: 1.55; margin-bottom: 12px; }
    @media print {
        .page-break { margin-top: 0 !important; page-break-before: always; break-before: page; }
    }
    """
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0, minimum-scale=0.5, maximum-scale=5.0, user-scalable=yes"><style>{A4_BASE_CSS}{extra_css}</style></head><body>
    {A4_MOBILE_ZOOM_BAR_HTML}
    <div class="no-print"><span class="print-meta-chip"><span style="color:#F5D08A;">✦</span> <b>문서번호·기관정보·공식 푸터</b> 자동 반영 (A4 관공서 제출 규격)</span><button class="print-btn" onclick="window.print()">A4 공식 문서 즉시 인쇄 (관공서·보관용)</button></div>
    <div class="a4-preview-wrapper"><div class="a4-zoom-stage">{"".join(sheets)}</div></div>{A4_MOBILE_ZOOM_SCRIPT}</body></html>"""

def render_form_transfer_a4(d):
    ratio_ok = float(d["direct_ratio"]) >= float(d["mandatory_ratio_pct"])
    ratio_txt = f"<span class='badge-ok'>✅ 충족 ({d['direct_ratio']:.1f}% ≥ {d['mandatory_ratio_pct']:.1f}%)</span>" if ratio_ok else f"<span class='badge-warn'>🚨 미달 ({d['direct_ratio']:.1f}% < {d['mandatory_ratio_pct']:.1f}%)</span>"
    annual_budget = int(d["annual_budget"])
    prior_spent = int(d["prior_spent"])
    transfer_amt = int(d["transfer_amount"])
    remain_budget = annual_budget - prior_spent - transfer_amt
    remain_cls = "badge-warn" if remain_budget < 0 else "badge-ok"
    remain_note = " (예산 초과 — 추경 필요)" if remain_budget < 0 else ""

    warn_html = ""
    if not ratio_ok:
        warn_html = (
            f"<div class='warn-banner'>🚨 주의: 법정 인건비 의무비율 미달 상태입니다 "
            f"(현재 {d['direct_ratio']:.1f}% / 법정 기준 {d['mandatory_ratio_pct']:.1f}%). "
            f"미달 해소 전 기타전출금 집행 시 지자체 지도점검 행정처분 위험이 있으므로 보류를 권장합니다.</div>"
        )

    page1 = f"""
    <div class="doc-header">
        <h1 class="doc-title">기타전출금 지출 품의서</h1>
        <div class="doc-sub">회계 철 보관용 · 사회복지법인 및 사회복지시설 재무·회계 규칙</div>
        <div class="doc-meta"><span>문서번호: {html.escape(d['doc_no'])} · 기관명: {html.escape(d['agency_name'])} ({html.escape(d['facility_type'])})</span><span>작성일: {html.escape(d['doc_date'])}</span></div>
    </div>

    <div class="approval-wrap">
        <table class="approval-tbl">
            <tr><th>담당</th><th>사무국장</th><th>시설장 (대표)</th></tr>
            <tr><td></td><td></td><td></td></tr>
        </table>
    </div>

    {warn_html}

    <h3>1. 예산 대비 집행 내역표</h3>
    <table>
        <thead>
            <tr><th style="width:22%;">회계과목 (관·항·목)</th><th style="width:19%;">연간 예산액</th><th style="width:19%;">기집행 누계액</th><th style="width:20%;">금회 품의액</th><th style="width:20%;">집행 후 예산 잔액</th></tr>
        </thead>
        <tbody>
            <tr>
                <td class="center"><strong>세출 &gt; 기타전출금</strong></td>
                <td class="num">{annual_budget:,}원</td>
                <td class="num">{prior_spent:,}원</td>
                <td class="num" style="color:#1F4E78; font-weight:800;">{transfer_amt:,}원</td>
                <td class="num"><span class="{remain_cls}">{remain_budget:,}원{remain_note}</span></td>
            </tr>
        </tbody>
    </table>

    <h3>2. 지급 계좌 정보</h3>
    <table>
        <tr><th style="width:18%;">지급 방법</th><td class="center" style="width:32%;"><strong>계좌이체</strong> (전출 예정일: {html.escape(d['transfer_date'])})</td><th style="width:18%;">은행명</th><td class="center" style="width:32%;">{html.escape(d['bank_name'])}</td></tr>
        <tr><th>계좌번호</th><td class="center"><strong>{html.escape(d['account_no'])}</strong></td><th>예금주 (대표자)</th><td class="center"><strong>{html.escape(d['account_holder'])}</strong></td></tr>
        <tr><th>전출 사유 및 내역</th><td colspan="3">{html.escape(d['reason'])}</td></tr>
    </table>

    <h3>3. 재정 건전성 및 법정 기준 사전 검증</h3>
    <table>
        <thead><tr><th style="width:8%;">확인</th><th style="width:34%;">사전 검증 항목</th><th style="width:58%;">점검 결과 및 확인 내용</th></tr></thead>
        <tbody>
            <tr><td class="center">{'☑' if ratio_ok else '☐'}</td><td><strong>법정 인건비 의무비율 충족 여부</strong></td><td>{ratio_txt}</td></tr>
            <tr><td class="center">☑</td><td><strong>전출 금지 재원 제외 확인</strong></td><td>비급여 식재료비 · 후원금 · 퇴직적립금 전용계좌 자금 일체 미포함 확인</td></tr>
            <tr><td class="center">☑</td><td><strong>예산 편성 및 증빙 보관 확인</strong></td><td>세출예산(또는 추경) 편성 범위 내 집행 · 지출결의서 및 이체확인증 5년 보관</td></tr>
        </tbody>
    </table>

    <div class="footer-note">※ 본 지출 품의서는 회계 철에 지출결의서·통장 이체확인증과 함께 편철하여 5년간 보관하십시오.</div>
    """

    ym_parts = d["doc_date"].split("-")
    ym_kor = f"{ym_parts[0]}년 {int(ym_parts[1])}월" if len(ym_parts) >= 2 else d["doc_date"][:7]
    small_note = ""
    if d.get("facility_type") == "노인요양공동생활가정" or int(d.get("current_n", 0)) < 10:
        small_note = "<div class='footer-note' style='color:#1F4E78; font-weight:600;'>※ 정원 10인 미만 시설은 운영위원회 의무 설치 대상은 아니나, 감사 대비 투명성 확보를 위해 내부 회의록·보고서 비치를 권장합니다.</div>"

    page2 = f"""
    <div class="doc-header">
        <h1 class="doc-title">제 {int(d['meeting_no'])}차 운영위원회 보고 안건서 및 회의록</h1>
        <div class="doc-sub">운영위원회 철 보관용 · 장기요양기관 투명 회계 운영 보고</div>
        <div class="doc-meta"><span>기관명: {html.escape(d['agency_name'])} ({html.escape(d['facility_type'])})</span><span>회의일: {html.escape(d['meeting_datetime'])}</span></div>
    </div>

    <h3>1. 회의 개요 및 안건</h3>
    <table>
        <tr><th style="width:18%;">회의 일시</th><td style="width:32%;">{html.escape(d['meeting_datetime'])}</td><th style="width:18%;">회의 장소</th><td style="width:32%;">{html.escape(d['meeting_place'])}</td></tr>
        <tr><th>참석 현황</th><td>재적 위원 <strong>{int(d['total_members'])}명</strong> 중 참석 <strong>{int(d['present_members'])}명</strong></td><th>보고 안건명</th><td><strong>{ym_kor} 운영 잉여금(기타전출금) 집행 보고의 건</strong></td></tr>
    </table>

    <h3>2. 당월 수지 현황 및 전출 보고 내용</h3>
    <table>
        <thead><tr><th style="width:25%;">당월 총매출</th><th style="width:25%;">당월 총지출</th><th style="width:25%;">당월 예상 순수익</th><th style="width:25%;">금회 기타전출금 예정액</th></tr></thead>
        <tbody>
            <tr>
                <td class="num">{int(d['total_revenue']):,}원</td>
                <td class="num">{int(d['total_expense']):,}원</td>
                <td class="num" style="font-weight:700;">{int(d['net_profit']):,}원</td>
                <td class="num" style="color:#1F4E78; font-weight:800;">{transfer_amt:,}원</td>
            </tr>
        </tbody>
    </table>
    <div class="clause-box">
        • <strong>전출 근거</strong>: 관할 지자체에 보고된 세출예산 '기타전출금' 편성 범위(연간 {annual_budget:,}원 / 집행 후 잔액 {remain_budget:,}원) 내 적법 집행.<br>
        • <strong>법정 기준 준수 여부</strong>: 법정 인건비 의무비율 {ratio_txt}, 종사자 법정 배치기준 점검 완료, 비급여 식재료비·후원금·퇴직적립금 미포함.<br>
        • <strong>심의·보고 결과 및 위원 주요 의견</strong>: {html.escape(d['committee_opinion'])}
    </div>

    <h3>3. 참석 운영위원 성명 및 서명(날인)</h3>
    <table>
        <thead><tr><th style="width:22%;">직위 / 구분</th><th style="width:28%;">성명</th><th style="width:22%;">서명 (날인)</th><th style="width:28%;">비고</th></tr></thead>
        <tbody>
            <tr><td class="center">위원장</td><td></td><td class="center">(인)</td><td></td></tr>
            <tr><td class="center">시설 대표</td><td></td><td class="center">(인)</td><td></td></tr>
            <tr><td class="center">보호자 대표 1</td><td></td><td class="center">(인)</td><td></td></tr>
            <tr><td class="center">보호자 대표 2</td><td></td><td class="center">(인)</td><td></td></tr>
            <tr><td class="center">종사자 대표</td><td></td><td class="center">(인)</td><td></td></tr>
            <tr><td class="center">지역사회 인사</td><td></td><td class="center">(인)</td><td></td></tr>
        </tbody>
    </table>
    {small_note}
    <div class="footer-note">※ 본 회의록은 운영위원회 철에 보관하며, 지자체 지도점검 및 평가 시 투명한 회계 운영 증빙으로 활용합니다.</div>
    """

    care_revenue = int(d.get("care_revenue", d.get("total_revenue", 0)))
    direct_labor_cost = int(d.get("direct_labor_cost", 0))
    operator_type = str(d.get("operator_type", "개인 설치·운영 시설"))
    operator_ok = ("사회복지법인" not in operator_type)
    surplus_ok = (transfer_amt <= max(0, int(d["net_profit"]))) and (remain_budget >= 0)

    def _judge_badge(ok_flag):
        if ok_flag:
            return "<span class='badge-ok'>☑ 적합</span> / ☐ 부적합"
        return "☐ 적합 / <span class='badge-warn'>☑ 부적합</span>"

    attach_page = f"""
    <div class="doc-header">
        <h1 class="doc-title" style="font-size:clamp(16px, 1.8vw, 20px); white-space:nowrap; letter-spacing:-0.6px;">[별첨] 기타전출금 적법 집행 사전검토 및 산출근거 확인서</h1>
        <div class="doc-sub">지자체 지도·점검 및 감사 대비 공식 증빙서류 · 보건복지부 「장기요양기관 재무·회계 규칙 매뉴얼」 기준</div>
        <div class="doc-meta"><span>문서번호: {html.escape(d['doc_no'])}-별첨 · 기관명: {html.escape(d['agency_name'])} ({html.escape(d['facility_type'])})</span><span>대표자(시설장): {html.escape(d['account_holder'])} · 작성일: {html.escape(d['doc_date'])}</span></div>
    </div>

    <div class="print-box">
    <h3>① 법적 근거 및 예산과목 · 당월 산출 현황</h3>
    <table>
        <tr>
            <th style="width:22%;">법적 근거</th>
            <td colspan="3">「노인장기요양보험법」 제35조의2 및 「장기요양기관 재무·회계 규칙」 별표 2</td>
        </tr>
        <tr>
            <th>세출예산과목</th>
            <td style="width:32%;"><strong>관: 전출금 / 항: 전출금 / 목: 412(준용 512) 기타전출금</strong></td>
            <th style="width:18%;">매뉴얼 기준</th>
            <td style="width:28%;">보건복지부 「장기요양기관 재무·회계 규칙 매뉴얼」 세출예산과목 해설</td>
        </tr>
        <tr>
            <th>당월 장기요양급여 매출액</th>
            <td class="num"><strong>{care_revenue:,}원</strong></td>
            <th>직접 인건비 지출액</th>
            <td class="num"><strong>{direct_labor_cost:,}원</strong> ({d['direct_ratio']:.1f}% / 기준 {d['mandatory_ratio_pct']:.1f}%)</td>
        </tr>
        <tr>
            <th>당월 예상 순수익 (잉여금)</th>
            <td class="num"><strong>{int(d['net_profit']):,}원</strong></td>
            <th>금회 전출 예정 금액</th>
            <td class="num" style="color:#1F4E78; font-weight:800;">{transfer_amt:,}원 (잔액 {remain_budget:,}원)</td>
        </tr>
    </table>
    </div>

    <div class="print-box">
    <h3>② 기타전출금 집행 3대 선결 요건 자가점검표 (자동 판정)</h3>
    <table>
        <thead>
            <tr>
                <th style="width:22%;">점검 항목</th>
                <th style="width:54%;">법령 · 복지부 매뉴얼 기준 확인 내용</th>
                <th style="width:24%;">자동 판정 결과</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>1. 설치·운영 주체 요건</strong></td>
                <td>개인 또는 일반(기타) 법인 설치 시설 여부 (현재: <strong>{html.escape(operator_type)}</strong>)<br><span style="font-size:11px; color:#64748B;">※ 사회복지법인은 기타전출금 사용 불가 (법인전출금 과목만 가능)</span></td>
                <td class="center">{_judge_badge(operator_ok)}</td>
            </tr>
            <tr>
                <td><strong>2. 인건비 의무비율 선(先)충족</strong></td>
                <td>「장기요양급여 제공기준 및 급여비용 산정방법 등에 관한 고시」 제11조의2에 따른 직종별 의무 인건비 비율(<strong>{d['mandatory_ratio_pct']:.1f}%</strong>) 이상 편성·집행 여부 (당월 실적: <strong>{d['direct_ratio']:.1f}%</strong>)</td>
                <td class="center">{_judge_badge(ratio_ok)}</td>
            </tr>
            <tr>
                <td><strong>3. 전출 재원 적법성</strong></td>
                <td>후원금·보조금(및 비급여 식재료비·퇴직적립금)을 제외한 시설 고유 운영수입 중 제반 운영비와 의무 인건비 충당 후 발생한 순수 잉여금 및 예산 한도 범위 내 집행 여부</td>
                <td class="center">{_judge_badge(surplus_ok)}</td>
            </tr>
        </tbody>
    </table>
    </div>

    <div class="print-box">
    <h3>③ 예산 편성 및 집행 4단계 준수 확인란</h3>
    <table>
        <thead>
            <tr>
                <th style="width:12%;">단계</th>
                <th style="width:78%;">표준 회계 절차 준수 확인 사항</th>
                <th style="width:10%;">확인</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td class="center"><strong>1단계</strong></td>
                <td>본예산 또는 추가경정예산(추경) 세출과목(기타전출금) 사전 편성 및 시·군·구(사회복지시설정보시스템/희망이음) 제출 완료</td>
                <td class="center">☑</td>
            </tr>
            <tr>
                <td class="center"><strong>2단계</strong></td>
                <td>운영위원회 사전 보고 및 회의록 비치 완료 (노인요양시설·공동생활가정 등 시설급여 해당 시)</td>
                <td class="center">☑</td>
            </tr>
            <tr>
                <td class="center"><strong>3단계</strong></td>
                <td>편성 예산 한도 내 지출결의서 작성 및 집행 (예산 미편성 임의 인출·가지급금 처리·타 시설 직접 계좌이체 금지 확인)</td>
                <td class="center">☑</td>
            </tr>
            <tr>
                <td class="center"><strong>4단계</strong></td>
                <td>회계연도 종료 후 다음 연도 3월 31일까지 결산보고서 제출 및 20일 이내 사회복지시설정보시스템 공시 예정</td>
                <td class="center">☑</td>
            </tr>
        </tbody>
    </table>
    </div>

    <div class="print-box">
    <h3>④ 확인 및 서명</h3>
    <p style="font-size:12px; color:#1E293B; margin:6px 0 8px 0;">위 기타전출금 집행 내역이 관련 법령 및 보건복지부 재무·회계 규칙 매뉴얼 기준에 적합함을 사전 검토하고 확인합니다.</p>
    <table>
        <tr>
            <th style="width:18%;">확인 일자</th>
            <td class="center" style="width:32%;"><strong>{html.escape(d['doc_date'])}</strong></td>
            <th style="width:18%;">기관명</th>
            <td class="center" style="width:32%;"><strong>{html.escape(d['agency_name'])}</strong></td>
        </tr>
        <tr>
            <th>작성자 (담당자)</th>
            <td class="center">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; (서명 또는 인)</td>
            <th>대표자 (시설장)</th>
            <td class="center"><strong>{html.escape(d['account_holder'])}</strong> &nbsp;&nbsp; (서명 또는 인)</td>
        </tr>
    </table>
    <div class="footer-note">※ 본 별첨 확인서는 기타전출금 지출 품의서·지출결의서·통장 이체확인증과 함께 회계 철에 편철하여 5년간 보관하십시오.</div>
    </div>
    """

    scope = d.get("doc_scope", "2종 일괄 출력 (A4 2장)")
    include_attach = bool(d.get("include_attach", True))
    if scope.startswith("품의서만"):
        pages = [page1, attach_page] if include_attach else [page1]
        return wrap_a4_pages_html(pages, agency_info=d.get("agency_info"), override_name=d["agency_name"], doc_no=d.get("doc_no"))
    if scope.startswith("운영위"):
        return wrap_a4_pages_html([page2], agency_info=d.get("agency_info"), override_name=d["agency_name"], doc_no=d.get("doc_no"))
    pages = [page1, attach_page, page2] if include_attach else [page1, page2]
    return wrap_a4_pages_html(pages, agency_info=d.get("agency_info"), override_name=d["agency_name"], doc_no=d.get("doc_no"))

def render_form_care_contract_a4(d):
    care_total = int(d["care_total"])
    copay_rate = float(d["copay_rate"])
    copay_amt = int(round_half_up(care_total * copay_rate, -1))
    nhis_amt = care_total - copay_amt
    non_cov_total = int(d["non_cov_total"])
    guardian_total = copay_amt + non_cov_total
    inner = f"""
    <div class="doc-header">
        <h1 class="doc-title">장기요양급여 이용계약서 및 본인부담금 수납 안내서</h1>
        <div class="doc-sub">노인장기요양보험법 기준 표준 이용계약 · 월 예상 보호자 납부액 안내</div>
        <div class="doc-meta"><span>기관명: {html.escape(d['agency_name'])} ({html.escape(d['facility_type'])})</span><span>계약일: {date.today().strftime('%Y-%m-%d')}</span></div>
    </div>

    <h3>1. 수급자 및 계약 기본정보</h3>
    <table>
        <tr><th style="width:18%;">수급자 성명</th><td style="width:32%;">{html.escape(d['client_name'])}</td><th style="width:18%;">보호자 성명</th><td style="width:32%;">{html.escape(d['guardian_name'])}</td></tr>
        <tr><th>장기요양등급</th><td><strong>{html.escape(d['grade'])}</strong></td><th>본인부담률 구분</th><td><strong>{int(round(copay_rate*100))}%</strong> ({html.escape(d['copay_label'])})</td></tr>
        <tr><th>이용 급여유형</th><td>{html.escape(d['facility_type'])} ({html.escape(d['unit_desc'])})</td><th>월 예정 이용일수</th><td>월 {int(d['monthly_days'])}일</td></tr>
    </table>

    <h3>2. 월 예상 급여비용 및 보호자 납부액 안내표</h3>
    <table>
        <thead><tr><th style="width:32%;">항목 구분</th><th style="width:24%;">산출 내역</th><th style="width:22%;">금액 (원)</th><th style="width:22%;">부담 주체</th></tr></thead>
        <tbody>
            <tr><td>장기요양 급여비용 총액</td><td class="center">{int(d['unit_fee']):,}원 × {int(d['monthly_days'])}일</td><td class="num">{care_total:,}</td><td class="center">공단 + 본인</td></tr>
            <tr><td>국민건강보험공단 부담금</td><td class="center">{int(round((1-copay_rate)*100))}% 지원</td><td class="num">{nhis_amt:,}</td><td class="center">건강보험공단</td></tr>
            <tr><td><strong>법정 본인부담금 (A)</strong></td><td class="center">급여비용 × {int(round(copay_rate*100))}%</td><td class="num"><strong>{copay_amt:,}</strong></td><td class="center">수급자(보호자)</td></tr>
            <tr><td><strong>비급여 항목 (B)</strong> (식대·간식비 등)</td><td class="center">1일 {int(d['daily_non_cov']):,}원 × {int(d['monthly_days'])}일</td><td class="num"><strong>{non_cov_total:,}</strong></td><td class="center">수급자(보호자)</td></tr>
            <tr class="total-row"><td colspan="2" class="center">월 예상 보호자 총 납부액 (A + B)</td><td class="num" style="font-size:13px; color:#1F4E78;">{guardian_total:,} 원</td><td class="center">익월 5일 수납</td></tr>
        </tbody>
    </table>

    <h3>3. 본인부담금 수납 및 이용계약 주요 안내</h3>
    <div class="clause-box">
        1. <strong>본인부담금 납부</strong>: 매월 말일 실제 이용일수 기준으로 정산하여 익월 초 청구서를 발송하며, 기관 지정 운영계좌로 납부합니다. (현금 수납 시 익일 통장 입금 및 현금영수증·본인부담금 수납대장 기록)<br>
        2. <strong>본인부담금 면제·할인 금지</strong>: 「노인장기요양보험법」에 따라 법정 본인부담금의 불법 면제·할인은 엄격히 금지됩니다.<br>
        3. <strong>비급여 항목</strong>: 식사재료비·간식비 등 비급여 비용은 실제 제공된 일수에 한하여 실비 정산하며, 급식 목적 외 사용하지 않습니다.
    </div>

    <div class="sign-grid">
        <div class="sign-card">
            <strong>[장기요양기관]</strong><br>
            기관명: {html.escape(d['agency_name'])}<br>
            소재지: {html.escape(d.get('agency_addr') or '-')}<br>
            전화번호: {html.escape(d.get('agency_tel') or '-')}<br>
            대표자(시설장): <strong>{html.escape(d.get('rep_name') or '________________')}</strong> (인)
        </div>
        <div class="sign-card">
            <strong>[수급자 / 보호자]</strong><br>
            수급자 성명: <strong>{html.escape(d['client_name'])}</strong><br>
            보호자 성명: <strong>{html.escape(d['guardian_name'])}</strong> (서명/인)<br>
            수급자와의 관계: ________________
        </div>
    </div>
    """
    return wrap_a4_html(inner, agency_info=d.get("agency_info"), override_name=d["agency_name"])

@st.dialog("📂 저장된 서식 A4 미리보기", width="large")
def show_saved_form_dialog(doc_no, form_type, target_title, saved_at, html_content):
    st.caption(f"문서번호: {doc_no} · 서식종류: {form_type} · 대상자/제목: {target_title} · 저장일시: {saved_at}")
    components.html(html_content, height=780, scrolling=True)

def render_forms_center_tab(
    gsheets_connected, facility_type, total_revenue, total_expense, net_profit, current_n, director_gross_pay,
    direct_ratio_val, mandatory_ratio_pct, home_base_wage, home_avg_visit_hours, home_weekly_days, fac_fees, agency_info,
    total_care_revenue=None, direct_labor_cost=None
):
    if "active_form_idx" not in st.session_state:
        st.session_state["active_form_idx"] = 0
    if "form_drafts" not in st.session_state:
        st.session_state["form_drafts"] = {}

    FORM_MENUS = [
        ("01 · 표준 근로계약서", "방문요양 요양보호사 표준 근로계약서"),
        ("02 · 급여명세서·퇴직금 정산서", "상세 급여명세서 & 퇴직금 산정 정산서"),
        ("03 · 기타전출금 품의서·보고서", "기타전출금 지출 품의서 & 운영위원회 보고서"),
        ("04 · 이용계약서·본인부담금 안내", "장기요양급여 이용계약서 & 본인부담금 안내서"),
    ]

    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num" style="background:linear-gradient(135deg,#0f3d3e,#134e4a); border:1px solid #10b981; color:#F5D08A;">✦</span> 실무서식 · 공식 문서 작업실</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="forms-mini-bar">
                <span><span style="color:#F5D08A;">✦</span> <b style="color:#6EE7B7;">{html.escape(agency_info['name'])}</b> <span style="color:#475569;">│</span> 대표 {html.escape(agency_info.get('rep') or '-')} <span style="color:#64748B;">(공식 푸터·면책문구 자동 반영)</span></span>
                <span style="color:#94A3B8;">미리보기 상단 <b style="color:#F5D08A;">A4 공식 문서 즉시 인쇄</b></span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        mcols = st.columns(4)
        for idx, (short_lbl, _) in enumerate(FORM_MENUS):
            with mcols[idx]:
                btype = "primary" if st.session_state["active_form_idx"] == idx else "secondary"
                if st.button(short_lbl, key=f"form_menu_btn_{idx}", use_container_width=True, type=btype):
                    st.session_state["active_form_idx"] = idx
                    st.rerun()

    active_idx = st.session_state["active_form_idx"]
    form_type_full = FORM_MENUS[active_idx][1]
    default_agency = agency_info["name"]

    if active_idx == 0:
        with st.container(border=True):
            st.markdown(f'<div class="section-title"><span class="section-num">1</span> 표준 근로계약서 입력 ({facility_type})</div>', unsafe_allow_html=True)
            r1c1, r1c2, r1c3, r1c4 = st.columns(4)
            with r1c1:
                f_agency = st.text_input("기관명", value=default_agency, key=f"fc_agency_{facility_type}_{default_agency}")
            with r1c2:
                f_rep = st.text_input("대표자(시설장) 성명", value=agency_info["rep"], key=f"fc_rep_{facility_type}_{agency_info['rep']}")
            with r1c3:
                f_name = st.text_input("요양보호사 성명", value="김요양", key="fc_name")
            with r1c4:
                f_phone = st.text_input("종사자(근로자) 전화번호", value="010-0000-0000", key="fc_phone")
            r1b1, r1b2, r1b3 = st.columns([1, 1, 2])
            with r1b1:
                f_birth = st.text_input("생년월일", value="1968-05-12", key="fc_birth")
            with r1b2:
                f_start = st.date_input("근무 시작일", value=date.today(), key="fc_start")
            with r1b3:
                f_addr = st.text_input("근로자 주소", value="서울특별시 강남구 테헤란로 123", key="fc_addr")
            r2c2, r2c3, r2c4 = st.columns([1.1, 1.1, 1.8], vertical_alignment="bottom")
            with r2c2:
                f_wh = st.number_input("주 소정근로시간 (시간)", min_value=1.0, max_value=40.0, value=float(home_avg_visit_hours * home_weekly_days), step=1.0, key="fc_wh")
            with r2c3:
                f_wage = st.number_input("기준 기본시급 (원)", min_value=9860, max_value=30000, value=int(home_base_wage), step=100, key="fc_wage")
            d_obj = {
                "agency_name": f_agency, "rep_name": f_rep, "agency_addr": agency_info["addr"], "agency_tel": agency_info["tel"],
                "worker_name": f_name, "worker_phone": f_phone, "birth_date": f_birth, "address": f_addr,
                "start_date": f_start.strftime("%Y-%m-%d"), "weekly_hours": f_wh, "base_wage": f_wage, "agency_info": agency_info,
            }
            a4_html = render_form_contract_a4(d_obj)
            with r2c4:
                bc1, bc2 = st.columns(2)
                with bc1:
                    if st.button("임시저장 (미리보기)", key="draft_form_0", use_container_width=True):
                        st.session_state["form_drafts"][f"0_{facility_type}"] = datetime.now().strftime("%H:%M:%S")
                        st.info(f"📝 임시저장 및 미리보기 반영 완료 ({st.session_state['form_drafts'][f'0_{facility_type}']}) — 확인 후 [최종 누적 저장]을 누르세요.")
                with bc2:
                    if st.button("최종 누적 저장", key="save_form_0", use_container_width=True, type="primary"):
                        doc_no, ok_sheet = save_form_record(gsheets_connected, facility_type, form_type_full, f"{f_name} (주 {f_wh:.0f}h)", f"시급 {f_wage:,}원", d_obj, a4_html)
                        st.session_state["form_drafts"].pop(f"0_{facility_type}", None)
                        st.success(f"✅ 최종 누적 저장 완료 [{doc_no}] ({'구글 시트 반영' if ok_sheet else '세션 임시 보관'})")
            is_15_badge = "✅ 주 15시간 이상 (주휴·연차·4대보험·퇴직금 적용)" if f_wh >= 15 else "ℹ️ 주 15시간 미만 초단시간 (주휴·연차·퇴직금 제외 조항 자동 적용)"
            st.caption(is_15_badge)
        components.html(a4_html, height=1120, scrolling=True)

    elif active_idx == 1:
        with st.container(border=True):
            st.markdown(f'<div class="section-title"><span class="section-num">2</span> 급여명세서·퇴직금 입력 ({facility_type})</div>', unsafe_allow_html=True)
            r1c1, r1c2, r1c3, r1c4 = st.columns(4)
            with r1c1:
                p_agency = st.text_input("기관명", value=default_agency, key=f"fp_agency_{facility_type}_{default_agency}")
            with r1c2:
                p_name = st.text_input("근로자 성명", value="김요양", key="fp_name")
            with r1c3:
                p_ym = st.text_input("지급 귀속월 (YYYY-MM)", value=date.today().strftime("%Y-%m"), key="fp_ym")
            with r1c4:
                p_wh = st.number_input("주 소정근로시간 (시간)", min_value=1.0, max_value=40.0, value=float(home_avg_visit_hours * home_weekly_days), step=1.0, key="fp_wh")
            r2c1, r2c2, r2c3, r2c4 = st.columns([1, 1, 1, 1.8], vertical_alignment="bottom")
            with r2c1:
                p_wage = st.number_input("기준 기본시급 (원)", min_value=9860, max_value=30000, value=int(home_base_wage), step=100, key="fp_wage")
            with r2c2:
                p_hire = st.date_input("입사일", value=date(date.today().year - 1, date.today().month, min(date.today().day, 28)), key="fp_hire")
            with r2c3:
                p_ret = st.date_input("퇴사예정일 (정산 기준일)", value=date.today(), key="fp_ret")
            d_obj = {"agency_name": p_agency, "worker_name": p_name, "pay_ym": p_ym, "weekly_hours": p_wh, "base_wage": p_wage, "hire_date": p_hire.strftime("%Y-%m-%d"), "retire_date": p_ret.strftime("%Y-%m-%d"), "agency_info": agency_info}
            p_row = calc_home_caregiver_row(p_wh, p_wage)
            a4_html = render_form_payslip_a4(d_obj)
            with r2c4:
                bc1, bc2 = st.columns(2)
                with bc1:
                    if st.button("임시저장 (미리보기)", key="draft_form_1", use_container_width=True):
                        st.session_state["form_drafts"][f"1_{facility_type}"] = datetime.now().strftime("%H:%M:%S")
                        st.info(f"📝 임시저장 및 미리보기 반영 완료 ({st.session_state['form_drafts'][f'1_{facility_type}']}) — 확인 후 [최종 누적 저장]을 누르세요.")
                with bc2:
                    if st.button("최종 누적 저장", key="save_form_1", use_container_width=True, type="primary"):
                        doc_no, ok_sheet = save_form_record(gsheets_connected, facility_type, form_type_full, f"{p_name} ({p_ym})", f"실수령 {p_row['net_pay']:,}원", d_obj, a4_html)
                        st.session_state["form_drafts"].pop(f"1_{facility_type}", None)
                        st.success(f"✅ 최종 누적 저장 완료 [{doc_no}] ({'구글 시트 반영' if ok_sheet else '세션 임시 보관'})")
        components.html(a4_html, height=1120, scrolling=True)

    elif active_idx == 2:
        with st.container(border=True):
            st.markdown(f'<div class="section-title"><span class="section-num">3</span> 기타전출금 품의서 · 운영위원회 보고서 입력 ({facility_type})</div>', unsafe_allow_html=True)
            sc_c1, sc_c2 = st.columns([0.62, 0.38], vertical_alignment="center")
            with sc_c1:
                t_scope = st.radio(
                    "출력 양식 선택",
                    ["2종 일괄 출력 (A4 2장)", "품의서만 출력 (회계 철)", "운영위 보고서만 출력 (운영위 철)"],
                    horizontal=True,
                    key="ft_doc_scope",
                )
            with sc_c2:
                t_operator_type = st.selectbox(
                    "설치·운영 주체 (별첨 자동판정)",
                    ["개인 설치·운영 시설", "일반(기타) 법인 설치 시설", "사회복지법인 (기타전출금 불가)"],
                    index=0,
                    key="ft_operator_type",
                )
            t_include_attach = st.checkbox(
                "☑️ 지출품의서 + 별첨 확인서 함께 A4 인쇄 ([별첨] 기타전출금 적법 집행 사전검토 및 산출근거 확인서 자동 포함)",
                value=True,
                key="ft_include_attach",
            )
            r1c1, r1c2, r1c3, r1c4 = st.columns(4)
            with r1c1:
                t_agency = st.text_input("기관명", value=default_agency, key=f"ft_agency_{facility_type}_{default_agency}")
            with r1c2:
                t_date = st.date_input("작성일 (품의일)", value=date.today(), key="ft_date")
            with r1c3:
                t_tr_date = st.date_input("전출 예정일", value=date.today(), key="ft_tr_date")
            with r1c4:
                t_amt = st.number_input("금회 전출 품의액 (원)", min_value=0, value=max(0, int(net_profit)), step=100000, key=f"ft_amt_{facility_type}")
                st.markdown(f'<div class="sidebar-amt">{t_amt:,} 원</div>', unsafe_allow_html=True)

            r2c1, r2c2, r2c3, r2c4 = st.columns(4)
            with r2c1:
                default_annual = max(int(net_profit) * 12, 12000000)
                t_budget = st.number_input("연간 기타전출금 예산액 (원)", min_value=0, value=default_annual, step=1000000, key=f"ft_budget_{facility_type}")
                st.markdown(f'<div class="sidebar-amt">{t_budget:,} 원</div>', unsafe_allow_html=True)
            with r2c2:
                t_prior = st.number_input("기집행 누계액 (원)", min_value=0, value=0, step=500000, key=f"ft_prior_{facility_type}")
                st.markdown(f'<div class="sidebar-amt">{t_prior:,} 원</div>', unsafe_allow_html=True)
            with r2c3:
                t_bank = st.text_input("지급 은행명", value="국민은행", key="ft_bank")
            with r2c4:
                t_acct = st.text_input("계좌번호", value="123456-01-789012", key="ft_acct")

            r3c1, r3c2, r3c3, r3c4 = st.columns(4)
            with r3c1:
                t_holder = st.text_input("예금주 (대표자)", value=agency_info["rep"], key=f"ft_holder_{facility_type}_{agency_info['rep']}")
            with r3c2:
                t_meet_no = st.number_input("운영위원회 회차 (제 O차)", min_value=1, max_value=100, value=4, step=1, key="ft_meet_no")
            with r3c3:
                t_meet_dt = st.text_input("회의 일시", value=f"{date.today().strftime('%Y-%m-%d')} 14:00", key="ft_meet_dt")
            with r3c4:
                t_meet_place = st.text_input("회의 장소", value="기관 회의실", key="ft_meet_place")

            r4c1, r4c2, r4c3, r4c4 = st.columns([0.7, 0.7, 1.8, 1.4], vertical_alignment="bottom")
            with r4c1:
                t_tot_m = st.number_input("재적 위원 (명)", min_value=1, max_value=20, value=6, step=1, key="ft_tot_m")
            with r4c2:
                t_pre_m = st.number_input("참석 위원 (명)", min_value=1, max_value=20, value=5, step=1, key="ft_pre_m")
            with r4c3:
                t_reason = st.text_input("전출 사유", value="당월 장기요양기관 정상 운영에 따른 결산 잉여금(기타전출금)의 적법한 대표자 전출 집행", key="ft_reason")
            t_opinion = st.text_input("운영위원회 심의·보고 결과 및 주요 의견", value="세출예산 편성 범위 및 법정 기준 준수 여부를 확인하고 원안대로 보고·접수함.", key="ft_opinion")

            t_doc_no = f"TR-{t_date.strftime('%Y%m%d')}-001"
            care_rev_val = int(total_care_revenue) if total_care_revenue is not None else int(total_revenue)
            dir_labor_val = int(direct_labor_cost) if direct_labor_cost is not None else int(round(care_rev_val * (float(direct_ratio_val) / 100.0)))
            d_obj = {
                "doc_no": t_doc_no, "doc_scope": t_scope, "include_attach": bool(t_include_attach),
                "operator_type": t_operator_type, "agency_name": t_agency, "facility_type": facility_type,
                "current_n": int(current_n), "doc_date": t_date.strftime("%Y-%m-%d"), "transfer_date": t_tr_date.strftime("%Y-%m-%d"),
                "total_revenue": int(total_revenue), "care_revenue": care_rev_val, "direct_labor_cost": dir_labor_val,
                "total_expense": int(total_expense), "net_profit": int(net_profit),
                "transfer_amount": int(t_amt), "annual_budget": int(t_budget), "prior_spent": int(t_prior),
                "bank_name": t_bank, "account_no": t_acct, "account_holder": t_holder,
                "meeting_no": int(t_meet_no), "meeting_datetime": t_meet_dt, "meeting_place": t_meet_place,
                "total_members": int(t_tot_m), "present_members": int(t_pre_m),
                "direct_ratio": float(direct_ratio_val), "mandatory_ratio_pct": float(mandatory_ratio_pct),
                "reason": t_reason, "committee_opinion": t_opinion, "agency_info": agency_info,
            }
            a4_html = render_form_transfer_a4(d_obj)
            with r4c4:
                bc1, bc2 = st.columns(2)
                with bc1:
                    if st.button("임시저장 (미리보기)", key="draft_form_2", use_container_width=True):
                        st.session_state["form_drafts"][f"2_{facility_type}"] = datetime.now().strftime("%H:%M:%S")
                        st.info(f"📝 임시저장 및 미리보기 반영 완료 ({st.session_state['form_drafts'][f'2_{facility_type}']}) — 확인 후 [최종 누적 저장]을 누르세요.")
                with bc2:
                    if st.button("최종 누적 저장", key="save_form_2", use_container_width=True, type="primary"):
                        doc_no, ok_sheet = save_form_record(gsheets_connected, facility_type, f"{form_type_full} ({t_scope.split(' ')[0]})", f"{t_agency} ({t_date.strftime('%Y-%m')})", f"전출 {t_amt:,}원", d_obj, a4_html)
                        st.session_state["form_drafts"].pop(f"2_{facility_type}", None)
                        st.success(f"✅ 최종 누적 저장 완료 [{doc_no}] ({'구글 시트 반영' if ok_sheet else '세션 임시 보관'})")
        preview_h = 1620 if (t_scope.startswith("2종") or (t_scope.startswith("품의서만") and t_include_attach)) else 1120
        components.html(a4_html, height=preview_h, scrolling=True)

    else:
        with st.container(border=True):
            st.markdown(f'<div class="section-title"><span class="section-num">4</span> 이용계약서·본인부담금 입력 ({facility_type})</div>', unsafe_allow_html=True)
            r1c1, r1c2, r1c3, r1c4 = st.columns(4)
            with r1c1:
                c_agency = st.text_input("기관명", value=default_agency, key=f"fk_agency_{facility_type}_{default_agency}")
            with r1c2:
                c_client = st.text_input("수급자 성명", value="홍어르신", key="fk_client")
            with r1c3:
                c_guard = st.text_input("보호자 성명", value="홍보호자", key="fk_guard")
            with r1c4:
                c_grade = st.selectbox("장기요양등급", ["1등급", "2등급", "3등급", "4등급", "5등급", "인지지원등급"], index=2, key=f"fk_grade_{facility_type}")
            r2c1, r2c2, r2c3, r2c4 = st.columns([1.0, 0.8, 1.0, 1.6], vertical_alignment="bottom")
            copay_options = [(0.20, "일반 시설 20%"), (0.15, "일반 재가 15%"), (0.09, "감경 9%"), (0.06, "감경 6%"), (0.00, "기초수급자 0%")]
            default_cp_idx = 0 if facility_type in ["요양원", "노인요양공동생활가정"] else 1
            with r2c1:
                c_copay_pair = st.selectbox("본인부담률", copay_options, index=default_cp_idx, format_func=lambda x: x[1], key=f"fk_copay_{facility_type}")
            with r2c2:
                c_days = st.number_input("월 예정 이용일수", 1, 31, 30 if facility_type in ["요양원", "노인요양공동생활가정"] else 22, key=f"fk_days_{facility_type}")
            with r2c3:
                if facility_type == "방문요양":
                    c_vh = st.number_input("1회 방문시간 (시간)", 1.0, 4.0, float(home_avg_visit_hours), 0.5, key="fk_vh")
                    _cm = int(round(c_vh * 60))
                    c_unit_fee = HOME_CARE_TIME_FEES.get(_cm, 57020)
                    c_unit_desc = f"1회 {_cm}분"
                    c_non_cov_daily = 0
                else:
                    c_unit_fee = FACILITY_DEFAULT_UNIT_FEES.get(facility_type, {}).get(c_grade, 75500)
                    c_unit_desc = "1일 기준" if facility_type in ["요양원", "노인요양공동생활가정"] else "8~10시간 기준"
                    c_non_cov_daily = st.number_input("1일 비급여 (식대·간식비, 원)", 0, 50000, 15000 if facility_type in ["요양원", "노인요양공동생활가정"] else 7000, 1000, key=f"fk_noncov_{facility_type}")
            c_care_total = int(round_half_up(c_unit_fee * c_days, -1))
            c_non_cov_total = int(c_non_cov_daily * c_days)
            c_guard_total = int(round_half_up(c_care_total * c_copay_pair[0], -1)) + c_non_cov_total
            d_obj = {"agency_name": c_agency, "rep_name": agency_info["rep"], "agency_addr": agency_info["addr"], "agency_tel": agency_info["tel"], "facility_type": facility_type, "client_name": c_client, "guardian_name": c_guard, "grade": c_grade, "copay_rate": c_copay_pair[0], "copay_label": c_copay_pair[1], "monthly_days": int(c_days), "unit_fee": int(c_unit_fee), "unit_desc": c_unit_desc, "care_total": c_care_total, "daily_non_cov": int(c_non_cov_daily), "non_cov_total": c_non_cov_total, "agency_info": agency_info}
            a4_html = render_form_care_contract_a4(d_obj)
            with r2c4:
                bc1, bc2 = st.columns(2)
                with bc1:
                    if st.button("임시저장 (미리보기)", key="draft_form_3", use_container_width=True):
                        st.session_state["form_drafts"][f"3_{facility_type}"] = datetime.now().strftime("%H:%M:%S")
                        st.info(f"📝 임시저장 및 미리보기 반영 완료 ({st.session_state['form_drafts'][f'3_{facility_type}']}) — 확인 후 [최종 누적 저장]을 누르세요.")
                with bc2:
                    if st.button("최종 누적 저장", key="save_form_3", use_container_width=True, type="primary"):
                        doc_no, ok_sheet = save_form_record(gsheets_connected, facility_type, form_type_full, f"{c_client} ({c_grade})", f"보호자 납부 {c_guard_total:,}원", d_obj, a4_html)
                        st.session_state["form_drafts"].pop(f"3_{facility_type}", None)
                        st.success(f"✅ 최종 누적 저장 완료 [{doc_no}] ({'구글 시트 반영' if ok_sheet else '세션 임시 보관'})")
        components.html(a4_html, height=1120, scrolling=True)

    # 📚 누적 저장된 서식 보관함
    with st.container(border=True):
        st.markdown('<div class="section-title"><span class="section-num">📚</span> 누적 저장된 서식 보관함</div>', unsafe_allow_html=True)
        _arch_org = (agency_info or {}).get("name", f"행복 {facility_type}")
        st.caption(f"📂 현재 조회 거래처: **{_arch_org}** · {facility_type} (동일 기관명·유형 서식만 분리 보관)")
        df_arch = load_saved_forms(gsheets_connected, org_name=_arch_org, facility_type=facility_type)
        fc1, fc2 = st.columns([0.4, 0.6])
        with fc1:
            type_opts = ["전체"] + sorted(df_arch["서식종류"].dropna().unique().tolist()) if not df_arch.empty else ["전체"]
            sel_type = st.selectbox("서식 종류 필터", type_opts, key="arch_type_filter")
        with fc2:
            arch_kw = st.text_input("검색어 (대상자 · 제목 · 문서번호)", placeholder="검색어 입력...", key="arch_kw_filter").strip()

        view_df = df_arch.copy()
        if not view_df.empty:
            if sel_type != "전체":
                view_df = view_df[view_df["서식종류"] == sel_type]
            if arch_kw:
                mask = (
                    view_df["대상자/제목"].astype(str).str.contains(arch_kw, case=False, na=False)
                    | view_df["문서번호"].astype(str).str.contains(arch_kw, case=False, na=False)
                    | view_df["서식종류"].astype(str).str.contains(arch_kw, case=False, na=False)
                )
                view_df = view_df[mask]

        if view_df.empty:
            st.info("아직 저장된 서식이 없습니다. 상단에서 서식을 작성하고 [💾 구글 시트에 누적 저장]을 눌러 보관해 보세요.")
        else:
            st.dataframe(view_df[["저장일시", "문서번호", "기관유형", "서식종류", "대상자/제목", "주요금액요약"]], hide_index=True, use_container_width=True)
            doc_labels = [f"{r['문서번호']} · [{r['서식종류']}] {r['대상자/제목']} ({r['저장일시']})" for _, r in view_df.iterrows()]
            picked = st.selectbox("불러오기 / 삭제할 서식 선택", doc_labels, key="arch_pick_doc")
            picked_idx = doc_labels.index(picked)
            picked_row = view_df.iloc[picked_idx]
            ac1, ac2 = st.columns([0.7, 0.3])
            with ac1:
                if st.button("📂 선택 서식 A4 미리보기 불러오기", use_container_width=True, key="arch_load_btn"):
                    try:
                        parsed = json.loads(str(picked_row["상세JSON데이터"]))
                        saved_html = parsed.get("html", "")
                    except Exception:
                        saved_html = ""
                    if saved_html:
                        show_saved_form_dialog(picked_row["문서번호"], picked_row["서식종류"], picked_row["대상자/제목"], picked_row["저장일시"], saved_html)
                    else:
                        st.warning("저장된 미리보기 HTML을 찾을 수 없습니다.")
            with ac2:
                if st.button("🗑️ 선택 서식 삭제", use_container_width=True, key="arch_del_btn"):
                    delete_form_record(gsheets_connected, picked_row.get("ID") or picked_row["문서번호"])
                    st.success(f"🗑️ [{picked_row['문서번호']}] 삭제 완료")
                    st.rerun()

def _fmt_saved_ts(raw_ts):
    """'2026-12-10T18:54:58.000Z' 또는 '2026-12-10 18:54:58' 형식을 '2026-12-10 18:54'로 정돈."""
    s = str(raw_ts or "").strip()
    if not s:
        return "-"
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T\s](\d{2}:\d{2})", s)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    return s[:16]


@st.dialog("🏢 저장된 기관 · 거래처 선택", width="large")
def show_saved_clients_dialog(saved_clients_registry, gsheets_connected):
    st.markdown(
        "<div style='font-size:13px; color:#94A3B8; margin-bottom:10px;'>"
        "구글 시트에 저장된 전체 거래처(기관) 목록에서 검색·필터링한 뒤 <b>[✅ 이 기관 불러오기]</b>를 눌러 즉시 작업 화면에 불러올 수 있습니다.</div>",
        unsafe_allow_html=True,
    )
    items = sorted(
        list((saved_clients_registry or {}).values()),
        key=lambda x: (str(x.get("기관명", "")), str(x.get("기관유형", ""))),
    )
    if not items:
        st.info("아직 저장된 기관(거래처)이 없습니다. 사이드바에서 기관 정보를 입력하고 [💾 현재 거래처 정보 저장/수정]을 눌러 등록해 보세요.")
        return

    TYPE_FILTER_MAP = {
        "전체": None,
        "노인요양공동생활가정": "노인요양공동생활가정",
        "노인요양시설 (요양원)": "요양원",
        "주·야간보호": "주간보호",
        "방문요양": "방문요양",
    }
    fc1, fc2 = st.columns([0.62, 0.38])
    with fc1:
        kw = st.text_input("기관명 · 대표자 · 소재지 검색", placeholder="예: 사랑이 넘치는 요양원, 남양주시...", key="dlg_client_kw").strip()
    with fc2:
        sel_ft_lbl = st.selectbox("기관유형 필터", list(TYPE_FILTER_MAP.keys()), key="dlg_client_ftype")
    target_ft = TYPE_FILTER_MAP.get(sel_ft_lbl)

    filtered = []
    for it in items:
        if target_ft and str(it.get("기관유형", "")) != target_ft:
            continue
        if kw:
            hay = " ".join(str(it.get(k, "") or "") for k in ("기관명", "기관유형", "기관기호", "시설장성명", "기관전화", "기관주소")).lower()
            if kw.lower() not in hay:
                continue
        filtered.append(it)

    st.caption(f"총 {len(filtered)}개 기관 조회됨 (전체 등록 {len(items)}건)")
    if not filtered:
        st.warning("검색 조건에 맞는 저장된 기관이 없습니다.")
        return

    for idx_c, info in enumerate(filtered):
        oname = str(info.get("기관명", "") or "")
        ftype = str(info.get("기관유형", "") or "")
        ocode = format_ltc_org_code(info.get("기관기호", "")) or "-"
        orep = str(info.get("시설장성명", "") or "").strip() or "-"
        otel = format_korean_phone(info.get("기관전화", "")) or "-"
        oaddr = str(info.get("기관주소", "") or "").strip() or "-"
        pid = str(info.get("profile_id", "") or "").strip()

        with st.container(border=True):
            rc1, rc2, rc3 = st.columns([0.62, 0.24, 0.14], vertical_alignment="center")
            with rc1:
                card_html = (
                    "<div style='line-height:1.5;'>"
                    f"<span style='font-size:15px; font-weight:800; color:#F8FAFC;'>🏥 {html.escape(oname)}</span>"
                    f"<span style='margin-left:8px; font-size:11.5px; font-weight:700; color:#A7F3D0; background:rgba(16,185,129,0.16); border:1px solid rgba(52,211,153,0.4); border-radius:999px; padding:2px 8px;'>{html.escape(ftype)}</span>"
                    f"<div style='font-size:12.2px; color:#CBD5E1; margin-top:4px;'>"
                    f"<b>기관기호:</b> {html.escape(ocode)} &nbsp;·&nbsp; <b>대표자:</b> {html.escape(orep)} &nbsp;·&nbsp; <b>전화:</b> {html.escape(otel)}"
                    "</div>"
                    f"<div style='font-size:11.8px; color:#94A3B8; margin-top:2px;'>📍 {html.escape(oaddr)}</div>"
                    "</div>"
                )
                st.markdown(card_html, unsafe_allow_html=True)
            with rc2:
                if st.button("✅ 이 기관 불러오기", key=f"dlg_client_load_{idx_c}_{oname}_{ftype}", type="primary", use_container_width=True):
                    st.session_state["_pending_load_client_info"] = dict(info)
                    st.rerun()
            with rc3:
                if st.button("🗑️ 삭제", key=f"dlg_client_del_{idx_c}_{oname}_{ftype}", use_container_width=True, disabled=(not bool(pid))):
                    delete_form_record(gsheets_connected, pid)
                    st.session_state["org_profile_flash"] = f"🗑️ [{oname} · {ftype}] 저장된 기관 프로필이 삭제되었습니다."
                    st.rerun()


@st.dialog("📂 구글 시트 영구 저장 문서함", width="large")
def show_saved_docs_archive_dialog(gsheets_connected, agency_info, facility_type, is_admin_user=False):
    st.markdown(
        "<div style='font-size:13px; color:#94A3B8; margin-bottom:10px;'>"
        "표 좌측 체크박스(☑)로 문서를 바로 선택한 뒤 <b>팝업 내 미리보기·인쇄</b>, <b>작업 화면 복원</b>, 또는 <b>단일·다중 삭제</b>를 실행하세요.</div>",
        unsafe_allow_html=True,
    )
    if is_admin_user:
        df_docs = load_saved_forms(gsheets_connected, org_name="", facility_type="")
    else:
        df_docs = load_saved_forms(gsheets_connected, org_name=agency_info.get("name", ""), facility_type=facility_type)

    if df_docs.empty:
        st.info("아직 영구 저장된 문서가 없습니다. '수지분석 리포트' 또는 '실무서식' 탭에서 [💾 영구 저장]을 눌러 문서를 보관해 보세요.")
        return

    f1, f2, f3 = st.columns([0.34, 0.30, 0.36])
    with f1:
        org_opts = ["전체 기관"] + sorted(
            [x for x in df_docs["기관명"].dropna().astype(str).unique().tolist() if x.strip()]
        )
        sel_org = st.selectbox("기관명 필터", org_opts, key="dlg_arch_org_filter")
    with f2:
        type_opts = ["전체 문서종류"] + sorted(
            [x for x in df_docs["서식종류"].dropna().astype(str).unique().tolist() if x.strip()]
        )
        sel_type = st.selectbox("문서종류 필터", type_opts, key="dlg_arch_type_filter")
    with f3:
        kw = st.text_input("검색어 (문서번호 · 제목)", placeholder="예: FORM-2026, 기타전출금", key="dlg_arch_kw").strip()

    vdf = df_docs.copy()
    if sel_org != "전체 기관":
        vdf = vdf[vdf["기관명"].astype(str) == sel_org]
    if sel_type != "전체 문서종류":
        vdf = vdf[vdf["서식종류"].astype(str) == sel_type]
    if kw:
        mask = (
            vdf["문서번호"].astype(str).str.contains(kw, case=False, na=False)
            | vdf["기관명"].astype(str).str.contains(kw, case=False, na=False)
            | vdf["서식종류"].astype(str).str.contains(kw, case=False, na=False)
            | vdf["대상자/제목"].astype(str).str.contains(kw, case=False, na=False)
        )
        vdf = vdf[mask]

    if vdf.empty:
        st.warning("검색 조건에 해당하는 저장 문서가 없습니다.")
        return

    vdf = vdf.reset_index(drop=True)
    vdf["저장일시_표시"] = vdf["저장일시"].apply(_fmt_saved_ts)
    st.caption(f"총 {len(vdf)}건의 영구 저장 문서가 조회되었습니다. (표 좌측 '선택' 체크박스로 선택)")

    editor_df = pd.DataFrame({
        "선택": [False] * len(vdf),
        "문서번호": vdf["문서번호"].astype(str),
        "저장일시": vdf["저장일시_표시"].astype(str),
        "기관명": vdf["기관명"].astype(str),
        "기관유형": vdf["기관유형"].astype(str),
        "서식종류": vdf["서식종류"].astype(str),
        "대상자/제목": vdf["대상자/제목"].astype(str),
        "주요금액요약": vdf["주요금액요약"].astype(str),
    })
    edited_df = st.data_editor(
        editor_df,
        column_config={
            "선택": st.column_config.CheckboxColumn("선택", help="미리보기·복원·삭제할 문서를 체크하세요", default=False, width="small"),
        },
        disabled=["문서번호", "저장일시", "기관명", "기관유형", "서식종류", "대상자/제목", "주요금액요약"],
        hide_index=True,
        use_container_width=True,
        key="dlg_arch_checkbox_editor",
    )

    checked_indices = edited_df.index[edited_df["선택"] == True].tolist()
    n_checked = len(checked_indices)

    b1, b2, b3 = st.columns([0.38, 0.36, 0.26])
    with b1:
        if st.button(
            "👁️ 팝업 내 미리보기 · 즉시 인쇄",
            key="dlg_arch_btn_preview",
            type="primary",
            use_container_width=True,
            disabled=(n_checked != 1),
        ):
            picked_row = vdf.iloc[checked_indices[0]]
            st.session_state["dlg_arch_preview_doc_no"] = str(picked_row.get("문서번호", ""))
            st.rerun()
    with b2:
        if st.button(
            "🔄 작업 화면으로 불러오기 (수정용 복원)",
            key="dlg_arch_btn_restore",
            use_container_width=True,
            disabled=(n_checked != 1),
        ):
            picked_row = vdf.iloc[checked_indices[0]]
            r_org = str(picked_row.get("기관명", "") or "").strip()
            r_ft = str(picked_row.get("기관유형", "") or "").strip()
            try:
                parsed_meta = json.loads(str(picked_row.get("상세JSON데이터") or "")).get("meta", {})
            except Exception:
                parsed_meta = {}
            if isinstance(parsed_meta, dict):
                r_org = str(parsed_meta.get("facility_name") or r_org).strip()
                r_ft = str(parsed_meta.get("facility_type") or r_ft).strip()
            st.session_state["_pending_restore_doc_ctx"] = {
                "doc_no": str(picked_row.get("문서번호", "")),
                "form_type": str(picked_row.get("서식종류", "")),
                "org_name": r_org,
                "facility_type": r_ft,
                "saved_at": str(picked_row.get("저장일시_표시", "")),
            }
            st.session_state["dlg_arch_preview_doc_no"] = None
            st.rerun()
    with b3:
        if st.button(
            f"🗑️ 선택 문서 삭제 ({n_checked}건)" if n_checked > 0 else "🗑️ 선택 문서 삭제",
            key="dlg_arch_btn_delete",
            use_container_width=True,
            disabled=(n_checked == 0),
        ):
            del_cnt = 0
            for ci in checked_indices:
                row_d = vdf.iloc[ci]
                delete_form_record(gsheets_connected, row_d.get("ID") or row_d.get("문서번호"))
                del_cnt += 1
            st.session_state["dlg_arch_preview_doc_no"] = None
            st.success(f"🗑️ 선택한 {del_cnt}건의 문서를 영구 삭제했습니다.")
            st.rerun()

    if n_checked > 1:
        st.caption("※ 미리보기와 작업 화면 복원은 1건만 선택했을 때 활성화됩니다. 다중 선택 시 일괄 삭제가 가능합니다.")

    prev_doc_no = st.session_state.get("dlg_arch_preview_doc_no")
    if prev_doc_no:
        matched_rows = vdf[vdf["문서번호"].astype(str) == str(prev_doc_no)]
        if not matched_rows.empty:
            p_row = matched_rows.iloc[0]
            try:
                parsed = json.loads(str(p_row.get("상세JSON데이터") or ""))
                saved_html = parsed.get("html", "") if isinstance(parsed, dict) else ""
            except Exception:
                saved_html = ""
            if saved_html:
                ph1, ph2 = st.columns([0.82, 0.18], vertical_alignment="center")
                with ph1:
                    st.markdown(
                        f"<div style='font-size:12.5px; color:#A7F3D0; margin:4px 0;'>"
                        f"✅ <b>{html.escape(str(prev_doc_no))}</b> · {html.escape(str(p_row.get('서식종류', '')))} "
                        f"({html.escape(str(p_row.get('저장일시_표시', '')))}) — 아래 양식 상단 <b>[🖨️ A4 공식 문서 즉시 인쇄]</b> 버튼으로 바로 출력하세요.</div>",
                        unsafe_allow_html=True,
                    )
                with ph2:
                    if st.button("↩️ 미리보기 닫기", key="dlg_arch_close_preview", use_container_width=True):
                        st.session_state["dlg_arch_preview_doc_no"] = None
                        st.rerun()
                components.html(saved_html, height=760, scrolling=True)
            else:
                st.warning("이 기록에는 복원 가능한 저장 HTML 서식이 포함되어 있지 않습니다.")


# 0. 첫 화면 기관 인증 게이트 (미인증 시 로그인 화면만 표시하고 중단)
render_auth_gate()

auth_state = st.session_state.get("auth_state") or {"role": "demo", "code": "DEMO", "name": "무료 체험 기관", "type": "노인요양공동생활가정", "url": ""}
auth_role = auth_state.get("role", "demo")
is_admin_user = (auth_role == "admin")
is_client_user = (auth_role == "client")
is_demo_user = (auth_role == "demo")

# 1. 데이터 로드 (관리자/고객사/체험 권한별 라우팅 반영)
df_fees, rates, df_costs, op_db, gsheets_connected = load_all_data()
saved_clients_registry = extract_saved_clients_registry(op_db) if (is_admin_user or is_demo_user) else {}

def _apply_saved_client_selection(sel_label):
    """선택된 거래처 라벨('기관명 · 기관유형')의 저장 정보를 즉시 세션 입력칸에 반영."""
    sel = str(sel_label or "➕ 신규 거래처 직접 입력").strip()
    if sel == "➕ 신규 거래처 직접 입력":
        st.session_state["active_client_profile_id"] = ""
        st.session_state["active_client_profile_doc_no"] = ""
        return False
    for (oname, ftype), info in saved_clients_registry.items():
        if f"{oname} · {ftype}" == sel:
            st.session_state["sidebar_facility_type"] = ftype
            st.session_state[f"org_name_{ftype}"] = info["기관명"]
            st.session_state[f"org_code_{ftype}"] = format_ltc_org_code(info.get("기관기호", ""))
            st.session_state[f"org_rep_{ftype}"] = str(info.get("시설장성명") or "").strip() or "홍대표"
            st.session_state[f"org_tel_{ftype}"] = format_korean_phone(info.get("기관전화") or "") or "031-000-0000"
            st.session_state[f"org_fax_{ftype}"] = format_korean_phone(info.get("기관팩스") or "")
            st.session_state[f"org_addr_{ftype}"] = str(info.get("기관주소") or "").strip() or "경기도 성남시 분당구 판교로 123"
            st.session_state["active_client_profile_id"] = str(info.get("profile_id", ""))
            st.session_state["active_client_profile_doc_no"] = str(info.get("doc_no", ""))
            st.session_state["org_profile_flash"] = f"✅ [{info['기관명']} · {ftype}] 거래처 정보를 불러왔습니다."
            return True
    return False

def _on_select_saved_client():
    sel = st.session_state.get("sidebar_saved_client_pick", "➕ 신규 거래처 직접 입력")
    _apply_saved_client_selection(sel)

# ==============================================================================
# 사이드바 최상단 고정 영역 (골드 브랜드 카드 + 로그아웃 + 상시 모드 전환 + 기관유형)
# ==============================================================================
if "sidebar_app_mode" not in st.session_state:
    st.session_state["sidebar_app_mode"] = (
        "실제 운영 모드 (구글 시트)" if (gsheets_connected and not is_demo_user) else "시뮬레이션 모드"
    )
app_mode = st.session_state["sidebar_app_mode"]
_cur_mode_preview = "실제 운영 모드" if str(app_mode).startswith("실제") else "시뮬레이션 모드"

_role_sub = (
    f"대표 신동근 · 통합 관리자 ({html.escape(auth_state.get('code', 'CAREADMIN'))})" if is_admin_user else (
        f"전용 기관 · {html.escape(auth_state.get('name', ''))}" if is_client_user else "무료 체험 (브라우저 임시 세션)"
    )
)
_sync_badge_txt = (
    f"👀 무료 체험 모드 · {_cur_mode_preview}" if is_demo_user else (
        f"🟢 구글 시트 영구 저장 연동 중 · {_cur_mode_preview}" if gsheets_connected else f"🟡 임시 저장 모드 · {_cur_mode_preview}"
    )
)
_sync_border = "rgba(251, 191, 36, 0.35)" if (is_demo_user or not gsheets_connected) else "rgba(52, 211, 153, 0.40)"
_sync_color = "#FDE68A" if (is_demo_user or not gsheets_connected) else "#A7F3D0"

_sb_brand_html = f"""
<div style="background:linear-gradient(135deg, rgba(245, 197, 108, 0.14) 0%, #161b26 70%); border:1px solid rgba(245, 197, 108, 0.42); border-radius:10px; padding:10px 12px; margin-bottom:4px; box-shadow:0 4px 14px rgba(2,6,23,0.35);">
    <div style="font-size:13.2px; font-weight:800; color:#F5D08A; letter-spacing:-0.01em;">✦ 케어인사이트(Care Insight) 컨설팅</div>
    <div style="font-size:11.2px; color:#CBD5E1; margin-top:3px;">{_role_sub}</div>
</div>
<div style="background:#141b26; border:1px solid {_sync_border}; border-radius:8px; padding:6px 10px; margin-bottom:4px; font-size:11.5px; font-weight:600; color:{_sync_color}; text-align:center;">
    {_sync_badge_txt}
</div>
"""
st.sidebar.markdown(_sb_brand_html, unsafe_allow_html=True)

FACILITY_LIST_ITEMS = [
    ("노인요양공동생활가정", "노인요양공동생활가정", "소규모 요양원 · 정원 9인 이하 입소시설"),
    ("요양원", "요양원 · 노인요양시설", "일반 요양원 · 정원 10인 이상 입소시설"),
    ("주간보호", "주·야간보호센터", "주간보호 · 데이케어 이용시설"),
    ("방문요양", "방문요양 · 재가복지센터", "가정방문 급여 · 재가노인복지기관"),
]
FACILITY_SHORT_LABELS = {
    "노인요양공동생활가정": "공동생활가정",
    "요양원": "요양원",
    "주간보호": "주·야간보호",
    "방문요양": "방문요양",
}
FACILITY_LEGAL_ONE_LINER = {
    "노인요양공동생활가정": "📌 9인 이하 입소 · 의무 인건비 64.9%",
    "요양원": "📌 10인 이상 입소 · 의무 인건비 62.6%",
    "주간보호": "📌 주·야간 통소 · 의무 인건비 49.4%",
    "방문요양": "📌 가정방문 급여 · 의무 인건비 86.6%",
}

if is_client_user:
    facility_type = auth_state.get("type", "노인요양공동생활가정")
    if facility_type not in FACILITY_LEGAL_ONE_LINER:
        facility_type = "노인요양공동생활가정"
else:
    if "sidebar_facility_type" not in st.session_state or st.session_state["sidebar_facility_type"] not in FACILITY_LEGAL_ONE_LINER:
        st.session_state["sidebar_facility_type"] = "노인요양공동생활가정"
    facility_type = st.session_state["sidebar_facility_type"]

fac_fees = df_fees[df_fees["facility_type"] == facility_type]
nhis_rate = float(fac_fees["nhis_rate"].iloc[0]) if not fac_fees.empty else 0.80

# ==============================================================================
# [2번째 위치] ⚙️ 자체 설정 · 보안 · 가이드 (expanded=False)
# ==============================================================================
with st.sidebar.expander("⚙️ 자체 설정 · 보안 · 가이드", expanded=False):
    if not is_demo_user:
        if st.button("🔄 구글 시트 데이터 새로고침", key="btn_refresh_gs_in_settings", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        st.markdown(
            '<div style="font-size:11.5px; color:#94a3b8; line-height:1.45; margin:-2px 0 8px 0;">※ 구글 시트 원본에서 직접 내용을 수정했거나, 다른 PC·모바일에서 입력한 최신 데이터를 즉시 화면에 불러올 때 눌러주세요.</div>',
            unsafe_allow_html=True,
        )

    if is_admin_user:
        st.markdown("---")
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:2px;">① 구글 시트 연결 · 고객사 라우팅</div>', unsafe_allow_html=True)
        _cfg_clients = _get_configured_clients()
        if _cfg_clients:
            _sheet_codes = ["__DEFAULT__"] + sorted(_cfg_clients.keys())
            _sheet_labels = {
                "__DEFAULT__": "🌐 기본 통합 시트 (APPS_SCRIPT_URL)",
                **{c: f"🏢 {_cfg_clients[c]['name']} ({c})" for c in _cfg_clients},
            }
            _cur_code = st.session_state.get("admin_selected_client_code", "__DEFAULT__")
            if _cur_code not in _sheet_codes:
                _cur_code = "__DEFAULT__"
            _picked_label = st.selectbox(
                "🔑 관리자: 고객사 전용 시트 전환",
                [_sheet_labels[c] for c in _sheet_codes],
                index=_sheet_codes.index(_cur_code),
                key="admin_sheet_router_sb",
            )
            _new_code = next(c for c in _sheet_codes if _sheet_labels[c] == _picked_label)
            if _new_code != _cur_code:
                st.session_state["admin_selected_client_code"] = _new_code
                st.session_state["custom_apps_script_url"] = ""
                if _new_code != "__DEFAULT__":
                    _ci = _cfg_clients[_new_code]
                    st.session_state["sidebar_facility_type"] = _ci["type"]
                    st.session_state[f"org_name_{_ci['type']}"] = _ci["name"]
                st.cache_data.clear()
                st.rerun()

        _cur_url = get_apps_script_url()
        _url_input = st.text_input(
            "Apps Script 웹 앱 URL",
            value=_cur_url,
            placeholder="https://script.google.com/macros/s/.../exec",
            key="sidebar_gs_url_input",
        )
        uc1, uc2 = st.columns(2)
        with uc1:
            if st.button("🔗 연결 적용", use_container_width=True, key="btn_apply_gs_url"):
                st.session_state["custom_apps_script_url"] = _url_input.strip()
                st.cache_data.clear()
                st.rerun()
        with uc2:
            if st.button("🔄 기본값 복원", use_container_width=True, key="btn_reset_gs_url"):
                st.session_state["custom_apps_script_url"] = ""
                st.cache_data.clear()
                st.rerun()

        st.markdown("---")
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:2px;">② 관리자 비밀번호 변경 · 계정 설정</div>', unsafe_allow_html=True)
        _adm_c, _adm_p = _get_admin_credentials()
        st.caption(f"관리자 코드: `{_adm_c}` (영문·숫자·특수문자 조합 가능)")
        with st.form("form_change_admin_pin", clear_on_submit=True):
            _cur_in = st.text_input("현재 비밀번호", type="password", placeholder="현재 비밀번호 입력")
            _new_in = st.text_input("새 비밀번호", type="password", placeholder="새 비밀번호 (4자리 이상)")
            _chk_in = st.text_input("새 비밀번호 확인", type="password", placeholder="새 비밀번호 다시 입력")
            _chg_ok = st.form_submit_button("💾 비밀번호 변경 적용", use_container_width=True)
        if _chg_ok:
            if _cur_in.strip() != _adm_p:
                st.error("현재 비밀번호가 일치하지 않습니다.")
            elif len(_new_in.strip()) < 4:
                st.error("새 비밀번호는 4자리 이상 입력해 주세요.")
            elif _new_in.strip() != _chk_in.strip():
                st.error("새 비밀번호 확인이 일치하지 않습니다.")
            else:
                _np = _new_in.strip()
                st.session_state["runtime_admin_pin"] = _np
                _local_saved = _try_update_local_admin_pin(_adm_c, _np)
                st.session_state["last_changed_admin_toml"] = f'[admin]\ncode = "{_adm_c}"\npin = "{_np}"'
                if _local_saved:
                    st.success("✅ 비밀번호가 변경되었습니다! (로컬 secrets.toml 자동 저장)")
                else:
                    st.success("✅ 현재 세션에 즉시 반영! 영구 적용은 아래 문구를 Cloud Secrets에 저장하세요.")
        if st.session_state.get("last_changed_admin_toml"):
            st.code(st.session_state["last_changed_admin_toml"], language="toml")
            st.link_button("🔗 Streamlit Cloud Secrets 열기", "https://share.streamlit.io/", use_container_width=True)

    st.markdown("---")
    st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:2px;">③ 법정 인건비 의무비율 기준</div>', unsafe_allow_html=True)
    mandatory_ratio_pct = st.number_input(
        f"{facility_type} 의무 지출 비율 (%)",
        min_value=0.0, max_value=100.0,
        value=float(MANDATORY_LABOR_RATIOS.get(facility_type, 60.0)),
        step=0.1, format="%.1f",
        key=f"mandatory_ratio_{facility_type}",
    )
    st.caption("※ 보건복지부 고시 급여비용 대비 직접인건비 지출비율 기준")
    st.markdown("---")
    st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:4px;">④ 원장님 사용 가이드 (FAQ)</div>', unsafe_allow_html=True)
    if st.button("📖 사용 가이드(FAQ) 열기", key=f"btn_sidebar_faq_{facility_type}", use_container_width=True):
        show_user_guide_faq_dialog()

# ==============================================================================
# [3번째 위치] 🔄 실행 모드 전환 접이식 메뉴 (expanded=False)
# ==============================================================================
is_real_mode = str(app_mode).startswith("실제")
with st.sidebar.expander(f"🔄 실행 모드 ({'실제운영' if is_real_mode else '시뮬레이션'})", expanded=False):
    if st.button(
        "🟢 실제운영",
        key="btn_mode_real",
        type=("primary" if is_real_mode else "secondary"),
        use_container_width=True,
    ):
        st.session_state["sidebar_app_mode"] = "실제 운영 모드 (구글 시트)"
        st.rerun()
    st.markdown(
        '<div style="font-size:11.5px; color:#94a3b8; line-height:1.4; margin:-3px 0 8px 2px;">구글 시트 실시간 연동 · 실제 수급자·종사자 반영</div>',
        unsafe_allow_html=True,
    )
    if st.button(
        "🟡 시뮬레이션",
        key="btn_mode_sim",
        type=("primary" if not is_real_mode else "secondary"),
        use_container_width=True,
    ):
        st.session_state["sidebar_app_mode"] = "시뮬레이션 모드"
        st.rerun()
    st.markdown(
        '<div style="font-size:11.5px; color:#94a3b8; line-height:1.4; margin:-3px 0 2px 2px;">가상 인원·단가·수지 분석 시뮬레이션 테스트</div>',
        unsafe_allow_html=True,
    )

# ==============================================================================
# [4번째 위치] ✦ 기관 유형 선택 접이식 메뉴 (버튼 + 하단 작은 보조설명)
# ==============================================================================
selected_short_type = FACILITY_SHORT_LABELS.get(facility_type, facility_type)
with st.sidebar.expander(f"✦ 기관 유형 ({selected_short_type})", expanded=False):
    with st.container(border=True):
        if is_client_user:
            _c_title, _c_sub = next(((t, s) for k, t, s in FACILITY_LIST_ITEMS if k == facility_type), (facility_type, ""))
            st.markdown(
                f'<div style="background:rgba(16,185,129,0.20); border:1.5px solid #10b981; border-radius:8px; padding:8px 10px; text-align:center; font-size:14px; font-weight:700; color:#FFFFFF;">{html.escape(_c_title)} (전용 고정)</div>'
                f'<div style="font-size:11.5px; color:#94a3b8; text-align:center; margin:3px 0 6px 0;">{html.escape(_c_sub)}</div>',
                unsafe_allow_html=True,
            )
        else:
            for fkey, ftitle, fsub in FACILITY_LIST_ITEMS:
                is_sel = (facility_type == fkey)
                if st.button(
                    ftitle,
                    key=f"btn_fac_grid_{fkey}",
                    type=("primary" if is_sel else "secondary"),
                    use_container_width=True,
                ):
                    st.session_state["sidebar_facility_type"] = fkey
                    st.rerun()
                st.markdown(
                    f'<div style="font-size:11.5px; color:#94a3b8; line-height:1.35; margin:-4px 0 7px 3px;">{html.escape(fsub)}</div>',
                    unsafe_allow_html=True,
                )
        st.markdown(
            f'<div style="background:rgba(16,185,129,0.12); border:1px solid rgba(52,211,153,0.36); border-radius:8px; padding:6px 8px; margin-top:4px; font-size:11.5px; font-weight:600; color:#A7F3D0; text-align:center; white-space:nowrap;">{FACILITY_LEGAL_ONE_LINER.get(facility_type, "")}</div>',
            unsafe_allow_html=True,
        )
# ==============================================================================
# [버튼 2] 🏢 기관 정보 및 거래처 불러오기
# ==============================================================================
def _fmt_org_code_state(state_key):
    st.session_state[state_key] = format_ltc_org_code(st.session_state.get(state_key, ""))


def _fmt_org_phone_state(state_key):
    st.session_state[state_key] = format_korean_phone(st.session_state.get(state_key, ""))


# 저장/불러오기/신규초기화/문서복원 버튼 클릭 후 위젯 재생성 전 안전하게 상태 반영 (StreamlitWidgetAlreadyInstantiatedError 방지)
_pend_load_info = st.session_state.pop("_pending_load_client_info", None)
if isinstance(_pend_load_info, dict) and _pend_load_info.get("기관명"):
    _lft = str(_pend_load_info.get("기관유형") or facility_type)
    if _lft in ["노인요양공동생활가정", "요양원", "주간보호", "방문요양"]:
        st.session_state["sidebar_facility_type"] = _lft
        facility_type = _lft
    st.session_state[f"org_name_{facility_type}"] = str(_pend_load_info.get("기관명", "")).strip()
    st.session_state[f"org_code_{facility_type}"] = format_ltc_org_code(_pend_load_info.get("기관기호", ""))
    st.session_state[f"org_rep_{facility_type}"] = str(_pend_load_info.get("시설장성명") or "").strip() or "홍대표"
    st.session_state[f"org_tel_{facility_type}"] = format_korean_phone(_pend_load_info.get("기관전화") or "") or "031-000-0000"
    st.session_state[f"org_fax_{facility_type}"] = format_korean_phone(_pend_load_info.get("기관팩스") or "")
    st.session_state[f"org_addr_{facility_type}"] = str(_pend_load_info.get("기관주소") or "").strip() or "경기도 성남시 분당구 판교로 123"
    st.session_state["active_client_profile_id"] = str(_pend_load_info.get("profile_id", ""))
    st.session_state["active_client_profile_doc_no"] = str(_pend_load_info.get("doc_no", ""))
    st.session_state["org_profile_flash"] = f"✅ [{_pend_load_info['기관명']} · {facility_type}] 기관 정보를 불러왔습니다."

_pend_restore_doc = st.session_state.pop("_pending_restore_doc_ctx", None)
if isinstance(_pend_restore_doc, dict) and _pend_restore_doc.get("doc_no"):
    _rft = str(_pend_restore_doc.get("facility_type") or facility_type)
    if _rft in ["노인요양공동생활가정", "요양원", "주간보호", "방문요양"]:
        st.session_state["sidebar_facility_type"] = _rft
        facility_type = _rft
    if _pend_restore_doc.get("org_name"):
        st.session_state[f"org_name_{facility_type}"] = str(_pend_restore_doc["org_name"]).strip()
    st.session_state["org_profile_flash"] = (
        f"🔄 [{_pend_restore_doc['doc_no']}] {_pend_restore_doc.get('org_name', '')} "
        f"({_pend_restore_doc.get('form_type', '')}) 작업 화면 복원 완료"
    )

_pend_new_reset = st.session_state.pop("_pending_new_client_reset", None)
if _pend_new_reset:
    _rft = str(_pend_new_reset)
    st.session_state[f"org_name_{_rft}"] = ""
    st.session_state[f"org_code_{_rft}"] = ""
    st.session_state[f"org_rep_{_rft}"] = ""
    st.session_state[f"org_tel_{_rft}"] = ""
    st.session_state[f"org_fax_{_rft}"] = ""
    st.session_state[f"org_addr_{_rft}"] = ""
    st.session_state["active_client_profile_id"] = ""
    st.session_state["active_client_profile_doc_no"] = ""
    st.session_state["org_profile_flash"] = "✍️ 신규 기관 직접 입력 모드로 초기화되었습니다. 정보를 입력한 뒤 저장하세요."

_pend_org_upd = st.session_state.pop("_pending_org_name_update", None)
if isinstance(_pend_org_upd, (tuple, list)) and len(_pend_org_upd) == 2:
    _p_ft, _p_nm = _pend_org_upd
    st.session_state[f"org_name_{_p_ft}"] = str(_p_nm)

st.sidebar.markdown(
    "<style>"
    ".st-key-btn_sb_new_direct_input button { border-radius: 999px !important; background: linear-gradient(145deg,#1E293B,#0F172A) !important; border: 1px solid rgba(245,208,138,0.55) !important; padding: 6px 8px !important; min-height: 38px !important; }"
    ".st-key-btn_sb_new_direct_input button p { font-size: 11.8px !important; font-weight: 700 !important; color: #F5D08A !important; line-height: 1.25 !important; }"
    ".st-key-btn_sb_open_saved_clients button { border-radius: 999px !important; background: linear-gradient(135deg,rgba(15,61,62,0.92),rgba(14,116,144,0.75)) !important; border: 1px solid rgba(52,211,153,0.65) !important; padding: 6px 8px !important; min-height: 38px !important; box-shadow: 0 3px 10px rgba(16,185,129,0.22) !important; }"
    ".st-key-btn_sb_open_saved_clients button p { font-size: 11.8px !important; font-weight: 700 !important; color: #ECFDF5 !important; line-height: 1.25 !important; }"
    "</style>",
    unsafe_allow_html=True,
)

with st.sidebar.expander("🏢 기관 정보 · 거래처 선택", expanded=bool(st.session_state.get("org_profile_flash"))):
    if is_admin_user or is_demo_user:
        _saved_cnt = len(saved_clients_registry)
        _mb1, _mb2 = st.columns(2, gap="small")
        with _mb1:
            if st.button("✍️ 신규 직접 입력", key="btn_sb_new_direct_input", use_container_width=True):
                st.session_state["_pending_new_client_reset"] = facility_type
                st.rerun()
        with _mb2:
            if st.button(f"🏢 저장된 기관 ({_saved_cnt})", key="btn_sb_open_saved_clients", use_container_width=True):
                show_saved_clients_dialog(saved_clients_registry, gsheets_connected)

        _cur_preview_nm = str(st.session_state.get(f"org_name_{facility_type}", f"행복 {facility_type}") or "").strip() or f"행복 {facility_type}"
        st.markdown(
            "<div style='margin:6px 0 8px 0; padding:7px 10px; border-radius:10px; "
            "background:rgba(15,23,42,0.72); border:1px solid rgba(52,211,153,0.34); font-size:11.8px; color:#E2E8F0; line-height:1.4;'>"
            f"<span style='color:#6EE7B7; font-weight:700;'>● 현재 활성 기관:</span> <b>{html.escape(_cur_preview_nm)}</b> · <span style='color:#93C5FD;'>{html.escape(facility_type)}</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.session_state.setdefault(f"org_name_{facility_type}", f"행복 {facility_type}")
        org_name = st.text_input("기관명", placeholder="신규 기관명 입력 (예: 사랑이 넘치는 요양원)", key=f"org_name_{facility_type}")
    elif is_client_user:
        st.caption("※ 인증된 전용 기관으로 고정 연결되어 본인 기관 데이터만 안전하게 관리됩니다.")
        org_name = st.text_input("기관명 (인증 고정)", value=auth_state.get("name", f"행복 {facility_type}"), key=f"org_name_locked_{facility_type}", disabled=True)
    else:
        st.caption("※ 무료 체험 모드에서는 브라우저 세션에 임시 저장됩니다.")
        st.session_state.setdefault(f"org_name_{facility_type}", f"행복 {facility_type}")
        org_name = st.text_input("기관명", key=f"org_name_{facility_type}")

    _k_code = f"org_code_{facility_type}"
    _k_rep = f"org_rep_{facility_type}"
    _k_tel = f"org_tel_{facility_type}"
    _k_fax = f"org_fax_{facility_type}"
    _k_addr = f"org_addr_{facility_type}"
    st.session_state.setdefault(_k_code, "")
    st.session_state.setdefault(_k_rep, "홍대표")
    st.session_state.setdefault(_k_tel, "031-000-0000")
    st.session_state.setdefault(_k_fax, "")
    st.session_state.setdefault(_k_addr, "경기도 성남시 분당구 판교로 123")
    org_code = st.text_input(
        "장기요양기관기호 (선택)",
        placeholder="숫자 11자리 입력 시 자동 하이픈 (예: 2-41000-00001)",
        key=_k_code,
        on_change=_fmt_org_code_state,
        args=(_k_code,),
    )
    org_rep = st.text_input("대표자(시설장) 성명", key=_k_rep)
    org_tel = st.text_input(
        "기관 전화번호",
        placeholder="숫자만 입력 시 자동 하이픈 (예: 031-593-7512)",
        key=_k_tel,
        on_change=_fmt_org_phone_state,
        args=(_k_tel,),
    )
    org_fax = st.text_input(
        "기관 팩스번호 (선택)",
        placeholder="숫자만 입력 시 자동 하이픈 (예: 031-000-0001)",
        key=_k_fax,
        on_change=_fmt_org_phone_state,
        args=(_k_fax,),
    )
    org_addr = st.text_input("기관 주소 (소재지)", key=_k_addr)
    org_entity_type = st.selectbox(
        "운영주체 구분",
        ENTITY_TYPE_OPTIONS,
        key="org_entity_type_select",
    )

    _cur_org_clean = org_name.strip() or f"행복 {facility_type}"
    _cur_code_fmt = format_ltc_org_code(org_code)
    _cur_tel_fmt = format_korean_phone(org_tel)
    _cur_fax_fmt = format_korean_phone(org_fax)

    if st.button("💾 현재 거래처 정보 저장/수정", key=f"btn_save_client_cur_{facility_type}", type="primary", use_container_width=True):
        _matched_info = saved_clients_registry.get((_cur_org_clean, facility_type)) or {}
        _exist_pid = st.session_state.get("active_client_profile_id") or _matched_info.get("profile_id") or None
        _exist_dno = st.session_state.get("active_client_profile_doc_no") or _matched_info.get("doc_no") or None
        _sid, _dno, _ok_sh = save_client_profile_record(
            gsheets_connected, facility_type, _cur_org_clean, _cur_code_fmt,
            org_rep.strip(), _cur_tel_fmt, _cur_fax_fmt, org_addr.strip(),
            existing_profile_id=_exist_pid, existing_doc_no=_exist_dno, as_new=False,
        )
        st.session_state["active_client_profile_id"] = _sid
        st.session_state["active_client_profile_doc_no"] = _dno
        st.session_state["_pending_client_pick"] = f"{_cur_org_clean} · {facility_type}"
        st.session_state["org_profile_flash"] = f"✅ [{_cur_org_clean}] 거래처 정보가 {'구글 시트에 영구 저장' if _ok_sh else '세션에 저장'}되었습니다."
        st.rerun()
    if st.button("📋 새 기관명으로 별도 저장", key=f"btn_save_client_new_{facility_type}", use_container_width=True, disabled=is_client_user):
        _sid, _dno, _ok_sh = save_client_profile_record(
            gsheets_connected, facility_type, _cur_org_clean, _cur_code_fmt,
            org_rep.strip(), _cur_tel_fmt, _cur_fax_fmt, org_addr.strip(),
            as_new=True,
        )
        st.session_state["active_client_profile_id"] = _sid
        st.session_state["active_client_profile_doc_no"] = _dno
        st.session_state["_pending_client_pick"] = f"{_cur_org_clean} · {facility_type}"
        st.session_state["org_profile_flash"] = f"✅ [{_cur_org_clean}] 신규 거래처로 {'구글 시트에 별도 저장' if _ok_sh else '세션에 별도 저장'}되었습니다."
        st.rerun()
    if st.session_state.get("org_profile_flash"):
        st.success(st.session_state.pop("org_profile_flash"))

agency_info = {
    "name": org_name.strip() or f"행복 {facility_type}",
    "code": format_ltc_org_code(org_code),
    "rep": org_rep.strip(),
    "tel": format_korean_phone(org_tel),
    "fax": format_korean_phone(org_fax),
    "addr": org_addr.strip(),
    "entity_type": org_entity_type,
}
st.session_state["active_org_name"] = agency_info["name"]
st.session_state["active_facility_type"] = facility_type

# 현재 선택된 거래처(기관명 + 기관유형) 데이터만 엄격히 필터링
org_beneficiaries = filter_records_by_org(op_db.get("beneficiaries", []), agency_info["name"], facility_type)
org_staff_rows = filter_records_by_org(op_db.get("staff", []), agency_info["name"], facility_type)
org_closings_rows = filter_records_by_org(op_db.get("closings", []), agency_info["name"], facility_type)
_s_clients_cols = ["client_id", "facility_type", "name", "grade", "copay_rate", "status", "start_date", "end_date", "monthly_days", "overnight_days", "service_unit", "room_extra_fee"]
_s_staff_cols = ["staff_id", "facility_type", "name", "role", "emp_type", "status", "hire_date", "work_hours", "base_salary", "fixed_allowance", "night_shifts"]
df_clients = beneficiaries_to_clients_df(org_beneficiaries, _s_clients_cols)
df_staff = staff_to_staff_df(org_staff_rows, _s_staff_cols)
df_closing = pd.DataFrame(org_closings_rows) if org_closings_rows else pd.DataFrame()

active_salaries = dict(DEFAULT_SALARIES)
owner_concurrent = False
hourly_ratio_pct = int(round(float(rates.get("hourly_caregiver_ratio", 0.75)) * 100))
home_pay_mode = "매출 비율 방식 (%)"
home_base_wage = 10500
home_avg_visit_hours = 3.0
home_weekly_days = 5
home_grade_sim = None
facility_grade_sim = None
direct_labor_cost = 0
director_gross_pay = 0
variable_caregiver_cost = 0
doctor_contract_cost = 0
fixed_safety_cost = 0
property_info = {"tenure": "임대차 운영", "is_owned": False, "equity": 0, "loan": 0, "loan_rate": 0.0, "rent_label": "임대료 및 금융비용"}

if app_mode == "실제 운영 모드 (구글 시트)":
    res = calc_operating_mode(facility_type, df_fees, rates, df_clients, df_staff, df_costs)
    current_n, avg_days = res["current_n"], res["avg_days"]
    total_care_revenue, non_covered_revenue = res["total_care_revenue"], res["non_covered_revenue"]
    actual_staff, total_labor_cost, direct_labor_cost = res["actual_staff"], res["total_labor_cost"], res["direct_labor_cost"]
    fixed_rent, fixed_util, total_var_cost = res["fixed_rent"], res["fixed_util"], res["total_var_cost"]
    legal_staff = calc_legal_staff(facility_type, current_n)
    with st.sidebar.expander(f"👥 수급자 등급인원 (총 {current_n}명)", expanded=False):
        st.info(f"실제 운영 모드 적용 중: 현재 [{agency_info['name']}] 이용중·입원중 수급자 {current_n}명 기준으로 자동 집계됩니다.")
    with st.sidebar.expander("💰 이용일수 · 지출 · 급여단가", expanded=False):
        st.info("실제 운영 모드에서는 구글 시트에 등록된 수급자·종사자·고정비 데이터를 기준으로 손익이 계산됩니다.")
else:
    sim_defaults = {
        "노인요양공동생활가정": {"min": 1, "max": 9, "n": 8, "days": 30, "rent": 2000000, "util": 1200000, "safety": 250000, "var": 250000},
        "요양원": {"min": 5, "max": 100, "n": 27, "days": 30, "rent": 5000000, "util": 3100000, "safety": 700000, "var": 250000},
        "주간보호": {"min": 5, "max": 60, "n": 25, "days": 22, "rent": 5000000, "util": 2500000, "safety": 400000, "var": 130000},
        "방문요양": {"min": 5, "max": 100, "n": 22, "days": 22, "rent": 1000000, "util": 500000, "safety": 150000, "var": 20000},
    }
    dcfg = sim_defaults[facility_type]
    default_grades = FACILITY_DEFAULT_GRADES[facility_type]
    full_grades = FACILITY_FULL_GRADES[facility_type]
    grade_keys = list(default_grades.keys())
    max_per_grade = 9 if facility_type == "노인요양공동생활가정" else 50
    _keep_grade_open_key = f"keep_grade_exp_open_{facility_type}"
    _occ_mode_key = f"sim_occ_mode_{facility_type}"
    st.session_state.setdefault(_occ_mode_key, "93%")

    # 가동률 프리셋 버튼 클릭 시 위젯 재생성 전 안전하게 등급 인원 반영
    _pend_preset = st.session_state.pop("_pending_grade_preset", None)
    if isinstance(_pend_preset, tuple) and len(_pend_preset) == 2 and _pend_preset[0] == facility_type:
        _pmode = _pend_preset[1]
        _src_map = full_grades if _pmode == "100%" else default_grades
        for _gk, _gv in _src_map.items():
            st.session_state[f"sim_grade_{facility_type}_{_gk}"] = int(_gv)
        st.session_state[_occ_mode_key] = _pmode
        st.session_state[_keep_grade_open_key] = True

    for _gk in grade_keys:
        st.session_state.setdefault(f"sim_grade_{facility_type}_{_gk}", int(default_grades[_gk]))

    total_beneficiaries = sum(
        int(st.session_state.get(f"sim_grade_{facility_type}_{gname}", default_grades[gname]))
        for gname in grade_keys
    )

    def _mark_grade_exp_open(_k=_keep_grade_open_key):
        st.session_state[_k] = True

    # ==========================================================================
    # [버튼 3] 👥 수급자 등급별 인원 설정 (총 O명 · 인지지원등급 포함)
    # ==========================================================================
    with st.sidebar.expander(
        f"👥 수급자 등급인원 (총 {total_beneficiaries}명)",
        expanded=bool(st.session_state.get(_keep_grade_open_key, False)),
    ):
        _cur_occ_mode = st.session_state.get(_occ_mode_key, "93%")
        _oc1, _oc2 = st.columns(2, gap="small")
        with _oc1:
            if st.button(
                "🛡️ 보수적 현실 (~93%)",
                key=f"btn_occ_93_{facility_type}",
                type=("primary" if _cur_occ_mode != "100%" else "secondary"),
                use_container_width=True,
            ):
                st.session_state["_pending_grade_preset"] = (facility_type, "93%")
                st.rerun()
        with _oc2:
            if st.button(
                "📈 정원 만실 (100%)",
                key=f"btn_occ_100_{facility_type}",
                type=("primary" if _cur_occ_mode == "100%" else "secondary"),
                use_container_width=True,
            ):
                st.session_state["_pending_grade_preset"] = (facility_type, "100%")
                st.rerun()
        grade_counts = {}
        _is_inpatient_fac = facility_type in ("요양원", "노인요양공동생활가정")
        for gi in range(0, len(grade_keys), 2):
            gcols = st.columns(2, gap="small")
            for gj, gname in enumerate(grade_keys[gi:gi + 2]):
                with gcols[gj]:
                    if _is_inpatient_fac and gname == "인지지원등급":
                        st.session_state[f"sim_grade_{facility_type}_인지지원등급"] = 0
                        grade_counts[gname] = st.number_input(
                            "인지지원 (입소불가)", min_value=0, max_value=0,
                            step=1,
                            key=f"sim_grade_{facility_type}_{gname}",
                            disabled=True,
                        )
                    else:
                        short_lbl = "인지지원등급" if gname == "인지지원등급" else gname
                        grade_counts[gname] = st.number_input(
                            short_lbl, min_value=0, max_value=max_per_grade,
                            step=1,
                            key=f"sim_grade_{facility_type}_{gname}",
                            on_change=_mark_grade_exp_open,
                        )
        if _is_inpatient_fac:
            st.caption("※ 인지지원등급은 시설급여 입소 불가 · 재가급여(주·야간보호 등) 전용입니다.")
        current_n = sum(grade_counts.values())
        st.markdown(f'<div class="sidebar-amt">총 수급자 수 (현원): {current_n}명</div>', unsafe_allow_html=True)
        st.caption(
            "📌 [가동률 기준: 정원 대비 100% 만실 기준 적용]"
            if _cur_occ_mode == "100%" else
            "📌 [가동률 기준: 보수적 현실 가동(약 89~93%) 반영]"
        )
        if facility_type == "노인요양공동생활가정" and current_n > 9:
            st.warning("⚠️ 공동생활가정은 정원 9인 이하 시설입니다.")

    # ==========================================================================
    # [버튼 4] 💰 이용일수 · 부동산 권원 · 지출 · 급여 단가 설정
    # ==========================================================================
    with st.sidebar.expander("💰 이용일수 · 지출 · 급여단가", expanded=False):
        avg_days = st.number_input("월 평균 이용일수", 1, 31, dcfg["days"], key=f"sim_days_{facility_type}")
        if facility_type == "방문요양":
            home_avg_visit_hours = st.number_input(
                "수급자 1인당 일 방문시간 (최대 4시간)",
                min_value=1.0, max_value=4.0, value=3.0, step=0.5,
                key="sim_home_visit_hours",
            )
            _vmin = int(round(home_avg_visit_hours * 60))
            _vfee = HOME_CARE_TIME_FEES.get(_vmin, 57020)
            st.markdown(f'<div class="sidebar-amt">{_vmin}분 고시 수가: {_vfee:,} 원 / 회</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:2px;">🏛️ 부동산 권원 형태 (소유권 vs 임대차)</div>', unsafe_allow_html=True)
        if facility_type == "요양원":
            _tenure_opts = [
                "자가·매입 운영 (건물·토지 소유권 확보 · 법정 원칙)",
                "특례 임차 운영 (쌍방 법인·등기 대항력 특례)",
            ]
        elif facility_type == "노인요양공동생활가정":
            _tenure_opts = [
                "임대차 운영 (대항력·선순위 제한권리 부재 요건)",
                "자가·매입 운영 (건물·토지 소유권 확보)",
            ]
        else:
            _tenure_opts = [
                "임대차 운영 (일반 상가·건물 임차)",
                "자가·매입 운영 (건물·토지 소유권 확보)",
            ]
        property_tenure = st.selectbox(
            "부동산 권원 형태",
            _tenure_opts,
            key=f"sim_property_tenure_{facility_type}",
            label_visibility="collapsed",
        )
        if facility_type == "요양원":
            st.caption("※ 노인복지법 시행규칙 [별표 4] 제2호: 일반 10인 이상 요양원은 토지·건물 소유권 확보 및 제한물권 말소 필수 / 법인 간 특례 임차만 예외 허용")
        elif facility_type == "노인요양공동생활가정":
            st.caption("※ 노인복지법 시행규칙 제20조·[별표 4] 제2호 나목: 9인 이하 공동생활가정은 선순위 제한물권 말소·대항력 확보 시 임대차 운영 가능")

        is_owned_property = property_tenure.startswith("자가·매입")
        if is_owned_property:
            _def_eq_man = 100000 if facility_type == "요양원" else (30000 if facility_type in ("노인요양공동생활가정", "주간보호") else 5000)
            _def_ln_man = 80000 if facility_type == "요양원" else (20000 if facility_type in ("노인요양공동생활가정", "주간보호") else 0)
            _eq_man = st.number_input("매입·인수 자기자본 (만원)", min_value=0, value=_def_eq_man, step=5000, key=f"sim_prop_eq_{facility_type}")
            _ln_man = st.number_input("시설 담보대출 원금 (만원)", min_value=0, value=_def_ln_man, step=5000, key=f"sim_prop_ln_{facility_type}")
            _ln_rate = st.number_input("담보대출 연 이자율 (%)", min_value=0.0, max_value=20.0, value=4.5, step=0.1, format="%.1f", key=f"sim_prop_rate_{facility_type}")
            _eq_won = int(_eq_man) * 10000
            _ln_won = int(_ln_man) * 10000
            fixed_rent = int(round(_ln_won * (_ln_rate / 100.0) / 12.0))
            st.markdown(
                f'<div class="sidebar-amt">월 담보대출 이자: {fixed_rent:,} 원<br>'
                f'<span style="font-size:11px; color:#94A3B8;">총 매입가 {(_eq_man + _ln_man):,}만원 (임대료 0원)</span></div>',
                unsafe_allow_html=True,
            )
            property_info = {
                "tenure": property_tenure, "is_owned": True,
                "equity": _eq_won, "loan": _ln_won, "loan_rate": _ln_rate,
                "rent_label": "시설 담보대출 이자 (금융비용)",
            }
        else:
            fixed_rent = st.number_input("월 임대료 / 금융비용 (원)", min_value=0, value=dcfg["rent"], step=500000, key=f"sim_rent_{facility_type}")
            st.markdown(f'<div class="sidebar-amt">{fixed_rent:,} 원</div>', unsafe_allow_html=True)
            property_info = {
                "tenure": property_tenure, "is_owned": False,
                "equity": 0, "loan": 0, "loan_rate": 0.0,
                "rent_label": "임대료 및 금융비용",
            }
        fixed_util = st.number_input("공과금 / 세탁외주 / 차량 (원)", min_value=0, value=dcfg["util"], step=100000, key=f"sim_util_{facility_type}")
        st.markdown(f'<div class="sidebar-amt">{fixed_util:,} 원</div>', unsafe_allow_html=True)
        fixed_safety_cost = st.number_input("배상책임보험 · 소방안전점검비 (원)", min_value=0, value=dcfg["safety"], step=50000, key=f"sim_safety_{facility_type}")
        st.markdown(f'<div class="sidebar-amt">{fixed_safety_cost:,} 원</div>', unsafe_allow_html=True)
        var_cost_per_n = st.number_input("수급자 1인당 변동비 (원)", min_value=0, value=dcfg["var"], step=10000, key=f"sim_var_{facility_type}")
        st.markdown(f'<div class="sidebar-amt">{var_cost_per_n:,} 원</div>', unsafe_allow_html=True)
        if facility_type == "방문요양":
            home_pay_mode = st.radio(
                "요양보호사 인건비 계산 방식",
                ["매출 비율 방식 (%)", "상세 보수표 시급 연동 방식"],
                key="sim_home_pay_mode",
            )
            if home_pay_mode == "매출 비율 방식 (%)":
                hourly_ratio_pct = st.slider("시급제 요양보호사 인건비 비율 (%)", 60, 80, 68, 1, key="sim_hourly_ratio_pct")
            else:
                home_base_wage = st.number_input("기준 기본시급 (원)", min_value=9860, max_value=30000, value=10500, step=100, key="sim_home_base_wage")
                st.markdown(f'<div class="sidebar-amt">{home_base_wage:,} 원 / 시간</div>', unsafe_allow_html=True)
                home_weekly_days = st.number_input("주 근무일수 (일)", min_value=1, max_value=6, value=5, step=1, key="sim_home_weekly_days")
        st.markdown("---")
        st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin-bottom:2px;">💼 직종별 월 급여 단가 설정 (2026년 시세)</div>', unsafe_allow_html=True)
        st.caption("※ 입력한 월 기본급에 4대보험·퇴직금(18.83%)이 자동 가산됩니다.")
        _dir_default = FACILITY_DIRECTOR_SALARIES.get(facility_type, DEFAULT_SALARIES["시설장"])
        sal_director = st.number_input("시설장 월 기본급 (원)", min_value=0, value=_dir_default, step=100000, key=f"sal_director_{facility_type}")
        st.markdown(f'<div class="sidebar-amt">{sal_director:,} 원</div>', unsafe_allow_html=True)
        sal_sw = st.number_input("사회복지사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["사회복지사"], step=100000, key="sal_sw")
        st.markdown(f'<div class="sidebar-amt">{sal_sw:,} 원</div>', unsafe_allow_html=True)
        sal_nurse = st.number_input("간호(조무)사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["간호(조무)사"], step=100000, key="sal_nurse")
        st.markdown(f'<div class="sidebar-amt">{sal_nurse:,} 원</div>', unsafe_allow_html=True)
        sal_pt = st.number_input("물리(작업)치료사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["물리치료사"], step=100000, key="sal_pt")
        st.markdown(f'<div class="sidebar-amt">{sal_pt:,} 원</div>', unsafe_allow_html=True)
        sal_cg = st.number_input("요양보호사 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["요양보호사"], step=50000, key="sal_cg")
        st.markdown(f'<div class="sidebar-amt">{sal_cg:,} 원</div>', unsafe_allow_html=True)
        sal_cook = st.number_input("조리원 월 기본급 (원)", min_value=0, value=DEFAULT_SALARIES["조리원"], step=50000, key="sal_cook")
        st.markdown(f'<div class="sidebar-amt">{sal_cook:,} 원</div>', unsafe_allow_html=True)
        sal_doctor = st.number_input("촉탁의사 월 계약보수 (원 · 4대보험 미적용)", min_value=0, value=DEFAULT_SALARIES["촉탁의사"], step=100000, key="sal_doctor")
        st.markdown(f'<div class="sidebar-amt">{sal_doctor:,} 원</div>', unsafe_allow_html=True)
        active_salaries["시설장"] = sal_director
        active_salaries["사무국장"] = DEFAULT_SALARIES["사무국장"]
        active_salaries["사회복지사"] = sal_sw
        active_salaries["간호/물리치료사"] = sal_nurse
        active_salaries["간호(조무)사"] = sal_nurse
        active_salaries["물리치료사"] = sal_pt
        active_salaries["요양보호사"] = sal_cg
        active_salaries["조리원"] = sal_cook
        active_salaries["촉탁의사"] = sal_doctor

    total_var_cost = current_n * var_cost_per_n
    if facility_type == "방문요양":
        home_grade_sim = calc_home_care_grade_simulation(grade_counts, home_avg_visit_hours, avg_days)
        total_care_revenue = home_grade_sim["total_care_revenue"]
        non_covered_revenue = 0
    else:
        facility_grade_sim = calc_facility_grade_simulation(facility_type, grade_counts, avg_days, fac_fees)
        total_care_revenue = facility_grade_sim["total_care_revenue"]
        avg_non_covered_daily = (fac_fees["meal_fee"].iloc[0] + fac_fees["snack_fee"].iloc[0]) if not fac_fees.empty else (15000 if facility_type in ["요양원", "노인요양공동생활가정"] else 7000)
        non_covered_revenue = int(current_n * avg_non_covered_daily * avg_days)
    legal_staff = calc_legal_staff(facility_type, current_n)
    actual_staff, total_labor_cost = {}, 0

# ==============================================================================
# [버튼 5] 🎯 등급판정 시뮬레이터 & 산정기준 (사이드바 계층 통합)
# ==============================================================================
with st.sidebar.expander("🎯 등급판정 · 산정기준표", expanded=False):
    if st.button("🎯 52항목 정밀 판정 시뮬레이터 열기", key=f"btn_sb_open_52sim_{facility_type}", type="primary", use_container_width=True):
        show_grade_criteria_dialog(facility_type)
    st.markdown('<div style="font-size:12px; font-weight:700; color:#93C5FD; margin:8px 0 4px 0;">📋 등급별 요양인정점수 구간표</div>', unsafe_allow_html=True)
    _sb_g_rows = ""
    for _g, _rng, _ in GRADE_CRITERIA_ROWS:
        _et, _ek = grade_facility_eligibility(_g, facility_type)
        _ec = "#6EE7B7" if _ek == "ok" else ("#FDE68A" if _ek == "warn" else "#FCA5A5")
        _short_e = "가능" if _ek == "ok" else ("예외" if _ek == "warn" else "불가")
        _sb_g_rows += f"<tr><td style='padding:4px 5px; font-weight:700; color:#F8FAFC;'>{_g}</td><td style='padding:4px 5px; color:#CBD5E1;'>{_rng}</td><td style='padding:4px 5px; text-align:center; color:{_ec}; font-weight:700;'>{_short_e}</td></tr>"
    st.markdown(
        f"""
        <table style="width:100%; border-collapse:collapse; font-size:11.2px; background:rgba(15,23,42,0.55); border:1px solid #2A3447; border-radius:6px; overflow:hidden; margin-bottom:8px;">
            <thead><tr style="background:rgba(30,41,59,0.85); color:#94A3B8;"><th style="padding:4px 5px; text-align:left;">등급</th><th style="padding:4px 5px; text-align:left;">인정점수</th><th style="padding:4px 5px; text-align:center;">{html.escape(facility_type[:4])}</th></tr></thead>
            <tbody>{_sb_g_rows}</tbody>
        </table>
        <div style="background:rgba(15,23,42,0.55); border:1px solid #2A3447; border-radius:6px; padding:7px 9px; font-size:11.3px; color:#CBD5E1; line-height:1.55; margin-bottom:8px;">
            <b style="color:#6EE7B7;">🧭 요양인정점수 산정 4단계</b><br>
            ① 공단 방문조사 (5영역 52항목)<br>
            ② 의사소견서 제출 (질병·치매 확인)<br>
            ③ 8개 서비스군 환산 알고리즘 산출<br>
            ④ 등급판정위원회 최종 심의·의결
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("⚖️ 근거 법령 실시간 조회 (시행령 제7조·법 제15조)", key=f"btn_sb_grade_law_{facility_type}", use_container_width=True):
        show_grade_law_dialog()

# ==============================================================================
# [버튼 6] 📂 영구 저장 문서함 (구글 시트 팝업 뷰어)
# ==============================================================================
st.sidebar.markdown('<div style="margin-top:8px;"></div>', unsafe_allow_html=True)
if st.sidebar.button("📂 영구 저장 문서함 (구글 시트)", key="btn_sidebar_saved_docs", use_container_width=True):
    show_saved_docs_archive_dialog(gsheets_connected, agency_info, facility_type, is_admin_user=is_admin_user)

# ==============================================================================
# [맨 하단] 구분선 + 로그아웃 버튼 (실수 방지)
# ==============================================================================
st.sidebar.markdown('<div style="margin-top:16px; border-top:1px solid rgba(148,163,184,0.22); padding-top:10px;"></div>', unsafe_allow_html=True)
if st.sidebar.button("🚪 로그아웃", key="btn_sidebar_logout", use_container_width=True):
    for _k in ("auth_state", "admin_selected_client_code", "custom_apps_script_url", "edit_b_id", "edit_s_id", "sidebar_app_mode"):
        st.session_state.pop(_k, None)
    st.cache_data.clear()
    st.rerun()

FACILITY_GRADIENTS = {
    "노인요양공동생활가정": "linear-gradient(135deg, #0EA5E9 0%, #10B981 100%)",
    "요양원": "linear-gradient(135deg, #3B82F6 0%, #6366F1 100%)",
    "주간보호": "linear-gradient(135deg, #F59E0B 0%, #F43F5E 100%)",
    "방문요양": "linear-gradient(135deg, #14B8A6 0%, #3B82F6 100%)",
}
st.markdown(
    f"""
    <div class="hero-header">
        <div class="hero-sublabel">CARE INSIGHT ENTERPRISE · LONG-TERM CARE MANAGEMENT</div>
        <div class="hero-title" style="font-size:26px; font-weight:800; letter-spacing:-0.025em; margin-bottom:2px;">장기요양기관 통합 경영 · 인사 · 감사 솔루션</div>
        <div class="hero-facility-glass">
            <span>🏥 {html.escape(agency_info['name'])}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
_ai_top_sp, _ai_top_btn = st.columns([0.82, 0.18])
with _ai_top_btn:
    if st.button("✦ AI 실무 자문", key="btn_open_ai_consult_top", type="primary", use_container_width=True):
        st.session_state["open_ai_consult_modal"] = True
if facility_type == "방문요양":
    tab1, tab2, tab3, tab4, tab_home, tab_audit, tab_forms, tab_law = st.tabs(["◈ 손익 대시보드", "▤ 수지분석 리포트", "＋ 수급자·종사자 등록/수정", "◷ 월별 마감 및 추이", "₩ 방문요양 보수·퇴직금", "❖ 감사 대비 체크리스트", "✦ 실무서식", "⚖ 회계·장기요양 법령"])
else:
    tab1, tab2, tab3, tab4, tab_audit, tab_forms, tab_law = st.tabs(["◈ 손익 대시보드", "▤ 수지분석 리포트", "＋ 수급자·종사자 등록/수정", "◷ 월별 마감 및 추이", "❖ 감사 대비 체크리스트", "✦ 실무서식", "⚖ 회계·장기요양 법령"])
    tab_home = None

with tab1:
    with st.container(border=True):
        s1_h1, s1_h2 = st.columns([0.46, 0.54], vertical_alignment="center")
        with s1_h1:
            st.markdown('<div class="section-title-flat"><span class="section-num">1</span> 규모 연동 종사자 배치 및 인건비</div>', unsafe_allow_html=True)
        with s1_h2:
            director_mode = st.selectbox(
                "시설장 배치 구분",
                DIRECTOR_MODES,
                index=0,
                key=f"sim_director_mode_{facility_type}",
            )
            director_is_hired = (director_mode == DIRECTOR_MODES[0])
            director_is_owner_paid = (director_mode == DIRECTOR_MODES[1])
            director_is_owner_unpaid = (director_mode == DIRECTOR_MODES[2])
            owner_concurrent = not director_is_owner_unpaid
        st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
        director_base_pay = int(active_salaries.get("시설장", FACILITY_DIRECTOR_SALARIES.get(facility_type, DEFAULT_SALARIES["시설장"])))
        active_salaries["시설장"] = director_base_pay
        if app_mode == "시뮬레이션 모드":
            ins_rate = float(rates.get("employer_ins_rate", 0.105))
            sev_rate = float(rates.get("severance_rate", 0.0833))
            for idx, (role, req_cnt) in enumerate(legal_staff.items()):
                if idx % 4 == 0:
                    cols = st.columns(4)
                with cols[idx % 4]:
                    if role == "조리원" and facility_type in ("요양원", "노인요양공동생활가정"):
                        _cook_lbl = f"{role}\n(법정 0명 · 선택 배치)" if facility_type == "노인요양공동생활가정" else f"{role}\n(법정 {req_cnt}명)"
                        act_cnt = st.number_input(
                            _cook_lbl,
                            min_value=0.0, max_value=20.0, value=float(req_cnt), step=0.5, format="%.1f",
                            key=f"sim_{facility_type}_{role}",
                        )
                    elif role == "요양보호사" and facility_type == "요양원":
                        _def_cg = max(15, req_cnt + 1) if current_n >= 25 else (req_cnt + 1 if req_cnt > 0 else 0)
                        act_cnt = st.number_input(
                            f"{role}\n(법정 {req_cnt}명 · 여유 +1 권장)",
                            0, 50, _def_cg, key=f"sim_{facility_type}_{role}",
                        )
                    else:
                        act_cnt = st.number_input(f"{role}\n(법정 {req_cnt}명)", 0, 50, req_cnt, key=f"sim_{facility_type}_{role}")
                    actual_staff[role] = act_cnt
                    if role == "조리원" and facility_type == "노인요양공동생활가정":
                        if act_cnt > 0:
                            st.markdown(f'<div class="staff-status status-extra">선택 배치 (+{round(act_cnt, 1):g}명)</div>', unsafe_allow_html=True)
                        else:
                            st.markdown('<div class="staff-status status-opt">선택 배치 (미배치 · 0명)</div>', unsafe_allow_html=True)
                        st.caption("※ 법정 최소 0명(선택 배치) — 실제 채용 시 총지출에 반영되며 법정 직접인건비 의무비율(64.9%) 분자에서는 제외됩니다.")
                    elif act_cnt < req_cnt:
                        st.markdown(f'<div class="staff-status status-short">결원 {round(req_cnt - act_cnt, 1):g}명</div>', unsafe_allow_html=True)
                    elif act_cnt > req_cnt:
                        st.markdown(f'<div class="staff-status status-extra">+{round(act_cnt - req_cnt, 1):g}명 추가</div>', unsafe_allow_html=True)
                    else:
                        if role == "시설장":
                            if director_is_hired:
                                badge_txt = f"별도 채용 유급 ({director_base_pay:,}원 반영)"
                            elif director_is_owner_paid:
                                badge_txt = f"대표자 유급 겸직 ({director_base_pay:,}원 반영)"
                            else:
                                badge_txt = "대표자 무급 겸직 · 급여 0원"
                        elif role == "촉탁의사":
                            badge_txt = "계약의사 · 4대보험 미적용"
                        else:
                            badge_txt = "법정 적정"
                        st.markdown(f'<div class="staff-status status-ok">{badge_txt}</div>', unsafe_allow_html=True)
                    role_sal = director_base_pay if role == "시설장" else active_salaries.get(role, 2550000)
                    if role == "촉탁의사":
                        # 계약의사는 4대보험·퇴직금(1.1883) 미적용, 직접인건비 의무비율 제외, 촉탁의·보험·점검비 항목에 합산
                        doctor_contract_cost += int(round(act_cnt * role_sal))
                    elif role == "시설장" and not owner_concurrent:
                        role_cost = 0
                        director_gross_pay = 0
                    else:
                        role_cost = int(round(act_cnt * role_sal * (1 + ins_rate + sev_rate)))
                        if role == "시설장":
                            director_gross_pay = int(round(act_cnt * role_sal))
                        total_labor_cost += role_cost
                        if role in DIRECT_SERVICE_ROLES:
                            direct_labor_cost += role_cost
            apply_cg_bonus = True
            if facility_type == "요양원":
                default_misc = current_n // 30
                opt_cols = st.columns([0.28, 0.72], vertical_alignment="center")
                with opt_cols[0]:
                    misc_cnt = st.number_input(
                        "기타 실무 인력\n(사무원·위생원·관리인)",
                        0, 30, default_misc,
                        key=f"sim_요양원_기타실무인력_{default_misc}",
                    )
                    st.markdown('<div class="staff-status status-opt">법정 의무 아님 (선택 실무 인력)</div>', unsafe_allow_html=True)
                    if misc_cnt > 0:
                        actual_staff["기타 실무 인력"] = misc_cnt
                    total_labor_cost += int(round(misc_cnt * active_salaries.get("기타 실무 인력", 2450000) * (1 + ins_rate + sev_rate)))
                with opt_cols[1]:
                    apply_cg_bonus = st.toggle(
                        "요양보호사 추가배치 가산금 자동 반영 (법정 14명 초과 시 1인당 가산점수 연동)",
                        value=True,
                        key="sim_요양원_apply_cg_bonus",
                    )
            effective_hourly_ratio = hourly_ratio_pct / 100.0
            if facility_type == "방문요양":
                if home_pay_mode == "상세 보수표 시급 연동 방식":
                    eff_row = calc_home_caregiver_row(home_avg_visit_hours * home_weekly_days, home_base_wage, ins_rate)
                    total_service_hours = home_grade_sim["total_service_hours"] if home_grade_sim else (current_n * home_avg_visit_hours * avg_days)
                    hourly_cost = int(round(total_service_hours * eff_row["effective_hourly"]))
                    effective_hourly_ratio = (hourly_cost / total_care_revenue) if total_care_revenue > 0 else 0.0
                    total_labor_cost += hourly_cost
                    direct_labor_cost += hourly_cost
                    variable_caregiver_cost = hourly_cost
                    cap_note = f" · 한도 상한 비례조정({', '.join(home_grade_sim['capped_grades'])})" if (home_grade_sim and home_grade_sim["capped_grades"]) else ""
                    st.caption(f"※ 방문요양 상세 보수표 시급 연동 (주 {home_avg_visit_hours * home_weekly_days:.1f}h · 실질 시급 {eff_row['effective_hourly']:,}원 × 한도 내 월 총 {total_service_hours:,.1f}h{cap_note}): **{hourly_cost:,}원** 자동 합산")
                else:
                    hourly_cost = int(total_care_revenue * (hourly_ratio_pct / 100.0))
                    total_labor_cost += hourly_cost
                    direct_labor_cost += hourly_cost
                    variable_caregiver_cost = hourly_cost
                    st.caption(f"※ 방문요양 시급제 요양보호사 인건비(급여매출의 {hourly_ratio_pct}%): **{hourly_cost:,}원** 자동 합산")
        else:
            # 실제 운영 모드에서도 대표자 시설장 겸직(급여 포함·제외) 토글을 실시간 반영
            if not df_staff.empty and "role" in df_staff.columns:
                _dir_mask = (
                    (df_staff.get("facility_type", "") == facility_type)
                    & (df_staff.get("status", "재직") == "재직")
                    & (df_staff["role"] == "시설장")
                )
                _dir_df = df_staff[_dir_mask]
                if not _dir_df.empty:
                    _dir_gross = int(pd.to_numeric(_dir_df.get("base_salary", 0), errors="coerce").fillna(0).sum())
                    _ins_r = float(rates.get("employer_ins_rate", 0.105))
                    _sev_r = float(rates.get("severance_rate", 0.0833))
                    _dir_total = int(round(_dir_gross * (1 + _ins_r + _sev_r)))
                    if owner_concurrent:
                        director_gross_pay = _dir_gross
                    else:
                        director_gross_pay = 0
                        total_labor_cost = max(0, total_labor_cost - _dir_total)
            st.caption(f"구글 시트 연동 현원 **{current_n}명** | 공단부담금 **{res['total_nhis_rev']:,}원** + 본인부담금 **{res['total_copay_rev']:,}원** | 시설장 배치: **{director_mode}**")
            for idx, (role, req_cnt) in enumerate(legal_staff.items()):
                if idx % 4 == 0:
                    cols = st.columns(4)
                with cols[idx % 4]:
                    act_cnt = actual_staff.get(role, 0)
                    st.metric(f"{role} (법정 {req_cnt}명)", f"{act_cnt}명", delta=f"{round(act_cnt - req_cnt, 2):+g}명")

        shortage_alert, bonus_revenue, penalty_amount, status_msg, bonus_info = calc_bonus_penalty(
            facility_type, current_n, legal_staff, actual_staff, total_care_revenue, nhis_rate,
            apply_cg_bonus=(apply_cg_bonus if app_mode == "시뮬레이션 모드" else True),
        )
        if status_msg:
            if shortage_alert:
                st.error(status_msg)
            else:
                st.success(status_msg)
        render_bonus_summary(bonus_info)

    doctor_and_safety_cost = int(doctor_contract_cost) + int(fixed_safety_cost)
    total_revenue = total_care_revenue + non_covered_revenue + bonus_revenue - penalty_amount
    total_expense = total_labor_cost + fixed_rent + fixed_util + doctor_and_safety_cost + total_var_cost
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
                    <div class="kpi-sub">급여 {total_care_revenue:,.0f}원 · 비급여 {non_covered_revenue:,.0f}원 · 가산 +{bonus_revenue:,.0f}원</div>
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
            """,
            unsafe_allow_html=True,
        )
        if director_is_hired:
            st.markdown(
                f'<div class="bonus-bar bonus-ok">👨‍💼 시설장(별도 채용) 월 기본급: <b>{director_gross_pay:,}원</b> &nbsp;|&nbsp; 기관 순수익(대표자 몫): <b>{net_profit:,}원</b></div>',
                unsafe_allow_html=True,
            )
        elif director_is_owner_paid:
            owner_total_income = net_profit + director_gross_pay
            st.markdown(
                f'<div class="bonus-bar bonus-ok">👑 대표자 월 총수령액 (기관 순수익 + 대표자 시설장 급여): <b>{owner_total_income:,}원</b> <span style="font-size:12px; opacity:0.85;">(순수익 {net_profit:,}원 + 시설장 급여 {director_gross_pay:,}원)</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="bonus-bar bonus-none">💼 대표자 본인 무급 겸직 — 시설장 급여 0원 · 기관 순수익 전액 대표자 귀속: <b>{net_profit:,}원</b></div>',
                unsafe_allow_html=True,
            )
        if property_info.get("is_owned") and int(property_info.get("equity", 0)) > 0:
            _eq_v = int(property_info["equity"])
            _ann_v = int(net_profit) * 12
            _roi_v = (_ann_v / _eq_v) * 100.0
            _pb_v = f"약 {(_eq_v / _ann_v):.1f}년" if _ann_v > 0 else "산출 불가"
            st.markdown(
                f'<div class="bonus-bar bonus-ok" style="margin-top:6px;">🏛️ 자가·매입 투자수익률(ROI) — 자기자본 {_eq_v//10000:,}만 원 · 대출 {int(property_info.get("loan",0))//10000:,}만 원 (월 이자 {fixed_rent:,}원): <b>연 {_roi_v:.1f}% (회수기간 {_pb_v})</b></div>',
                unsafe_allow_html=True,
            )
        direct_ratio_val = render_mandatory_labor_alert(
            direct_labor_cost,
            total_care_revenue,
            mandatory_ratio_pct,
            total_labor_ratio=labor_ratio,
            owner_concurrent=owner_concurrent,
            total_revenue=total_revenue,
            non_covered_revenue=non_covered_revenue,
            total_labor_cost=total_labor_cost,
            director_gross_pay=director_gross_pay,
            facility_type=facility_type,
            actual_staff=actual_staff,
            burden_mult=(1.0 + float(rates.get("employer_ins_rate", 0.105)) + float(rates.get("severance_rate", 0.0833))),
        )
        if facility_type == "방문요양" and home_grade_sim and home_grade_sim["rows"]:
            cap_summary = f" · 한도 상한 적용: {', '.join(home_grade_sim['capped_grades'])}" if home_grade_sim["capped_grades"] else " · 전 등급 월 한도액 이내"
            with st.expander(f"📊 방문요양 등급별 매출·월 한도액 산출 내역 (1회 {home_grade_sim['visit_minutes']}분 {home_grade_sim['unit_fee']:,}원 · 월 총 {home_grade_sim['total_service_hours']:,.1f}h{cap_summary})", expanded=False):
                disp_df = pd.DataFrame([{
                    "등급": r["등급"],
                    "인원": f"{r['인원']}명",
                    "월 한도액": f"{r['월 한도액']:,}원",
                    "1인 월 매출": f"{r['1인 월 매출']:,}원",
                    "한도 이용률": f"{r['한도 이용률(%)']:.1f}%",
                    "등급 합계 매출": f"{r['등급 합계 매출']:,}원",
                    "월 제공시간": f"{r['월 제공시간(h)']:.1f}h",
                    "한도 적용": r["한도 상한 적용"],
                } for r in home_grade_sim["rows"]])
                st.dataframe(disp_df, hide_index=True, use_container_width=True)
        elif facility_grade_sim and facility_grade_sim["rows"]:
            with st.expander(f"📊 {facility_type} 등급별 매출 산출 내역 (현원 {facility_grade_sim['total_n']}명 · 월 {facility_grade_sim['avg_days']}일 · 급여매출 {facility_grade_sim['total_care_revenue']:,}원)", expanded=False):
                disp_df = pd.DataFrame([{
                    "등급": r["등급"],
                    "인원": f"{r['인원']}명",
                    "1일 수가": f"{r['1일 수가']:,}원",
                    "월 이용일수": f"{r['월 이용일수']}일",
                    "1인 월 매출": f"{r['1인 월 매출']:,}원",
                    "등급 합계 매출": f"{r['등급 합계 매출']:,}원",
                } for r in facility_grade_sim["rows"]])
                st.dataframe(disp_df, hide_index=True, use_container_width=True)
        st.markdown('<div class="chart-spacer">항목별 월간 매출·지출 구성 (단위: 원 · 월 총매출 대비 비중 %)</div>', unsafe_allow_html=True)

        _rev_denom = float(total_revenue) if total_revenue > 0 else 0.0
        _chart_rows = [
            ("급여매출", int(total_care_revenue - penalty_amount), "#3B82F6"),
            ("비급여매출", int(non_covered_revenue), "#10B981"),
            ("가산금", int(bonus_revenue), "#14B8A6"),
            ("종사자 인건비", int(total_labor_cost), "#FB7185"),
            ("고정비", int(fixed_rent + fixed_util + doctor_and_safety_cost), "#64748B"),
            ("변동비", int(total_var_cost), "#94A3B8"),
            ("예상 순수익", int(net_profit), "#F59E0B" if net_profit >= 0 else "#EF4444"),
        ]
        chart_plot_df = pd.DataFrame([
            {
                "항목": nm,
                "금액(원)": val,
                "비중(%)": round((val / _rev_denom * 100.0), 1) if _rev_denom > 0 else 0.0,
                "비중표시": f"{(val / _rev_denom * 100.0):.1f}%" if _rev_denom > 0 else "0.0%",
                "금액표시": f"{val:,}원",
                "라벨": f"{val:,}원\n({(val / _rev_denom * 100.0):.1f}%)" if _rev_denom > 0 else f"{val:,}원\n(0.0%)",
                "색상": col,
            }
            for nm, val, col in _chart_rows
        ])
        max_val = max(float(chart_plot_df["금액(원)"].max()), 1.0)
        min_val = min(float(chart_plot_df["금액(원)"].min()), 0.0)
        y_low = min_val * 1.28 if min_val < 0 else 0.0
        y_high = max_val * 1.28
        base_chart = alt.Chart(chart_plot_df).encode(
            x=alt.X(
                "항목:N",
                sort=None,
                axis=alt.Axis(labelAngle=0, title=None, labelColor="#E2E8F0", labelFontSize=12, labelPadding=8, domainColor="rgba(148,163,184,0.25)", tickColor="rgba(148,163,184,0.25)"),
            ),
            y=alt.Y(
                "금액(원):Q",
                scale=alt.Scale(domain=[y_low, y_high]),
                axis=alt.Axis(format=",.0f", title=None, labelColor="#94A3B8", labelFontSize=11, gridColor="rgba(148,163,184,0.12)", domain=False, tickSize=0),
            ),
        )
        bars = base_chart.mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=44).encode(
            color=alt.Color("색상:N", scale=None, legend=None),
            tooltip=[
                alt.Tooltip("항목:N", title="항목"),
                alt.Tooltip("금액표시:N", title="월간 금액"),
                alt.Tooltip("비중표시:N", title="총매출 대비 비중"),
            ],
        )
        labels = base_chart.mark_text(
            dy=-16,
            fontSize=11.5,
            fontWeight="bold",
            color="#F8FAFC",
            lineBreak="\n",
            clip=False,
        ).encode(
            text=alt.Text("라벨:N"),
        )
        final_chart = (bars + labels).properties(
            height=330,
            padding={"top": 28, "left": 16, "right": 24, "bottom": 10},
        ).configure_view(strokeWidth=0).configure(background="transparent")
        st.altair_chart(final_chart, use_container_width=True)
        render_legal_accounting_guide(
            net_profit, director_gross_pay, owner_concurrent, direct_ratio_val, mandatory_ratio_pct,
            entity_type=agency_info.get("entity_type", "개인사업자 운영"),
            director_mode=director_mode,
        )

with tab2:
    report_type = st.radio(
        "리포트 양식 선택",
        ["📊 기본 수지분석 리포트", "📑 창업·인수 타당성 검토 제안서"],
        horizontal=True,
        key="report_type_switch",
    )
    c1, c1_sv, c2, c3 = st.columns([2.05, 0.95, 0.95, 1.35], vertical_alignment="bottom")
    with c1:
        facility_name = st.text_input("리포트 상단 기관명", value=agency_info["name"], key=f"tab2_fac_name_{facility_type}_{agency_info['name']}")
    with c1_sv:
        if st.button("💾 기관명 반영·저장", key=f"btn_sync_tab2_org_{facility_type}", use_container_width=True, disabled=is_client_user):
            _new_fac_nm = facility_name.strip() or agency_info["name"]
            st.session_state["_pending_org_name_update"] = (facility_type, _new_fac_nm)
            st.session_state["active_org_name"] = _new_fac_nm
            _matched_info = saved_clients_registry.get((_new_fac_nm, facility_type)) or {}
            _exist_pid = st.session_state.get("active_client_profile_id") or _matched_info.get("profile_id") or None
            _exist_dno = st.session_state.get("active_client_profile_doc_no") or _matched_info.get("doc_no") or None
            _sid, _dno, _ok_sh = save_client_profile_record(
                gsheets_connected, facility_type, _new_fac_nm, agency_info.get("code", ""),
                agency_info.get("rep", ""), agency_info.get("tel", ""), agency_info.get("fax", ""),
                agency_info.get("addr", ""), existing_profile_id=_exist_pid, existing_doc_no=_exist_dno, as_new=False,
            )
            st.session_state["active_client_profile_id"] = _sid
            st.session_state["active_client_profile_doc_no"] = _dno
            st.session_state["_pending_client_pick"] = f"{_new_fac_nm} · {facility_type}"
            st.session_state["tab2_org_sync_flash"] = f"✅ 기관명 [{_new_fac_nm}] 반영 및 {'구글 시트 영구 저장' if _ok_sh else '세션 저장'} 완료"
            st.rerun()
    if st.session_state.get("tab2_org_sync_flash"):
        st.success(st.session_state.pop("tab2_org_sync_flash"))
    with c2:
        bw_mode = st.checkbox("흑백 인쇄 모드", value=False, disabled=(report_type != "📊 기본 수지분석 리포트"))
    with st.expander("📝 현장 추가 상담 메모 입력 (선택 — 2페이지 상담 메모란 하단에 자동 병기)", expanded=False):
        tab2_custom_memo = st.text_area(
            "현장 추가 상담 메모",
            placeholder="예: 건물주 임대료 6개월 유예 협의 완료 / 간호조무사 1명 추가 채용 검토 중...",
            height=76,
            key=f"tab2_custom_memo_{facility_type}",
            label_visibility="collapsed",
        )
    report_agency_info = {**agency_info, "name": facility_name.strip() or agency_info["name"]}
    report_rates = {**rates, "hourly_caregiver_ratio": effective_hourly_ratio} if (app_mode == "시뮬레이션 모드" and facility_type == "방문요양") else rates
    if report_type == "📊 기본 수지분석 리포트":
        active_report_html = render_a4_report(
            facility_name, facility_type, current_n, avg_days, legal_staff, actual_staff, active_salaries, report_rates,
            total_care_revenue, non_covered_revenue, bonus_revenue, penalty_amount, total_revenue,
            total_labor_cost, fixed_rent, fixed_util, total_var_cost, total_expense, net_profit, labor_ratio, bw_mode,
            home_grade_summary=home_grade_sim,
            facility_grade_summary=facility_grade_sim,
            owner_concurrent=owner_concurrent,
            director_gross_pay=director_gross_pay,
            direct_ratio=direct_ratio_val,
            mandatory_ratio_pct=mandatory_ratio_pct,
            agency_info=report_agency_info,
            direct_labor_cost=direct_labor_cost,
            custom_memo=tab2_custom_memo,
            doctor_contract_cost=doctor_contract_cost,
            fixed_safety_cost=fixed_safety_cost,
            variable_caregiver_cost=variable_caregiver_cost,
            property_info=property_info,
            director_mode=director_mode,
        )
        rep_form_name = "기본 수지분석 리포트"
    else:
        active_report_html = render_feasibility_proposal_a4(
            facility_name, facility_type, current_n, avg_days, total_care_revenue, non_covered_revenue,
            bonus_revenue, penalty_amount, total_revenue, total_labor_cost, fixed_rent, fixed_util,
            total_var_cost, total_expense, net_profit, labor_ratio, bonus_info,
            owner_concurrent, director_gross_pay,
            direct_labor_cost, direct_ratio_val, mandatory_ratio_pct, variable_caregiver_cost=variable_caregiver_cost,
            agency_info=report_agency_info, actual_staff=actual_staff, salaries=active_salaries, rates=report_rates,
            custom_memo=tab2_custom_memo, facility_grade_summary=facility_grade_sim, home_grade_summary=home_grade_sim,
            doctor_contract_cost=doctor_contract_cost, fixed_safety_cost=fixed_safety_cost, property_info=property_info,
            director_mode=director_mode,
        )
        rep_form_name = "창업·인수 타당성 검토 제안서"
    with c3:
        if st.button("💾 현재 서식 내역 영구 저장", key="save_tab2_report", use_container_width=True, type="primary"):
            rep_meta = {"facility_name": facility_name, "facility_type": facility_type, "current_n": current_n, "total_revenue": total_revenue, "net_profit": net_profit}
            doc_no, ok_sheet = save_form_record(gsheets_connected, facility_type, rep_form_name, f"{facility_name} (현원 {current_n}명)", f"순수익 {net_profit:,}원", rep_meta, active_report_html)
            st.success(f"✅ 저장 완료 [{doc_no}] ({'구글 시트 영구 저장' if ok_sheet else '세션 임시 보관'})")
    st.markdown(
        f"""
        <div class="bonus-bar bonus-none" style="margin:6px 0 10px 0; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; font-size:12.5px;">
            <div>📋 <b>문서번호·기관정보 자동 반영 확인</b>: <span style="color:#6EE7B7;">{html.escape(facility_name)}</span> · 대표 {html.escape(agency_info.get('rep') or '-')} · {html.escape(agency_info.get('tel') or '-')}</div>
            <div style="color:#93C5FD;">🖨️ 아래 문서 상단 <b>[A4 공식 문서 즉시 인쇄]</b> 버튼으로 관공서·보관용 A4 즉시 출력</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    components.html(active_report_html, height=1280, scrolling=True)

with tab3:
    _mode_badge = (
        '<span style="background:rgba(16,185,129,0.2); border:1px solid #34D399; color:#A7F3D0; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700;">🟢 구글 시트 영구 저장 연동 중</span>'
        if gsheets_connected else
        '<span style="background:rgba(245,158,11,0.2); border:1px solid #FBBF24; color:#FDE68A; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700;">🟡 임시 저장 모드 (영구 저장은 Secrets 연결)</span>'
    )
    st.markdown(
        f"""
        <div class="bonus-bar bonus-none" style="margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div>📂 현재 관리 대상: <b style="color:#93C5FD;">[{html.escape(agency_info['name'])}]</b> · <b>{html.escape(facility_type)}</b> <span style="color:#94A3B8; font-size:12px;">(수급자 {len(org_beneficiaries)}명 · 종사자 {len(org_staff_rows)}명)</span></div>
            <div>{_mode_badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    reg_tab1, reg_tab2 = st.tabs(["👴 수급자 등록 · 관리", "👩‍⚕️ 종사자 등록 · 관리"])

    with reg_tab1:
        default_unit = "1일" if facility_type in ["요양원", "노인요양공동생활가정"] else ("8~10시간" if facility_type == "주간보호" else "180분")
        default_days = 30 if facility_type in ["요양원", "노인요양공동생활가정"] else (22 if facility_type == "주간보호" else 20)

        edit_b_id = st.session_state.get("edit_b_id")
        editing_b = next((r for r in org_beneficiaries if str(r.get("ID", "")) == str(edit_b_id)), None) if edit_b_id else None
        if edit_b_id and editing_b is None:
            st.session_state["edit_b_id"] = None
            edit_b_id = None

        if editing_b is not None:
            st.markdown(
                f"""
                <div class="bonus-bar bonus-ok" style="margin-bottom:10px; border-color:#60A5FA; background:rgba(30,58,138,0.45); color:#DBEAFE;">
                    ✏️ <b>수정 모드: [{html.escape(str(editing_b.get('수급자성명', '')))}] 정보 수정 중</b>
                    <span style="font-size:12px; color:#93C5FD; margin-left:8px;">(고유 ID: {html.escape(str(editing_b.get('ID', ''))[:8])} · 저장 시 기존 행이 덮어쓰기 업데이트됩니다)</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        grade_opts_b = ["1등급", "2등급", "3등급", "4등급", "5등급", "인지지원"]
        copay_opts_b = ["20%", "15%", "12%", "9%", "6%", "0%"]
        copay_map_b = {"20%": 0.20, "15%": 0.15, "12%": 0.12, "9%": 0.09, "6%": 0.06, "0%": 0.00}
        status_opts_b = ["이용중", "입원중", "대기", "퇴소"]

        def _copay_to_label(val):
            fv = _safe_float(val, 0.20)
            pct = int(round(fv * 100)) if fv <= 1.0 else int(round(fv))
            lbl = f"{pct}%"
            return lbl if lbl in copay_opts_b else "20%"

        with st.form(f"form_add_client_{edit_b_id or 'new'}", clear_on_submit=(editing_b is None)):
            c1, c2, c3 = st.columns(3)
            with c1:
                c_name = st.text_input("수급자 성명*", value=(str(editing_b.get("수급자성명", "")) if editing_b else ""))
                _g_def = str(editing_b.get("장기요양등급", "3등급")) if editing_b else "3등급"
                c_grade = st.selectbox("장기요양등급*", grade_opts_b, index=(grade_opts_b.index(_g_def) if _g_def in grade_opts_b else 2))
                _cp_def = _copay_to_label(editing_b.get("본인부담률", 0.20)) if editing_b else "20%"
                c_copay_lbl = st.selectbox("본인부담률*", copay_opts_b, index=copay_opts_b.index(_cp_def))
            with c2:
                _st_def = str(editing_b.get("이용상태", "이용중")) if editing_b else "이용중"
                c_status = st.selectbox("이용상태", status_opts_b, index=(status_opts_b.index(_st_def) if _st_def in status_opts_b else 0))
                try:
                    _d_def = datetime.strptime(str(editing_b.get("입소개시일", ""))[:10], "%Y-%m-%d").date() if editing_b else date.today()
                except Exception:
                    _d_def = date.today()
                c_start = st.date_input("입소/이용 개시일", value=_d_def)
                c_unit = st.text_input("주 이용단위", value=(str(editing_b.get("주이용단위", default_unit)) if editing_b else default_unit))
            with c3:
                c_days = st.number_input("월 이용일수", 1, 31, _safe_int(editing_b.get("월이용일수", default_days), default_days) if editing_b else default_days)
                c_overnight = st.number_input("외박/입원일수", 0, 31, _safe_int(editing_b.get("외박입원일수", 0), 0) if editing_b else 0)
                c_room_fee = st.number_input("월 상급침실료 (원)", min_value=0, step=50000, value=_safe_int(editing_b.get("상급침실료", 0), 0) if editing_b else 0)

            if editing_b is not None:
                fb1, fb2 = st.columns([0.65, 0.35])
                with fb1:
                    b_save_clicked = st.form_submit_button("💾 수정 내용 저장", type="primary", use_container_width=True)
                with fb2:
                    b_cancel_clicked = st.form_submit_button("❌ 수정 취소", use_container_width=True)
            else:
                b_save_clicked = st.form_submit_button("💾 수급자 저장", type="primary", use_container_width=True)
                b_cancel_clicked = False

            if b_cancel_clicked:
                st.session_state["edit_b_id"] = None
                st.rerun()

            if b_save_clicked:
                if c_name.strip():
                    b_payload = {
                        "ID": str(editing_b.get("ID")) if editing_b else str(uuid.uuid4()),
                        "기관명": agency_info["name"],
                        "기관유형": facility_type,
                        "기관기호": agency_info["code"],
                        "시설장성명": agency_info["rep"],
                        "기관전화": agency_info["tel"],
                        "기관주소": agency_info["addr"],
                        "수급자성명": c_name.strip(),
                        "장기요양등급": c_grade,
                        "이용상태": c_status,
                        "입소개시일": c_start.strftime("%Y-%m-%d"),
                        "본인부담률": copay_map_b.get(c_copay_lbl, 0.20),
                        "주이용단위": c_unit.strip(),
                        "월이용일수": int(c_days),
                        "외박입원일수": int(c_overnight),
                        "상급침실료": int(c_room_fee),
                    }
                    if editing_b and editing_b.get("등록일시"):
                        b_payload["등록일시"] = str(editing_b.get("등록일시"))
                    _, to_sheet = save_record_unified(gsheets_connected, "beneficiaries", "saveBeneficiary", b_payload)
                    st.session_state["edit_b_id"] = None
                    st.success(f"✅ [{c_name.strip()}] 수급자 {'수정' if editing_b else '저장'} 완료 ({'구글 시트 영구 저장' if to_sheet else '세션 임시 저장'})")
                    st.rerun()
                else:
                    st.warning("수급자 성명을 입력해 주세요.")

        st.markdown(f"**📋 [{agency_info['name']}] 등록 수급자 명단 ({len(org_beneficiaries)}명)**")
        if org_beneficiaries:
            for idx_b, rec_b in enumerate(org_beneficiaries):
                bid = str(rec_b.get("ID", f"b_{idx_b}"))
                b_name_txt = html.escape(str(rec_b.get("수급자성명", "")))
                b_grade_txt = html.escape(str(rec_b.get("장기요양등급", "")))
                b_stat_txt = html.escape(str(rec_b.get("이용상태", "")))
                b_start_txt = html.escape(str(rec_b.get("입소개시일", ""))[:10])
                b_copay_txt = _copay_to_label(rec_b.get("본인부담률", 0.20))
                b_unit_txt = html.escape(str(rec_b.get("주이용단위", "")))
                b_days_val = _safe_int(rec_b.get("월이용일수", 0), 0)
                b_over_val = _safe_int(rec_b.get("외박입원일수", 0), 0)
                b_room_val = _safe_int(rec_b.get("상급침실료", 0), 0)
                with st.container(border=True):
                    rc_info, rc_edit, rc_del = st.columns([0.74, 0.13, 0.13], vertical_alignment="center")
                    with rc_info:
                        st.markdown(
                            f"""
                            <div style="display:flex; flex-wrap:wrap; align-items:center; gap:8px; font-size:13.5px;">
                                <b style="color:#F8FAFC; font-size:14.5px;">{b_name_txt}</b>
                                <span style="background:rgba(59,130,246,0.22); border:1px solid rgba(96,165,250,0.45); color:#93C5FD; padding:1px 8px; border-radius:999px; font-size:12px; font-weight:700;">{b_grade_txt}</span>
                                <span style="background:rgba(16,185,129,0.18); border:1px solid rgba(52,211,153,0.4); color:#6EE7B7; padding:1px 8px; border-radius:999px; font-size:12px;">{b_stat_txt}</span>
                                <span style="color:#CBD5E1; font-size:12.5px;">개시일 {b_start_txt} · 본인부담 {b_copay_txt} · {b_unit_txt} ({b_days_val}일 / 외박 {b_over_val}일) · 상급침실 {b_room_val:,}원</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with rc_edit:
                        if st.button("✏️ 수정", key=f"btn_edit_b_{bid}_{idx_b}", use_container_width=True):
                            st.session_state["edit_b_id"] = bid
                            st.rerun()
                    with rc_del:
                        if st.button("🗑️ 삭제", key=f"btn_del_b_{bid}_{idx_b}", use_container_width=True):
                            delete_record_unified(gsheets_connected, "beneficiaries", "deleteBeneficiary", bid)
                            if st.session_state.get("edit_b_id") == bid:
                                st.session_state["edit_b_id"] = None
                            st.success(f"🗑️ [{rec_b.get('수급자성명', '')}] 삭제 완료")
                            st.rerun()
        else:
            st.info(f"[{agency_info['name']}] · {facility_type}에 등록된 수급자가 아직 없습니다.")

    with reg_tab2:
        edit_s_id = st.session_state.get("edit_s_id")
        editing_s = next((r for r in org_staff_rows if str(r.get("ID", "")) == str(edit_s_id)), None) if edit_s_id else None
        if edit_s_id and editing_s is None:
            st.session_state["edit_s_id"] = None
            edit_s_id = None

        if editing_s is not None:
            st.markdown(
                f"""
                <div class="bonus-bar bonus-ok" style="margin-bottom:10px; border-color:#60A5FA; background:rgba(30,58,138,0.45); color:#DBEAFE;">
                    ✏️ <b>수정 모드: [{html.escape(str(editing_s.get('성명', '')))}] 정보 수정 중</b>
                    <span style="font-size:12px; color:#93C5FD; margin-left:8px;">(고유 ID: {html.escape(str(editing_s.get('ID', ''))[:8])} · 저장 시 기존 행이 덮어쓰기 업데이트됩니다)</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        role_opts_s = ["시설장", "사무국장", "사회복지사", "간호사", "간호조무사", "물리치료사", "요양보호사", "영양사", "조리원"]
        emp_opts_s = ["정규직", "계약직", "시급제"]
        st_opts_s = ["재직", "휴직", "퇴사"]

        with st.form(f"form_add_staff_{edit_s_id or 'new'}", clear_on_submit=(editing_s is None)):
            s1, s2, s3 = st.columns(3)
            with s1:
                s_name = st.text_input("종사자 성명*", value=(str(editing_s.get("성명", "")) if editing_s else ""))
                _r_def = str(editing_s.get("직종", "요양보호사")) if editing_s else "요양보호사"
                s_role = st.selectbox("직종*", role_opts_s, index=(role_opts_s.index(_r_def) if _r_def in role_opts_s else 6))
                _e_def = str(editing_s.get("근무형태", "정규직")) if editing_s else "정규직"
                s_emp_type = st.selectbox("근무형태", emp_opts_s, index=(emp_opts_s.index(_e_def) if _e_def in emp_opts_s else 0))
            with s2:
                _ss_def = str(editing_s.get("재직상태", "재직")) if editing_s else "재직"
                s_status = st.selectbox("재직상태", st_opts_s, index=(st_opts_s.index(_ss_def) if _ss_def in st_opts_s else 0))
                try:
                    _hd_def = datetime.strptime(str(editing_s.get("입사일", ""))[:10], "%Y-%m-%d").date() if editing_s else date.today()
                except Exception:
                    _hd_def = date.today()
                s_hire = st.date_input("입사일", value=_hd_def)
                s_wk_hours = st.number_input("주 근무시간 (시간)", min_value=1.0, max_value=60.0, value=_safe_float(editing_s.get("주근무시간", 40.0), 40.0) if editing_s else 40.0, step=1.0)
            with s3:
                s_base = st.number_input("기준급여 / 시급 (원)", min_value=0, step=100000, value=_safe_int(editing_s.get("기준급여_시급", 2400000), 2400000) if editing_s else 2400000)
                s_tel = st.text_input("연락처", value=(str(editing_s.get("연락처", "")) if editing_s else ""), placeholder="예: 010-1234-5678")

            if editing_s is not None:
                fs1, fs2 = st.columns([0.65, 0.35])
                with fs1:
                    s_save_clicked = st.form_submit_button("💾 수정 내용 저장", type="primary", use_container_width=True)
                with fs2:
                    s_cancel_clicked = st.form_submit_button("❌ 수정 취소", use_container_width=True)
            else:
                s_save_clicked = st.form_submit_button("💾 종사자 저장", type="primary", use_container_width=True)
                s_cancel_clicked = False

            if s_cancel_clicked:
                st.session_state["edit_s_id"] = None
                st.rerun()

            if s_save_clicked:
                if s_name.strip():
                    s_payload = {
                        "ID": str(editing_s.get("ID")) if editing_s else str(uuid.uuid4()),
                        "기관명": agency_info["name"],
                        "기관유형": facility_type,
                        "성명": s_name.strip(),
                        "직종": s_role,
                        "입사일": s_hire.strftime("%Y-%m-%d"),
                        "근무형태": s_emp_type,
                        "주근무시간": float(s_wk_hours),
                        "기준급여_시급": int(s_base),
                        "연락처": s_tel.strip(),
                        "재직상태": s_status,
                    }
                    if editing_s and editing_s.get("등록일시"):
                        s_payload["등록일시"] = str(editing_s.get("등록일시"))
                    _, to_sheet = save_record_unified(gsheets_connected, "staff", "saveStaff", s_payload)
                    st.session_state["edit_s_id"] = None
                    st.success(f"✅ [{s_name.strip()}] 종사자 {'수정' if editing_s else '저장'} 완료 ({'구글 시트 영구 저장' if to_sheet else '세션 임시 저장'})")
                    st.rerun()
                else:
                    st.warning("종사자 성명을 입력해 주세요.")

        st.markdown(f"**📋 [{agency_info['name']}] 등록 종사자 명단 ({len(org_staff_rows)}명)**")
        if org_staff_rows:
            for idx_s, rec_s in enumerate(org_staff_rows):
                sid = str(rec_s.get("ID", f"s_{idx_s}"))
                s_name_txt = html.escape(str(rec_s.get("성명", "")))
                s_role_txt = html.escape(str(rec_s.get("직종", "")))
                s_emp_txt = html.escape(str(rec_s.get("근무형태", "")))
                s_stat_txt = html.escape(str(rec_s.get("재직상태", "")))
                s_hire_txt = html.escape(str(rec_s.get("입사일", ""))[:10])
                s_hrs_val = _safe_float(rec_s.get("주근무시간", 40.0), 40.0)
                s_pay_val = _safe_int(rec_s.get("기준급여_시급", 0), 0)
                s_tel_txt = html.escape(str(rec_s.get("연락처", "") or "-"))
                with st.container(border=True):
                    sc_info, sc_edit, sc_del = st.columns([0.74, 0.13, 0.13], vertical_alignment="center")
                    with sc_info:
                        st.markdown(
                            f"""
                            <div style="display:flex; flex-wrap:wrap; align-items:center; gap:8px; font-size:13.5px;">
                                <b style="color:#F8FAFC; font-size:14.5px;">{s_name_txt}</b>
                                <span style="background:rgba(139,92,246,0.22); border:1px solid rgba(167,139,250,0.45); color:#DDD6FE; padding:1px 8px; border-radius:999px; font-size:12px; font-weight:700;">{s_role_txt}</span>
                                <span style="background:rgba(16,185,129,0.18); border:1px solid rgba(52,211,153,0.4); color:#6EE7B7; padding:1px 8px; border-radius:999px; font-size:12px;">{s_emp_txt} · {s_stat_txt}</span>
                                <span style="color:#CBD5E1; font-size:12.5px;">입사일 {s_hire_txt} · 주 {s_hrs_val:.1f}시간 · 기준급여/시급 {s_pay_val:,}원 · 연락처 {s_tel_txt}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with sc_edit:
                        if st.button("✏️ 수정", key=f"btn_edit_s_{sid}_{idx_s}", use_container_width=True):
                            st.session_state["edit_s_id"] = sid
                            st.rerun()
                    with sc_del:
                        if st.button("🗑️ 삭제", key=f"btn_del_s_{sid}_{idx_s}", use_container_width=True):
                            delete_record_unified(gsheets_connected, "staff", "deleteStaff", sid)
                            if st.session_state.get("edit_s_id") == sid:
                                st.session_state["edit_s_id"] = None
                            st.success(f"🗑️ [{rec_s.get('성명', '')}] 삭제 완료")
                            st.rerun()
        else:
            st.info(f"[{agency_info['name']}] · {facility_type}에 등록된 종사자가 아직 없습니다.")
with tab4:
    st.subheader(f"🗓️ [{agency_info['name']}] {facility_type} 월별 실적 마감 저장")
    with st.form("form_monthly_close"):
        c1, c2 = st.columns([1, 2])
        with c1:
            close_ym = st.text_input("마감 년월 (YYYY-MM)", value=date.today().strftime("%Y-%m"))
        with c2:
            close_memo = st.text_input("마감 메모 (참고용)")
        if st.form_submit_button("💾 월별 마감 데이터 저장", use_container_width=True):
            # 동일 기관명+기관유형+마감년월 기존 행이 있으면 덮어쓰기(ID 재사용)
            existing_cid = None
            for cr in org_closings_rows:
                if str(cr.get("마감년월", "")).strip() == close_ym.strip():
                    existing_cid = str(cr.get("ID", ""))
                    break
            close_payload = {
                "ID": existing_cid or str(uuid.uuid4()),
                "기관명": agency_info["name"],
                "기관유형": facility_type,
                "마감년월": close_ym.strip(),
                "현원": int(current_n),
                "총매출": int(total_revenue),
                "급여매출": int(total_care_revenue),
                "비급여매출": int(non_covered_revenue),
                "가산금": int(bonus_revenue),
                "총지출": int(total_expense),
                "인건비": int(total_labor_cost),
                "순수익": int(net_profit),
                "인건비비중": round(float(labor_ratio), 1),
                "저장일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            _, to_sheet = save_record_unified(gsheets_connected, "closings", "saveClosing", close_payload)
            st.success(f"✅ [{agency_info['name']}] {close_ym} 마감 저장 완료 ({'구글 시트' if to_sheet else '세션 임시 저장'})")
            st.rerun()

    if df_closing.empty:
        st.info(f"[{agency_info['name']}] · {facility_type}에 저장된 월별 마감 데이터가 아직 없습니다.")
    else:
        fac_close = df_closing.copy()
        fac_close["마감년월"] = fac_close["마감년월"].astype(str)
        for num_col in ("총매출", "인건비", "순수익"):
            if num_col in fac_close.columns:
                fac_close[num_col] = pd.to_numeric(fac_close[num_col], errors="coerce").fillna(0)
        fac_close = fac_close.sort_values("마감년월")
        st.line_chart(fac_close.set_index("마감년월")[["총매출", "인건비", "순수익"]])
        disp_c_cols = [c for c in ["마감년월", "현원", "총매출", "급여매출", "비급여매출", "가산금", "총지출", "인건비", "순수익", "인건비비중", "저장일시"] if c in fac_close.columns]
        st.dataframe(fac_close[disp_c_cols], hide_index=True, use_container_width=True)

if tab_home is not None:
    with tab_home:
        render_home_care_wage_and_severance_tab(
            float(rates.get("employer_ins_rate", 0.105)),
            home_base_wage,
            home_avg_visit_hours,
            home_weekly_days,
            home_pay_mode,
        )

with tab_audit:
    render_audit_checklist_tab(facility_type, direct_labor_cost, total_care_revenue, mandatory_ratio_pct, agency_info=agency_info)

with tab_forms:
    render_forms_center_tab(
        gsheets_connected, facility_type, total_revenue, total_expense, net_profit, current_n, director_gross_pay,
        direct_ratio_val, mandatory_ratio_pct, home_base_wage, home_avg_visit_hours, home_weekly_days, fac_fees, agency_info,
        total_care_revenue=total_care_revenue, direct_labor_cost=direct_labor_cost,
    )

_req_labor_amt = int(round_half_up(total_care_revenue * (mandatory_ratio_pct / 100.0))) if total_care_revenue > 0 else 0
_live_ai_ctx = {
    "agency_info": agency_info,
    "agency_name": agency_info.get("name", ""),
    "facility_type": facility_type,
    "current_n": int(current_n),
    "total_revenue": int(total_revenue),
    "total_care_revenue": int(total_care_revenue),
    "non_covered_revenue": int(non_covered_revenue),
    "total_labor_cost": int(total_labor_cost),
    "direct_labor_cost": int(direct_labor_cost),
    "direct_ratio_val": float(direct_ratio_val),
    "mandatory_ratio_pct": float(mandatory_ratio_pct),
    "required_amt": _req_labor_amt,
    "diff_amt": int(direct_labor_cost) - _req_labor_amt,
    "net_profit": int(net_profit),
    "owner_concurrent": bool(owner_concurrent),
    "director_mode": director_mode,
    "director_gross_pay": int(director_gross_pay),
}
st.session_state["live_ai_context"] = _live_ai_ctx

with tab_law:
    render_accounting_law_tab(agency_info=agency_info, ai_ctx=_live_ai_ctx)

if st.session_state.pop("open_ai_consult_modal", False):
    show_ai_consult_dialog(_live_ai_ctx)

st.markdown(
    f"""
    <div style="margin-top:26px; padding:12px 16px; border-top:1px solid rgba(148,163,184,0.2); text-align:center; color:#94A3B8; font-size:11.8px; line-height:1.6;">
        <div style="color:#CBD5E1; font-weight:600; margin-bottom:3px;">✦ 케어인사이트(Care Insight) 컨설팅 · 대표 신동근</div>
        <div>{LEGAL_DISCLAIMER_TEXT}</div>
    </div>
    """,
    unsafe_allow_html=True,
)
