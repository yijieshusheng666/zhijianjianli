"""
智鉴简历 v2.0 - Streamlit UI
现代化设计：自定义 CSS 模拟 antd 设计风格的简历分析平台
面试可讲：UI / 业务逻辑完全分离，Streamlit + CSS 可实现产品级界面
"""


def _build_contact_line_pdf(b):
    """拼接联系方式行（PDF 友好，避免 emoji 编码问题）"""
    parts = []
    if b.get("birthday"):
        parts.append(f"生日: {b['birthday']}")
    if b.get("phone"):
        parts.append(f"电话: {b['phone']}")
    if b.get("email"):
        parts.append(f"邮箱: {b['email']}")
    if b.get("address"):
        parts.append(f"地址: {b['address']}")
    return "&nbsp;&nbsp;|&nbsp;&nbsp;".join(parts) if parts else ""


def _format_desc_pdf(text):
    """描述文本转 Paragraph 安全格式（保留换行）"""
    if not text:
        return ""
    # Paragraph 不识别 \n，需要转成 <br/>
    lines = [ln.strip() for ln in str(text).split("\n") if ln.strip()]
    # 将单行 • 开头等保留
    escaped = [ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") for ln in lines]
    return "<br/>".join(escaped)


import logging
import re
import json
from pathlib import Path
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components
import fitz  # PyMuPDF for PDF parsing

from config import settings
from database import init_db, SessionLocal
from models import ResumeAnalysis
from chains import analyze_resume, optimize_resume

# ---------------------------------------------------------------------------
# 结构化日志
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 数据库初始化
# ---------------------------------------------------------------------------
init_db()

# ---------------------------------------------------------------------------
# 页面配置
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="智鉴简历 - 智能简历优化平台",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# 自定义 CSS
# ---------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
/* ===== 全局背景 ===== */
.stApp {
    background: linear-gradient(135deg, #F8F4ED 0%, #EFE9DD 100%);
    font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
}
#MainMenu, footer {visibility: hidden;}

/* 保留 header 可见 —— Streamlit 的侧边栏展开按钮在这里 */
header[data-testid="stHeader"] {
    background: transparent;
}
header[data-testid="stHeader"]::before {
    display: none;  /* 隐藏顶部装饰条 */
}
/* 让侧边栏展开按钮更明显 */
button[kind="header"] {
    color: #5C6B5D !important;
}
button[kind="header"]:hover {
    color: #5C8A66 !important;
    background: rgba(124,169,130,0.10) !important;
}

/* ===== 侧边栏 —— 始终固定不滚动 ===== */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #EDE5D8;
    box-shadow: 2px 0 12px rgba(0,0,0,0.02);
    position: relative;
    height: 100vh;
    overflow: hidden;
}
[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.5rem;
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow-y: auto;
    overflow-x: hidden;
}
/* 隐藏滚动条但保留滚动能力 */
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar { width: 4px; }
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb {
    background: rgba(139,154,140,0.25); border-radius: 4px;
}

/* ===== Logo 品牌区 ===== */
.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 0 1.5rem 1.5rem;
}
.logo-icon {
    width: 40px; height: 40px;
    background: linear-gradient(135deg, #7CA982 0%, #8FAE8B 100%);
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 20px; color: white;
    box-shadow: 0 2px 8px rgba(124,169,130,0.3);
}
.brand-title { font-size: 1.15rem; font-weight: 700; color: #2C3E2D; }
.brand-subtitle { font-size: 0.72rem; color: #8B9A8C; margin-top: 2px; }

/* ===== 核心能力 ===== */
.features-section {
    margin: 2rem 1.5rem 0; padding-top: 1.5rem;
    border-top: 1px solid #EDE5D8;
}
.features-title {
    font-size: 0.78rem; color: #8B9A8C;
    font-weight: 500; margin-bottom: 0.8rem;
    letter-spacing: 0.5px;
}
.feature-item {
    padding: 7px 0; font-size: 0.85rem; color: #5C6B5D;
    display: flex; align-items: center; gap: 10px;
}
.feature-icon {
    width: 22px; height: 22px; border-radius: 6px;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; flex-shrink: 0;
}
.f-green { background: rgba(124,169,130,0.12); color: #5C8A66; }
.f-orange { background: rgba(212,165,116,0.15); color: #B07A3D; }
.f-blue { background: rgba(168,184,208,0.18); color: #6B85A8; }
.f-purple { background: rgba(180,160,200,0.18); color: #7B6B95; }
.f-gray { background: rgba(139,154,140,0.15); color: #5C6B5D; }



/* ===== 主内容区 ===== */
.main .block-container {
    max-width: 1200px;
    padding: 2.5rem 4rem 6rem;
}
.ai-tag {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 6px 14px; background: rgba(124,169,130,0.12);
    color: #5C8A66; border-radius: 20px;
    font-size: 0.8rem; font-weight: 500; margin-bottom: 1rem;
}
.main-title {
    font-size: 3.2rem; font-weight: 700;
    color: #2C3E2D; margin: 0 0 0.6rem 0; line-height: 1.1;
    background: linear-gradient(135deg, #2C3E2D 0%, #5C8A66 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.main-subtitle {
    font-size: 1rem; color: #5C6B5D; margin: 0 0 2.5rem 0;
}

/* ===== 上传卡片 ===== */
.upload-card {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 18px; padding: 1.5rem 1.6rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.04);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative; overflow: hidden;
}
.upload-card::before {
    content: ''; position: absolute;
    top: 0; left: 0; right: 0; height: 3px;
    background: linear-gradient(90deg, #7CA982 0%, #A8C09F 100%);
}
.upload-card.upload-card-blue::before {
    background: linear-gradient(90deg, #A8B8D0 0%, #B8C5DC 100%);
}
.upload-card:hover {
    box-shadow: 0 8px 24px rgba(0,0,0,0.08);
    transform: translateY(-2px);
}
.upload-header {
    display: flex; align-items: center; gap: 14px;
    margin-bottom: 0;
}
.upload-icon {
    width: 52px; height: 52px; border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.6rem; flex-shrink: 0;
    transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.upload-card:hover .upload-icon {
    transform: scale(1.06) rotate(-5deg);
}
.upload-icon.green {
    background: linear-gradient(135deg, #E8F0E5 0%, #D4E4D1 100%);
    border: 1px solid #B8D2B5;
}
.upload-icon.blue {
    background: linear-gradient(135deg, #E8EDF5 0%, #D4DDE9 100%);
    border: 1px solid #B8C5DC;
}
.upload-meta { flex: 1; min-width: 0; }
.upload-title {
    font-size: 1.05rem; font-weight: 600; color: #2C3E2D;
    margin-bottom: 3px; letter-spacing: -0.2px;
}
.upload-subtitle {
    font-size: 0.78rem; color: #8B9A8C;
    display: flex; align-items: center; gap: 4px;
}
/* 删除按钮样式 */
button[kind="secondary"][data-testid="stBaseButton-secondary"][aria-label="删除已上传的简历文件"],
button[kind="secondary"][data-testid="stBaseButton-secondary"][aria-label="删除已上传的岗位描述文件"] {
    width: 28px !important;
    min-width: 28px !important;
    height: 28px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    background: rgba(200, 80, 80, 0.12) !important;
    color: #B85050 !important;
    border: 1px solid rgba(200, 80, 80, 0.25) !important;
    font-size: 1rem !important;
    line-height: 1 !important;
    font-weight: 600 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}
button[kind="secondary"][data-testid="stBaseButton-secondary"][aria-label="删除已上传的简历文件"]:hover,
button[kind="secondary"][data-testid="stBaseButton-secondary"][aria-label="删除已上传的岗位描述文件"]:hover {
    background: rgba(200, 80, 80, 0.22) !important;
    color: #8B3030 !important;
    transform: scale(1.08) !important;
}
.upload-status {
    padding: 5px 12px; border-radius: 999px;
    font-size: 0.72rem; font-weight: 500;
    display: flex; align-items: center; gap: 5px;
    white-space: nowrap; flex-shrink: 0;
    transition: all 0.2s;
    max-width: 150px;
    overflow: hidden; text-overflow: ellipsis;
}
.upload-status .file-name {
    overflow: hidden; text-overflow: ellipsis;
    max-width: 100px;
}
.upload-status.ready {
    background: linear-gradient(135deg, #D4E4D1 0%, #C4DBC1 100%);
    color: #2C5A36;
    border: 1px solid #A8C09F;
    box-shadow: 0 2px 6px rgba(124,169,130,0.2);
}
.upload-status.empty {
    background: #F5F0E5;
    color: #8B7A5C;
    border: 1px solid #EDE5D8;
}
.status-dot {
    width: 6px; height: 6px; border-radius: 50%;
    display: inline-block; flex-shrink: 0;
}
.upload-status.ready .status-dot {
    background: #7CA982;
    animation: dot-pulse 2s infinite;
}
.upload-status.empty .status-dot { background: #C4B89A; }
@keyframes dot-pulse {
    0%   { box-shadow: 0 0 0 0 rgba(124,169,130, 0.55); }
    70%  { box-shadow: 0 0 0 6px rgba(124,169,130, 0); }
    100% { box-shadow: 0 0 0 0 rgba(124,169,130, 0); }
}

/* ===== 上传拖拽区 —— 完全自定义中文文案 ===== */
[data-testid="stFileUploaderDropzone"] {
    background: #FAF7F2;
    border: 2px dashed #DDD3C0;
    border-radius: 12px;
    padding: 1.4rem 1rem 1rem;
    text-align: center;
    position: relative;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #7CA982;
    background: rgba(124,169,130,0.04);
}
/* 隐藏 Streamlit 默认的所有提示文字 / 图标，仅保留按钮 */
[data-testid="stFileUploaderDropzone"] > div > *:not(button) {
    display: none !important;
}
/* 注入自定义中文提示 */
[data-testid="stFileUploaderDropzone"] > div::before {
    content: "点击或拖拽文件到此处\A文件最大 200MB，支持 PDF 和 TXT 格式";
    white-space: pre-wrap;
    display: block;
    text-align: center;
    color: #8B9A8C;
    font-size: 0.85rem;
    line-height: 1.7;
    padding: 0.6rem 0 0.8rem;
    width: 100%;
}

/* ===== Browse files 按钮 —— 替换为"上传" ===== */
[data-testid="stFileUploaderDropzone"] button {
    background: linear-gradient(135deg, #7CA982 0%, #8FAE8B 100%);
    color: transparent !important;
    border: none;
    border-radius: 8px;
    padding: 8px 28px;
    font-weight: 500;
    position: relative;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(124,169,130,0.3);
}
[data-testid="stFileUploaderDropzone"] button > * {
    visibility: hidden;
}
[data-testid="stFileUploaderDropzone"] button::after {
    content: "📤  上传";
    color: white !important;
    visibility: visible;
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    font-weight: 500;
    letter-spacing: 1px;
}
[data-testid="stFileUploaderDropzone"] button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(124,169,130,0.4);
}
.upload-card-blue [data-testid="stFileUploaderDropzone"] button {
    background: linear-gradient(135deg, #A8B8D0 0%, #B8C5DC 100%);
    box-shadow: 0 2px 8px rgba(168,184,208,0.35);
}
.upload-card-blue [data-testid="stFileUploaderDropzone"] button::after {
    content: "📤  上传";
}
[data-testid="stFileUploaderFileName"] {
    color: #5C8A66; font-size: 0.85rem;
}

/* ===== 分隔文案 ===== */
.divider-text {
    text-align: center; color: #8B9A8C;
    font-size: 0.85rem; margin: 1.5rem 0 0.5rem;
}

/* ===== 文本域 ===== */
.stTextArea textarea {
    background: #FAF7F2; border: 1.5px solid #DDD3C0;
    border-radius: 12px; padding: 12px; font-size: 0.9rem;
}
.stTextArea textarea:focus {
    border-color: #7CA982;
    box-shadow: 0 0 0 3px rgba(124,169,130,0.15);
}

/* ===== 按钮通用 ===== */
.stButton > button {
    border-radius: 10px; font-weight: 500;
    padding: 10px 24px; font-size: 0.92rem;
    transition: all 0.2s; border: 1px solid transparent;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #7CA982 0%, #8FAE8B 100%);
    color: white !important; border: none;
    box-shadow: 0 2px 10px rgba(124,169,130,0.35);
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(124,169,130,0.45);
}
.stButton > button[kind="secondary"] {
    background: #FFFFFF; color: #5C6B5D;
    border: 1px solid #DDD3C0;
}
.stButton > button[kind="secondary"]:hover {
    border-color: #7CA982; color: #5C8A66;
}

/* =================================================================== */
/* ===================== 结果页专用样式 ============================== */
/* =================================================================== */

/* 面包屑 */
.breadcrumb {
    color: #5C6B5D; font-size: 0.88rem;
    margin-bottom: 1.5rem; display: flex;
    align-items: center; gap: 8px;
}
.breadcrumb .crumb-icon {
    width: 24px; height: 24px; border-radius: 6px;
    background: rgba(124,169,130,0.10);
    display: inline-flex; align-items: center; justify-content: center;
    color: #5C8A66; font-size: 12px;
}
.breadcrumb .sep { color: #B8B0A0; }
.breadcrumb .current { color: #2C3E2D; font-weight: 500; }

/* 文件信息行 */
.file-info-row {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 12px; padding: 1rem 1.5rem;
    margin-bottom: 1.5rem;
    display: flex; align-items: center; gap: 1rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.02);
}
.file-card {
    display: flex; align-items: center; gap: 12px;
    flex: 1; min-width: 0;
}
.file-icon-box {
    width: 40px; height: 40px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; flex-shrink: 0;
}
.file-icon-box.green { background: rgba(220,100,100,0.10); color: #C8504E; }
.file-icon-box.blue { background: rgba(124,169,130,0.12); color: #5C8A66; }
.file-name { font-weight: 600; color: #2C3E2D; font-size: 0.92rem; }
.file-meta { color: #8B9A8C; font-size: 0.72rem; margin-top: 2px; }
.swap-icon { color: #B8B0A0; font-size: 1.2rem; padding: 0 0.5rem; }
.timestamp {
    text-align: right; color: #8B9A8C;
    font-size: 0.75rem; margin-left: auto;
}
.timestamp .ts-title { color: #5C6B5D; font-size: 0.78rem; margin-bottom: 2px; }
.timestamp .ts-time { font-weight: 500; color: #2C3E2D; font-size: 0.88rem; }

/* 分数环 */
.score-card {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 16px; padding: 2rem;
    text-align: center;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
    height: 100%;
}
.score-label {
    color: #5C6B5D; font-size: 0.9rem;
    margin-bottom: 1.5rem; font-weight: 500;
}
.score-ring-wrap {
    position: relative; width: 180px; height: 180px;
    margin: 0 auto;
}
.score-ring {
    width: 100%; height: 100%; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    position: relative;
}
.score-ring::before {
    content: ""; position: absolute; inset: 14px;
    background: #FFFFFF; border-radius: 50%;
    box-shadow: inset 0 2px 8px rgba(0,0,0,0.03);
}
.score-value-wrap {
    position: relative; text-align: center;
}
.score-value {
    font-size: 3.2rem; font-weight: 700;
    color: #5C8A66; line-height: 1;
}
.score-unit {
    font-size: 0.75rem; color: #8B9A8C; margin-top: 4px;
}
.score-badge {
    display: inline-block;
    background: rgba(212,165,116,0.15);
    color: #B07A3D;
    padding: 4px 16px; border-radius: 20px;
    font-size: 0.82rem; font-weight: 500;
    margin-top: 1.5rem;
}
.score-badge.good { background: rgba(124,169,130,0.15); color: #5C8A66; }
.score-badge.great { background: rgba(124,169,130,0.20); color: #3F7050; }
.score-badge.poor { background: rgba(220,100,100,0.12); color: #C8504E; }
.score-hint {
    color: #8B9A8C; font-size: 0.78rem;
    margin-top: 0.8rem; line-height: 1.5;
}

/* 关键词差距卡 */
.keyword-card {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 16px; padding: 1.6rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
    height: 100%;
}
.keyword-title {
    font-size: 1rem; font-weight: 600;
    color: #2C3E2D;
    display: flex; align-items: center; gap: 8px;
}
.keyword-subtitle {
    font-size: 0.75rem; color: #8B9A8C;
    margin: 4px 0 1rem;
}
.keyword-tags {
    display: flex; flex-wrap: wrap; gap: 0.5rem;
    margin-bottom: 1.5rem; min-height: 60px;
}
.kw {
    padding: 4px 12px; border-radius: 14px;
    font-size: 0.78rem; font-weight: 500;
}
.kw.red {
    background: rgba(220,100,100,0.10); color: #C8504E;
}
.kw.green {
    background: rgba(124,169,130,0.12); color: #5C8A66;
}
.kw.gray {
    background: #F0EAE0; color: #8B9A8C;
}
.keyword-stats {
    display: flex; justify-content: space-around;
    padding-top: 1rem;
    border-top: 1px solid #EDE5D8;
}
.kw-stat { text-align: center; }
.kw-stat-value {
    font-size: 1.4rem; font-weight: 700;
    color: #5C8A66; line-height: 1;
}
.kw-stat-value.red { color: #C8504E; }
.kw-stat-label {
    font-size: 0.7rem; color: #8B9A8C;
    margin-top: 4px;
}

/* 优化建议区 */
.suggestions-section {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 16px; padding: 1.5rem 1.8rem;
    margin-top: 1.5rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
}
.section-header {
    display: flex; justify-content: space-between;
    align-items: flex-start; margin-bottom: 1.2rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid #EDE5D8;
    flex-wrap: wrap; gap: 0.8rem;
}
.section-title {
    font-size: 1.05rem; font-weight: 600;
    color: #2C3E2D;
    display: flex; align-items: center; gap: 8px;
}
.section-subtitle {
    font-size: 0.75rem; color: #8B9A8C;
    margin-top: 4px;
}
/* 建议卡片 */
.suggestion-card {
    border-radius: 12px; padding: 1rem 1.2rem;
    margin-bottom: 0.8rem; border: 1px solid;
}
.suggestion-card.high-priority {
    background: rgba(212,165,116,0.05);
    border-color: rgba(212,165,116,0.30);
}
.suggestion-card.medium-priority {
    background: rgba(124,169,130,0.04);
    border-color: rgba(124,169,130,0.25);
}
.suggestion-card.low-priority {
    background: rgba(168,184,208,0.05);
    border-color: rgba(168,184,208,0.25);
}
.suggestion-header {
    display: flex; align-items: center;
    gap: 10px; margin-bottom: 0.5rem;
}
.priority-badge {
    padding: 2px 10px; border-radius: 12px;
    font-size: 0.7rem; font-weight: 500;
    white-space: nowrap; flex-shrink: 0;
}
.priority-badge.high {
    background: rgba(212,165,116,0.20);
    color: #B07A3D;
}
.priority-badge.medium {
    background: rgba(124,169,130,0.15);
    color: #5C8A66;
}
.priority-badge.low {
    background: rgba(168,184,208,0.20);
    color: #6B85A8;
}
.suggestion-title {
    font-size: 0.92rem; font-weight: 600;
    color: #2C3E2D; flex: 1;
}
.suggestion-arrow {
    color: #B8B0A0; font-size: 1.1rem;
}
.suggestion-desc {
    font-size: 0.82rem; color: #5C6B5D;
    line-height: 1.6; margin-bottom: 0.5rem;
}
.suggestion-tags {
    display: flex; flex-wrap: wrap; gap: 0.4rem;
}
.tag {
    padding: 2px 10px;
    background: rgba(124,169,130,0.10);
    color: #5C8A66;
    border-radius: 10px;
    font-size: 0.72rem; font-weight: 500;
}

/* 底部固定操作栏 */
.bottom-action-bar {
    position: fixed; bottom: 0; left: 280px; right: 0;
    background: rgba(255,255,255,0.96);
    backdrop-filter: blur(8px);
    border-top: 1px solid #EDE5D8;
    padding: 1rem 4rem;
    display: flex; justify-content: center; gap: 1rem;
    z-index: 100;
    box-shadow: 0 -2px 12px rgba(0,0,0,0.04);
}

/* ===== 通用页面头 ===== */
.page-header {
    display: flex; align-items: center; gap: 16px;
    padding: 1.4rem 1.6rem; margin-bottom: 1.2rem;
    background: #FFFFFF; border-radius: 16px;
    border: 1px solid #EDE5D8;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
}
.page-icon {
    width: 52px; height: 52px; border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.6rem;
}
.page-icon.green {
    background: linear-gradient(135deg, #E8F0E5 0%, #D4E4D1 100%);
    box-shadow: 0 4px 10px rgba(124,169,130,0.20);
}
.page-icon.purple {
    background: linear-gradient(135deg, #ECE6F0 0%, #D8CFE0 100%);
    box-shadow: 0 4px 10px rgba(155,135,180,0.20);
}
.page-title { font-size: 1.4rem; font-weight: 700; color: #2C3E2D; }
.page-subtitle { font-size: 0.85rem; color: #8B9A8C; margin-top: 2px; }

/* ===== 统计卡 ===== */
.stat-card {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 14px; padding: 1.1rem 1.2rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.02);
}
.stat-label { font-size: 0.78rem; color: #8B9A8C; font-weight: 500; }
.stat-value {
    font-size: 1.8rem; font-weight: 700; color: #2C3E2D;
    margin: 4px 0 2px; line-height: 1;
}
.stat-unit { font-size: 0.95rem; color: #8B9A8C; font-weight: 500; margin-left: 2px; }
.stat-foot { font-size: 0.72rem; color: #8B9A8C; }

/* ===== 空状态 ===== */
.empty-state {
    text-align: center; padding: 3rem 1rem;
    background: #FFFFFF; border-radius: 14px;
    border: 1px dashed #DDD3C0;
}

/* ===== 历史记录卡 ===== */
.history-card {
    display: flex; align-items: center; gap: 18px;
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 14px; padding: 1rem 1.2rem;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.02);
    transition: all 0.2s;
}
.history-card:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(0,0,0,0.05);
    border-color: #C8DBC6;
}
.history-left {
    display: flex; flex-direction: column; align-items: center;
    min-width: 70px; padding-right: 14px;
    border-right: 1px solid #EDE5D8;
}
.history-score-big {
    font-size: 1.8rem; font-weight: 700; line-height: 1;
}
.history-score-big.high   { color: #4F8A5C; }
.history-score-big.medium { color: #C49B4F; }
.history-score-big.low    { color: #B56B6B; }
.history-score-label { font-size: 0.7rem; color: #8B9A8C; margin-top: 2px; }
.history-mid { flex: 1; min-width: 0; }
.history-title {
    font-size: 0.95rem; font-weight: 600; color: #2C3E2D;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.history-meta { display: flex; gap: 6px; margin: 4px 0 6px; flex-wrap: wrap; }
.meta-tag {
    background: #F2EEE3; color: #5C6B5D;
    padding: 2px 8px; border-radius: 4px; font-size: 0.72rem;
}
.history-summary {
    color: #5C6B5D; font-size: 0.82rem; line-height: 1.5;
    display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical;
    overflow: hidden;
}
.history-right { color: #B8C0B8; font-size: 0.78rem; }

/* ===== 模型设置 ===== */
.settings-section-title {
    font-size: 0.95rem; font-weight: 600; color: #2C3E2D;
    margin: 0.5rem 0 0.6rem;
    padding-left: 10px; border-left: 3px solid #7CA982;
}
.setting-row {
    display: flex; justify-content: space-between; align-items: center;
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 10px; padding: 10px 14px; margin-bottom: 6px;
}
.setting-key { font-size: 0.85rem; color: #5C6B5D; }
.setting-val { font-size: 0.9rem; color: #2C3E2D; font-weight: 600; }
.setting-val.mono {
    font-family: ui-monospace, "Cascadia Code", "Source Code Pro", monospace;
    font-size: 0.85rem;
}
.model-chip {
    background: linear-gradient(135deg, #E8F0E5 0%, #D4E4D1 100%);
    border: 1px solid #B8D2B5; color: #3E6B47;
    padding: 6px 12px; border-radius: 999px;
    font-size: 0.78rem; font-weight: 500;
    display: inline-block; margin: 3px 4px 3px 0;
    font-family: ui-monospace, monospace;
}
/* 模型预设芯片按钮 —— 紧凑、单行 */
[data-testid="stMain"] button[kind="secondary"]:has(span:only-child) {
    font-family: ui-monospace, monospace !important;
    font-size: 0.75rem !important;
    padding: 0.3rem 0.5rem !important;
}
.about-card {
    background: #FFFFFF; border: 1px solid #EDE5D8;
    border-radius: 12px; padding: 1rem 1.2rem;
}
.about-row {
    font-size: 0.85rem; color: #5C6B5D;
    padding: 6px 0; border-bottom: 1px dashed #EDE5D8;
}
.about-row:last-child { border-bottom: none; }
.about-row b { color: #2C3E2D; margin-right: 8px; }

/* ===== 侧边栏导航按钮（覆盖 Streamlit 默认） ===== */
[data-testid="stSidebar"] .stButton > button {
    background: transparent;
    color: #5C6B5D;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.9rem;
    font-weight: 500;
    justify-content: flex-start;
    text-align: left;
    transition: all 0.15s;
    box-shadow: none;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(124,169,130,0.08);
    color: #3E6B47;
    border-color: rgba(124,169,130,0.20);
    transform: none;
}
[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
    background: linear-gradient(135deg, rgba(124,169,130,0.15) 0%, rgba(143,174,139,0.10) 100%);
    color: #3E6B47;
    border-color: #B8D2B5;
    font-weight: 600;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def parse_uploaded_file(uploaded_file) -> dict:
    """解析上传文件，返回文本 + 元数据"""
    file_bytes = uploaded_file.read()
    file_size = len(file_bytes)
    # 判断是否为 PDF：优先用 type 属性，否则根据文件名后缀判断
    is_pdf = False
    if hasattr(uploaded_file, "type"):
        is_pdf = uploaded_file.type == "application/pdf"
    else:
        name = getattr(uploaded_file, "name", "")
        is_pdf = name.lower().endswith(".pdf")
    if is_pdf:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            text = "\n".join(page.get_text() for page in doc)
            page_count = len(doc)
    else:
        text = file_bytes.decode("utf-8")
        page_count = None
    return {
        "text": text,
        "page_count": page_count,
        "file_size": file_size,
        "filename": uploaded_file.name,
    }


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def extract_title(text: str, max_len: int = 32) -> str:
    """从建议文本中截取标题（第一个标点前）"""
    for sep in ["。", ".", "，", ",", "；", ";"]:
        idx = text.find(sep)
        if 0 < idx <= max_len + 3:
            return text[:idx]
    return text[:max_len] + ("..." if len(text) > max_len else "")


def extract_tags(text: str, keywords: list[str], limit: int = 4) -> list[str]:
    """从建议文本中提取关联的关键词作为 tag"""
    tags, seen = [], set()
    for kw in keywords:
        if kw and kw in text and kw not in seen:
            tags.append(kw)
            seen.add(kw)
            if len(tags) >= limit:
                break
    return tags


def score_badge_info(score: int) -> tuple[str, str]:
    """根据分数返回 (评级文字, badge 颜色类名)"""
    if score >= 90:
        return "极佳 · 强烈推荐投递", "great"
    elif score >= 75:
        return "良好 · 有提升空间", "good"
    elif score >= 60:
        return "中等 · 需要优化", ""
    else:
        return "较低 · 建议重写", "poor"


def classify_priority(idx: int, total: int) -> str:
    """根据位置分配优先级"""
    if idx < min(2, total):
        return "high"
    elif idx < min(4, total):
        return "medium"
    else:
        return "low"


def coverage_rate(matched: list[str], missing: list[str]) -> float:
    total = len(matched) + len(missing)
    return (len(matched) / total * 100) if total > 0 else 0.0


def _render_clear_history_dialog(flag_key: str, cancel_key: str, confirm_key: str, count: int | None = None) -> None:
    """渲染"确认清空历史"弹窗（历史页 / 设置页共用）。"""
    if not st.session_state.get(flag_key):
        return
    count_text = f"全部 **{count} 条** 分析记录" if count is not None else "全部分析记录"

    @st.dialog("确认清空所有历史记录")
    def _dialog():
        st.warning(f"⚠️ 此操作将永久删除{count_text}，且不可恢复！")
        dlg_c1, dlg_c2 = st.columns(2)
        with dlg_c1:
            if st.button("取消", key=cancel_key, use_container_width=True):
                st.session_state[flag_key] = False
                st.rerun()
        with dlg_c2:
            if st.button("确认清空", key=confirm_key, use_container_width=True, type="primary"):
                db = SessionLocal()
                try:
                    db.query(ResumeAnalysis).delete()
                    db.commit()
                finally:
                    db.close()
                st.session_state[flag_key] = False
                st.success("已清空所有历史记录")
                st.rerun()

    _dialog()


def _register_cn_font() -> str:
    """注册中文 PDF 字体（STSong-Light），失败时回退 Helvetica。"""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        return "STSong-Light"
    except Exception:
        return "Helvetica"


def _new_pdf_doc(title: str):
    """创建 A4 PDF 文档，返回 (buffer, doc, 中文字体名)。"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate
    from io import BytesIO
    cn_font = _register_cn_font()
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title=title,
    )
    return buf, doc, cn_font


def _make_pdf_styles(cn_font: str) -> dict:
    """创建 reportlab 排版样式字典（含中文字体），PDF 生成共用。"""
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    styles = getSampleStyleSheet()
    tc = colors.HexColor("#3D5A80")
    return {
        "name": ParagraphStyle("Name", parent=styles["Heading1"],
            fontName=cn_font, fontSize=22, leading=26,
            textColor=colors.HexColor("#2C3E2D"), spaceAfter=4),
        "title": ParagraphStyle("Title", parent=styles["Normal"],
            fontName=cn_font, fontSize=13, leading=16,
            textColor=tc, spaceAfter=8),
        "contact": ParagraphStyle("Contact", parent=styles["Normal"],
            fontName=cn_font, fontSize=10, leading=14,
            textColor=colors.HexColor("#555555"), spaceAfter=10),
        "section": ParagraphStyle("Section", parent=styles["Heading2"],
            fontName=cn_font, fontSize=15, leading=18,
            textColor=colors.HexColor("#2C3E2D"),
            spaceBefore=12, spaceAfter=8),
        "item_title": ParagraphStyle("ItemTitle", parent=styles["Normal"],
            fontName=cn_font, fontSize=11.5, leading=15,
            textColor=colors.HexColor("#2C3E2D")),
        "item_meta": ParagraphStyle("ItemMeta", parent=styles["Normal"],
            fontName=cn_font, fontSize=9.5, leading=12,
            textColor=colors.HexColor("#888888")),
        "body": ParagraphStyle("Body", parent=styles["Normal"],
            fontName=cn_font, fontSize=10.5, leading=16,
            textColor=colors.HexColor("#333333"), leftIndent=12),
    }


def _append_pdf_header(story, b, name_style, title_style, contact_style, title_fallback: str = "求职意向") -> None:
    """写入 PDF 头部：头像（可选）+ 姓名 + 求职意向 + 联系方式 + 分隔线。"""
    from base64 import b64decode
    from io import BytesIO
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Table, TableStyle, Paragraph, HRFlowable

    if b.get("avatar"):
        try:
            img_buf = BytesIO(b64decode(b["avatar"]))
            img = Image(img_buf, width=22 * mm, height=27 * mm)
            header_data = [[img, [
                Paragraph(b.get("name") or "姓名", name_style),
                Paragraph(b.get("title") or title_fallback, title_style),
                Paragraph(_build_contact_line_pdf(b), contact_style),
            ]]]
            header_tbl = Table(header_data, colWidths=[28 * mm, None])
            header_tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(header_tbl)
        except Exception:
            story.append(Paragraph(b.get("name") or "姓名", name_style))
            story.append(Paragraph(b.get("title") or title_fallback, title_style))
            story.append(Paragraph(_build_contact_line_pdf(b), contact_style))
    else:
        story.append(Paragraph(b.get("name") or "姓名", name_style))
        story.append(Paragraph(b.get("title") or title_fallback, title_style))
        story.append(Paragraph(_build_contact_line_pdf(b), contact_style))

    story.append(HRFlowable(width="100%", thickness=0.5,
                            color=colors.HexColor("#E5DFD3"),
                            spaceBefore=4, spaceAfter=4))


# ---------------------------------------------------------------------------
# 侧边栏
# ---------------------------------------------------------------------------
NAV_ITEMS = [
    ("upload",   "📊", "简历分析"),
    ("history",  "📋", "分析历史"),
    ("settings", "⚙️", "模型设置"),
]


def render_sidebar():
    # 兜底初始化页面状态
    if "current_page" not in st.session_state:
        st.session_state.current_page = "upload"

    with st.sidebar:
        st.markdown("""
        <div class="sidebar-brand">
            <div class="logo-icon">📄</div>
            <div class="brand-text">
                <div class="brand-title">智鉴简历</div>
                <div class="brand-subtitle">智能简历优化平台 v2.0</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        for key, icon, label in NAV_ITEMS:
            is_active = st.session_state.current_page == key
            btn_label = f"{icon}  {label}"
            if st.button(
                btn_label,
                key=f"nav_{key}",
                use_container_width=True,
                type="secondary" if is_active else "tertiary",
            ):
                st.session_state.current_page = key
                # 切到非结果页时清空历史报告
                if key != "upload":
                    st.session_state.pop("analysis_result", None)
                st.rerun()

        st.markdown("""
        <div class="features-section">
            <div class="features-title">核心能力</div>
            <div class="feature-item">
                <div class="feature-icon f-green">🧠</div>AI 语义匹配分析
            </div>
            <div class="feature-item">
                <div class="feature-icon f-orange">✨</div>逐项优化建议
            </div>
            <div class="feature-item">
                <div class="feature-icon f-purple">📊</div>差距量化分析
            </div>
            <div class="feature-item">
                <div class="feature-icon f-gray">🔒</div>数据隐私保障
            </div>
        </div>
        """, unsafe_allow_html=True)


render_sidebar()


# ---------------------------------------------------------------------------
# 上传页
# ---------------------------------------------------------------------------
def render_upload_page():
    st.markdown("""
    <div style="text-align: center; margin-bottom: 2rem;">
        <span class="ai-tag">🤖 AI-Powered Resume Optimization</span>
        <h1 class="main-title">智鉴简历</h1>
        <p class="main-subtitle">上传简历和目标岗位描述，AI 将从多维度分析匹配度并提供专业优化建议</p>
    </div>
    """, unsafe_allow_html=True)

    # 初始化上传状态（用于徽章显示）
    if "resume_uploaded" not in st.session_state:
        st.session_state["resume_uploaded"] = False
    if "job_uploaded" not in st.session_state:
        st.session_state["job_uploaded"] = False
    if "resume_file_name" not in st.session_state:
        st.session_state["resume_file_name"] = ""
    if "job_file_name" not in st.session_state:
        st.session_state["job_file_name"] = ""

    def _on_resume_change():
        f = st.session_state.get("resume")
        st.session_state["resume_uploaded"] = f is not None
        st.session_state["resume_file_name"] = f.name if f else ""
        if f is not None:
            st.session_state["resume_file_bytes"] = f.getvalue()

    def _on_job_change():
        f = st.session_state.get("job")
        st.session_state["job_uploaded"] = f is not None
        st.session_state["job_file_name"] = f.name if f else ""
        if f is not None:
            st.session_state["job_file_bytes"] = f.getvalue()

    def _remove_resume():
        st.session_state["resume_uploaded"] = False
        st.session_state["resume_file_name"] = ""
        st.session_state.pop("resume_file_bytes", None)

    def _remove_job():
        st.session_state["job_uploaded"] = False
        st.session_state["job_file_name"] = ""
        st.session_state.pop("job_file_bytes", None)

    col1, col2 = st.columns(2, gap="medium")

    with col1:
        resume_ready = st.session_state["resume_uploaded"]
        resume_name = st.session_state["resume_file_name"]
        resume_badge_cls = "ready" if resume_ready else "empty"
        if resume_ready:
            resume_badge_html = (
                f'<div class="upload-status {resume_badge_cls}">'
                f'<span class="status-dot"></span><span class="file-name">📄 {resume_name}</span></div>'
            )
        else:
            resume_badge_html = (
                '<div class="upload-status empty"><span class="status-dot"></span>○ 待上传</div>'
            )
        resume_head_cols = st.columns([12, 1])
        with resume_head_cols[0]:
            st.markdown(f"""
            <div class="upload-card">
                <div class="upload-header">
                    <div class="upload-icon green">📄</div>
                    <div class="upload-meta">
                        <div class="upload-title">上传简历</div>
                        <div class="upload-subtitle">📎 支持 PDF / TXT 格式</div>
                    </div>
                    {resume_badge_html}
                </div>
            </div>
            """, unsafe_allow_html=True)
        with resume_head_cols[1]:
            if resume_ready:
                st.markdown("<div style='height:0.45rem'></div>", unsafe_allow_html=True)
                if st.button("×", key="remove_resume_btn", on_click=_remove_resume,
                            type="secondary", help="删除已上传的简历文件"):
                    pass
        if st.session_state["resume_uploaded"]:
            resume_file = None
        else:
            resume_file = st.file_uploader(
                "上传简历", type=["pdf", "txt"],
                key="resume", label_visibility="collapsed",
                on_change=_on_resume_change,
            )
            st.session_state["resume_uploaded"] = resume_file is not None

    with col2:
        job_ready = st.session_state["job_uploaded"]
        job_name = st.session_state["job_file_name"]
        job_badge_cls = "ready" if job_ready else "empty"
        if job_ready:
            job_badge_html = (
                f'<div class="upload-status {job_badge_cls}">'
                f'<span class="status-dot"></span><span class="file-name">💼 {job_name}</span></div>'
            )
        else:
            job_badge_html = (
                '<div class="upload-status empty"><span class="status-dot"></span>○ 待上传</div>'
            )
        job_head_cols = st.columns([12, 1])
        with job_head_cols[0]:
            st.markdown(f"""
            <div class="upload-card upload-card-blue">
                <div class="upload-header">
                    <div class="upload-icon blue">💼</div>
                    <div class="upload-meta">
                        <div class="upload-title">上传岗位描述</div>
                        <div class="upload-subtitle">📎 支持 PDF / TXT 格式</div>
                    </div>
                    {job_badge_html}
                </div>
            </div>
            """, unsafe_allow_html=True)
        with job_head_cols[1]:
            if job_ready:
                st.markdown("<div style='height:0.45rem'></div>", unsafe_allow_html=True)
                if st.button("×", key="remove_job_btn", on_click=_remove_job,
                            type="secondary", help="删除已上传的岗位描述文件"):
                    pass
        if st.session_state["job_uploaded"]:
            job_file = None
        else:
            job_file = st.file_uploader(
                "上传岗位描述", type=["pdf", "txt"],
                key="job", label_visibility="collapsed",
                on_change=_on_job_change,
            )
            st.session_state["job_uploaded"] = job_file is not None

    st.markdown('<div class="divider-text">或直接粘贴岗位描述</div>', unsafe_allow_html=True)
    job_text_paste = st.text_area(
        "粘贴岗位描述", height=120,
        placeholder="将 JD 文本粘贴到此处，可与文件上传二选一...",
        label_visibility="collapsed",
    )

    col_btn1, col_btn2, col_btn3 = st.columns([1, 1.2, 1])
    with col_btn2:
        is_analyzing = st.session_state.get("is_analyzing", False)
        analyze_btn = st.button(
            "🔍 开始智能分析",
            type="primary",
            use_container_width=True,
            disabled=is_analyzing,
        )

    # 执行分析
    if analyze_btn:
        if not st.session_state["resume_uploaded"]:
            st.warning("⚠️ 请先上传简历文件")
            st.stop()

        st.session_state["is_analyzing"] = True
        st.rerun()

    if st.session_state.get("is_analyzing"):
        status = st.empty()
        status.info("⏳ 正在解析简历文件...")
        resume_bytes = st.session_state.get("resume_file_bytes")
        if resume_bytes is not None:
            import io
            resume_file_obj = io.BytesIO(resume_bytes)
            resume_file_obj.name = st.session_state["resume_file_name"]
            resume_meta = parse_uploaded_file(resume_file_obj)
        else:
            resume_meta = parse_uploaded_file(resume_file)

        job_text = ""
        job_meta = None
        if job_text_paste.strip():
            job_text = job_text_paste.strip()
            job_meta = {
                "text": job_text,
                "filename": "粘贴文本",
                "file_size": len(job_text.encode("utf-8")),
                "page_count": None,
            }
        elif st.session_state["job_uploaded"]:
            status.info("⏳ 正在解析岗位描述...")
            job_bytes = st.session_state.get("job_file_bytes")
            if job_bytes is not None:
                job_file_obj = io.BytesIO(job_bytes)
                job_file_obj.name = st.session_state["job_file_name"]
                job_meta = parse_uploaded_file(job_file_obj)
            else:
                job_meta = parse_uploaded_file(job_file)
            job_text = job_meta["text"]
        else:
            st.session_state["is_analyzing"] = False
            status.empty()
            st.warning("⚠️ 请上传岗位描述文件或直接粘贴 JD 文本")
            st.stop()

        try:
            status.info("🤖 AI 正在多维度分析中，请稍候...")
            result = analyze_resume(
                resume_meta["text"],
                job_text,
                llm_config=st.session_state.get("llm_config"),
            )
            result_dict = result.model_dump()
            status.empty()

            st.session_state["analysis_result"] = result_dict
            st.session_state["resume_meta"] = resume_meta
            st.session_state["job_meta"] = job_meta
            st.session_state["analysis_time"] = datetime.now()
            st.session_state["current_page"] = "result"

            # 保存到分析历史
            db = SessionLocal()
            try:
                record = ResumeAnalysis(
                    resume_filename=resume_meta.get("filename", ""),
                    job_filename=job_meta.get("filename", ""),
                    resume_text=resume_meta.get("text", ""),
                    job_text=job_text,
                    fit_score=result_dict["fit_score"],
                    key_strengths=result_dict.get("key_strengths", []),
                    recommendations=result_dict.get("recommendations", []),
                    summary=result_dict.get("summary", ""),
                    raw_output=json.dumps(result_dict, ensure_ascii=False, default=str),
                )
                db.add(record)
                db.commit()
            finally:
                db.close()

            st.session_state["is_analyzing"] = False
            st.rerun()

        except Exception as e:
            logger.exception("分析过程出错")
            st.session_state["is_analyzing"] = False
            status.empty()
            st.error(f"❌ 分析失败：{e}")
            return


# ---------------------------------------------------------------------------
# 结果页
# ---------------------------------------------------------------------------
def render_result_page():
    result_dict = st.session_state["analysis_result"]
    resume_meta = st.session_state["resume_meta"]
    job_meta = st.session_state["job_meta"]
    analysis_time = st.session_state["analysis_time"]

    fit_score = result_dict["fit_score"]
    matched = result_dict.get("matched_keywords", [])
    missing = result_dict.get("missing_keywords", [])
    recommendations = result_dict.get("recommendations", [])
    summary = result_dict.get("summary", "")
    key_strengths = result_dict.get("key_strengths", [])

    score_label, badge_class = score_badge_info(fit_score)
    cov = coverage_rate(matched, missing)
    ring_deg = int(fit_score * 3.6)

    # ---------- 面包屑 + 顶部操作 ----------
    bc_col, btn_col = st.columns([3, 1])
    with bc_col:
        st.markdown("""
        <div class="breadcrumb">
            <span class="crumb-icon">‹</span>
            <span>简历分析</span>
            <span class="sep">›</span>
            <span class="current">分析报告</span>
        </div>
        """, unsafe_allow_html=True)
    with btn_col:
        if st.button("← 返回", key="back_to_upload", use_container_width=True, type="secondary"):
            # 清除分析状态，返回上传页面（分析结果已在完成时保存到历史）
            _from_history = st.session_state.get("from_history", False)
            for k in ["analysis_result", "analysis_time", "resume_meta", "job_meta",
                      "from_history", "is_analyzing"]:
                st.session_state.pop(k, None)
            st.session_state["current_page"] = "history" if _from_history else "upload"
            st.rerun()

    # ---------- 文件信息行 ----------
    jd_display_name = re.sub(r"\.(pdf|txt)$", "", job_meta["filename"], flags=re.IGNORECASE)
    jd_meta_text = "岗位JD · 大牛"
    if job_meta.get("page_count"):
        jd_meta_text = f"岗位JD · {job_meta['page_count']}页"

    resume_meta_parts = [format_size(resume_meta["file_size"])]
    if resume_meta.get("page_count"):
        resume_meta_parts.append(f"{resume_meta['page_count']}页")
    resume_meta_text = " · ".join(resume_meta_parts)

    st.markdown(f"""
    <div class="file-info-row">
        <div class="file-card">
            <div class="file-icon-box green">📄</div>
            <div style="min-width:0;">
                <div class="file-name">{resume_meta['filename']}</div>
                <div class="file-meta">{resume_meta_text}</div>
            </div>
        </div>
        <div class="swap-icon">⇄</div>
        <div class="file-card">
            <div class="file-icon-box blue">💼</div>
            <div style="min-width:0;">
                <div class="file-name">{jd_display_name}</div>
                <div class="file-meta">{jd_meta_text}</div>
            </div>
        </div>
        <div class="timestamp">
            <div class="ts-title">分析完成于</div>
            <div class="ts-time">{analysis_time.strftime("%Y-%m-%d %H:%M")}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ---------- 分数环 + 关键词差距 ----------
    col_score, col_kw = st.columns(2, gap="medium")

    with col_score:
        st.markdown(f"""
        <div class="score-card">
            <div class="score-label">综合匹配度</div>
            <div class="score-ring-wrap">
                <div class="score-ring" style="
                    background: conic-gradient(
                        #7CA982 0deg {ring_deg}deg,
                        #F0EAE0 {ring_deg}deg 360deg
                    );
                ">
                    <div class="score-value-wrap">
                        <div class="score-value">{fit_score}</div>
                        <div class="score-unit">百分制</div>
                    </div>
                </div>
            </div>
            <div class="score-badge {badge_class}">{score_label}</div>
            <div class="score-hint">超过 {int((1 - fit_score/100) * 100) + fit_score - 12}% 的竞争者，建议优化关键词与项目经验</div>
        </div>
        """, unsafe_allow_html=True)

    with col_kw:
        all_keywords = matched + missing
        kw_html_parts = []
        for kw in missing:
            kw_html_parts.append(f'<span class="kw red">{kw}</span>')
        for kw in matched:
            kw_html_parts.append(f'<span class="kw green">{kw}</span>')
        if not kw_html_parts:
            kw_html_parts.append('<span class="kw gray">暂无关键词数据</span>')

        st.markdown(f"""
        <div class="keyword-card">
            <div class="keyword-title">
                <span style="color:#5C8A66;">🔍</span> 关键词差距
            </div>
            <div class="keyword-subtitle">简历高频词 vs. 你的简历</div>
            <div class="keyword-tags">
                {"".join(kw_html_parts)}
            </div>
            <div class="keyword-stats">
                <div class="kw-stat">
                    <div class="kw-stat-value">{len(matched)}</div>
                    <div class="kw-stat-label">已匹配关键词</div>
                </div>
                <div class="kw-stat">
                    <div class="kw-stat-value red">{len(missing)}</div>
                    <div class="kw-stat-label">待补充关键词</div>
                </div>
                <div class="kw-stat">
                    <div class="kw-stat-value">{cov:.0f}%</div>
                    <div class="kw-stat-label">覆盖率</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ---------- 优化建议 ----------
    total_recs = len(recommendations)
    est_boost = min(25, 5 + total_recs * 2)  # 估算可提升匹配度

    if "filter_tab" not in st.session_state:
        st.session_state["filter_tab"] = "全部"

    st.markdown(f"""
    <div class="suggestions-section">
        <div class="section-header">
            <div>
                <div class="section-title">💡 优化建议</div>
                <div class="section-subtitle">共 {total_recs} 项可优化点，预计可提升匹配度 {est_boost}%</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Tab 切换（用 st.session_state 控制）
    tab_cols = st.columns([1, 1, 1, 6])
    with tab_cols[0]:
        if st.button("全部", type="secondary",
                     use_container_width=True,
                     disabled=st.session_state["filter_tab"] == "全部"):
            st.session_state["filter_tab"] = "全部"
            st.rerun()
    with tab_cols[1]:
        if st.button("高优先级", type="secondary",
                     use_container_width=True,
                     disabled=st.session_state["filter_tab"] == "高优先级"):
            st.session_state["filter_tab"] = "高优先级"
            st.rerun()
    with tab_cols[2]:
        if st.button("关键词", type="secondary",
                     use_container_width=True,
                     disabled=st.session_state["filter_tab"] == "关键词"):
            st.session_state["filter_tab"] = "关键词"
            st.rerun()

    # 过滤建议
    enriched = []
    for i, rec in enumerate(recommendations):
        priority = classify_priority(i, total_recs)
        enriched.append({
            "priority": priority,
            "text": rec,
            "title": extract_title(rec),
            "tags": extract_tags(rec, missing + matched),
        })

    if st.session_state["filter_tab"] == "高优先级":
        filtered = [e for e in enriched if e["priority"] == "high"]
    elif st.session_state["filter_tab"] == "关键词":
        filtered = [e for e in enriched if e["tags"]]
    else:
        filtered = enriched

    if not filtered:
        st.markdown('<div style="text-align:center;color:#8B9A8C;padding:2rem;">该分类下暂无建议</div>', unsafe_allow_html=True)

    for item in filtered:
        priority_label = {"high": "高优先级", "medium": "中优先级", "low": "低优先级"}[item["priority"]]
        tags_html = "".join(f'<span class="tag">+ {t}</span>' for t in item["tags"]) if item["tags"] else ""
        st.markdown(f"""
        <div class="suggestion-card {item['priority']}-priority">
            <div class="suggestion-header">
                <span class="priority-badge {item['priority']}">{priority_label}</span>
                <div class="suggestion-title">{item['title']}</div>
                <div class="suggestion-arrow">›</div>
            </div>
            <div class="suggestion-desc">{item['text']}</div>
            {f'<div class="suggestion-tags">{tags_html}</div>' if tags_html else ''}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # ---------- 在线编辑简历 ----------
    resume_text = resume_meta.get("text", "")

    # 初始化结构化简历数据
    if "structured_resume" not in st.session_state or not st.session_state.get("resume_editor_v2_open"):
        st.session_state["structured_resume"] = {
            "theme": "#3D5A80",
            "basic": {
                "name": resume_meta.get("filename", "").replace(".pdf", "").replace(".txt", "") or "姓名",
                "title": "AI应用开发工程师",
                "avatar": "",
                "gender": "",
                "birthday": "",
                "phone": "",
                "email": "",
                "address": "",
            },
            "modules": [
                {
                    "id": "edu_1",
                    "type": "edu",
                    "name": "学历",
                    "visible": True,
                    "items": [
                        {"school": "学校名称", "major": "专业", "degree": "本科",
                         "start": "2020/09", "end": "2024/06", "gpa": "", "desc": ""}
                    ],
                },
                {
                    "id": "skill_1",
                    "type": "skill",
                    "name": "专业技能",
                    "visible": True,
                    "content": "• 编程语言：掌握 Python，熟悉 Java\n• 框架应用：熟悉 LangChain 开发流程\n• 数据处理：熟悉 Pandas、NumPy",
                },
                {
                    "id": "project_1",
                    "type": "project",
                    "name": "项目经历",
                    "visible": True,
                    "items": [
                        {"name": "校园二手交易平台", "role": "后端开发",
                         "start": "2025/03", "end": "2025/04",
                         "link": "", "desc": "技术栈：Spring Boot + MyBatis + MySQL + Vue\n前后端分离二手交易平台，实现用户端与管理端功能。"}
                    ],
                },
                {
                    "id": "adv_1",
                    "type": "custom",
                    "name": "个人优势",
                    "visible": True,
                    "content": "• 具备良好的沟通能力和团队协作精神\n• 学习能力强，乐于接受新技术",
                },
            ],
            "active_module_id": "basic",
            "active_item_idx": {},
        }
    if "resume_editor_v2_open" not in st.session_state:
        st.session_state["resume_editor_v2_open"] = False
    if "show_add_modal" not in st.session_state:
        st.session_state["show_add_modal"] = False

    # 添加模块的弹窗（用 streamlit dialog）
    if st.session_state["show_add_modal"]:
        @st.dialog("选择要添加的模块", width="small")
        def _add_module_dialog():
            st.markdown("<div style='color:#666;font-size:0.85rem;margin-bottom:0.8rem;'>请选择简历模块类型</div>",
                        unsafe_allow_html=True)
            options = [
                ("🎓", "教育经历", "edu", "教育背景、学历、专业等"),
                ("💼", "工作经历", "work", "公司、职位、工作描述等"),
                ("🛠️", "项目经历", "project", "项目名称、角色、链接等"),
                ("🏆", "获奖经历", "award", "奖项、级别、获奖时间等"),
                ("📜", "证书 / 资质", "cert", "技能证书、专业认证等"),
                ("📝", "自定义模块", "custom", "自由编写任意模块内容"),
            ]
            for icon, name, mtype, desc in options:
                col1, col2 = st.columns([1, 6])
                with col1:
                    st.markdown(f"<div style='font-size:1.5rem;text-align:center;'>{icon}</div>", unsafe_allow_html=True)
                with col2:
                    if st.button(f"{name} — {desc}", key=f"add_{mtype}_modal",
                                use_container_width=True):
                        sr_now = st.session_state["structured_resume"]
                        import time
                        new_id = f"{mtype}_{len(sr_now['modules']) + 1}_{int(time.time() % 10000)}"
                        if mtype == "edu":
                            sr_now["modules"].append({
                                "id": new_id, "type": "edu", "name": "教育经历", "visible": True,
                                "items": [{"school": "学校名称", "major": "专业",
                                           "degree": "本科", "start": "", "end": "",
                                           "gpa": "", "desc": ""}]
                            })
                        elif mtype == "work":
                            sr_now["modules"].append({
                                "id": new_id, "type": "work", "name": "工作经历", "visible": True,
                                "items": [{"company": "公司名称", "position": "职位",
                                           "start": "", "end": "", "desc": ""}]
                            })
                        elif mtype == "project":
                            sr_now["modules"].append({
                                "id": new_id, "type": "project", "name": "项目经历", "visible": True,
                                "items": [{"name": "项目名称", "role": "我的角色",
                                           "start": "", "end": "", "link": "", "desc": ""}]
                            })
                        elif mtype == "award":
                            sr_now["modules"].append({
                                "id": new_id, "type": "award", "name": "获奖经历", "visible": True,
                                "items": [{"name": "奖项名称", "level": "", "date": "", "desc": ""}]
                            })
                        elif mtype == "cert":
                            sr_now["modules"].append({
                                "id": new_id, "type": "skill", "name": "证书 / 资质", "visible": True,
                                "content": "• 证书 1\n• 证书 2"
                            })
                        else:
                            sr_now["modules"].append({
                                "id": new_id, "type": "custom", "name": "自定义模块", "visible": True,
                                "content": "在此输入模块内容..."
                            })
                        sr_now["active_module_id"] = new_id
                        st.session_state["show_add_modal"] = False
                        st.rerun()
            st.markdown('<div style="height:0.5rem;"></div>', unsafe_allow_html=True)
            if st.button("取消", key="add_modal_cancel", use_container_width=True, type="secondary"):
                st.session_state["show_add_modal"] = False
                st.rerun()
        _add_module_dialog()

    st.markdown('<div style="margin-top:1.5rem;"></div>', unsafe_allow_html=True)
    edit_head1, edit_head2 = st.columns([3, 1])
    with edit_head1:
        st.markdown("""
        <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:0.3rem;">
            <span style="font-size:1.3rem;">📝</span>
            <span style="font-size:1.05rem;font-weight:600;color:#2C3E2D;">在线编辑简历</span>
            <span style="font-size:0.78rem;color:#8B9A8C;">左侧编辑模块，右侧实时预览简历效果</span>
        </div>
        """, unsafe_allow_html=True)
    with edit_head2:
        if st.session_state["resume_editor_v2_open"]:
            if st.button("✕ 关闭编辑器", type="secondary", use_container_width=True, key="close_v2"):
                st.session_state["resume_editor_v2_open"] = False
                st.rerun()
        else:
            if st.button("📝 打开编辑器", type="primary", use_container_width=True, key="open_v2"):
                st.session_state["resume_editor_v2_open"] = True
                st.rerun()

    if st.session_state["resume_editor_v2_open"]:
        st.markdown('<div style="margin-top:0.8rem;"></div>', unsafe_allow_html=True)
        sr = st.session_state["structured_resume"]
        # 固定主题色
        if "theme" not in sr:
            sr["theme"] = "#3D5A80"
        left, right = st.columns([1, 1.2], gap="large")

        # ============== 左侧：模块面板 + 编辑 ==============
        with left:
            st.markdown('<div style="height:1rem;"></div>', unsafe_allow_html=True)

            # 模块列表
            st.markdown("""
            <div class="resume-sidebar-title" style="display:flex;align-items:center;gap:6px;margin-bottom:8px;font-weight:600;font-size:0.95rem;color:#2C3E2D;">
                <span>📚</span><span>布局</span>
            </div>
            """, unsafe_allow_html=True)

            # 基本信息（固定，单行布局）
            is_basic_active = sr["active_module_id"] == "basic"
            b_cols = st.columns([0.4, 0.5, 5, 0.7, 0.7])
            with b_cols[0]:
                st.markdown("""
                <div style="display:flex;align-items:center;justify-content:center;
                            height:38px;color:#bbb;font-size:0.9rem;cursor:grab;">⋮⋮</div>
                """, unsafe_allow_html=True)
            with b_cols[1]:
                st.markdown("""
                <div style="display:flex;align-items:center;justify-content:center;
                            height:38px;font-size:1.05rem;">🧑</div>
                """, unsafe_allow_html=True)
            with b_cols[2]:
                basic_active_style = (
                    "background:#F5F0E5;border:1.5px solid #3D5A80;"
                    if is_basic_active else
                    "background:#FFFFFF;border:1px solid #EDE5D8;"
                )
                if st.button("  基本信息", key="basic_edit_trigger", use_container_width=True):
                    sr["active_module_id"] = "basic"
                    st.rerun()
                st.markdown(f"""
                <style>
                div[data-testid="stButton"] button[key="basic_edit_trigger"] {{
                    {basic_active_style}
                    border-radius:10px !important;
                    height:38px !important;
                    min-height:38px !important;
                    padding:0 12px !important;
                    font-size:0.88rem !important;
                    font-weight:500 !important;
                    color:#2C3E2D !important;
                    box-shadow:none !important;
                    text-align:left !important;
                    justify-content:flex-start !important;
                }}
                div[data-testid="stButton"] button[key="basic_edit_trigger"]:hover {{
                    border-color:#3D5A80 !important;
                    background:#F5F0E5 !important;
                }}
                </style>
                """, unsafe_allow_html=True)
            with b_cols[3]:
                # 基本信息没有隐藏选项，保留空白
                st.markdown("""
                <div style="display:flex;align-items:center;justify-content:center;
                            height:38px;color:#bbb;font-size:0.85rem;">🔒</div>
                """, unsafe_allow_html=True)
            with b_cols[4]:
                # 基本信息不可删除
                st.markdown("""
                <div style="display:flex;align-items:center;justify-content:center;
                            height:38px;color:#bbb;font-size:0.85rem;">—</div>
                """, unsafe_allow_html=True)

            # 动态模块
            for idx, mod in enumerate(sr["modules"]):
                mid = mod["id"]
                is_active = sr["active_module_id"] == mid
                mod_icon_map = {"edu": "🎓", "skill": "⚡", "project": "🛠️",
                                "custom": "📋", "work": "💼", "award": "🏆"}
                icon = mod_icon_map.get(mod["type"], "📋")
                eye_icon = "👁" if mod["visible"] else "🚫"
                is_first = (idx == 0)
                is_last = (idx == len(sr["modules"]) - 1)

                # 同一行：拖动手柄 + 上下移动 + 图标 + 名称 + 显示/隐藏 + 删除
                m_cols = st.columns([0.4, 0.55, 0.55, 4, 0.7, 0.7])
                with m_cols[0]:
                    st.markdown(f"""
                    <div style="display:flex;align-items:center;justify-content:center;
                                height:38px;color:#bbb;font-size:0.9rem;">⋮⋮</div>
                    """, unsafe_allow_html=True)
                with m_cols[1]:
                    if st.button("▲", key=f"up_{mid}", help="上移", disabled=is_first, type="secondary"):
                        if idx > 0:
                            sr["modules"][idx - 1], sr["modules"][idx] = sr["modules"][idx], sr["modules"][idx - 1]
                            st.rerun()
                with m_cols[2]:
                    if st.button("▼", key=f"down_{mid}", help="下移", disabled=is_last, type="secondary"):
                        if idx < len(sr["modules"]) - 1:
                            sr["modules"][idx + 1], sr["modules"][idx] = sr["modules"][idx], sr["modules"][idx + 1]
                            st.rerun()
                with m_cols[3]:
                    active_style = (
                        "background:#F5F0E5;border:1.5px solid #3D5A80;"
                        if is_active else
                        "background:#FFFFFF;border:1px solid #EDE5D8;"
                    )
                    if st.button(
                        f"  {mod['name']}",
                        key=f"mod_edit_{mid}",
                        use_container_width=True,
                    ):
                        sr["active_module_id"] = mid
                        st.rerun()
                    st.markdown(f"""
                    <style>
                    div[data-testid="stButton"] button[key="mod_edit_{mid}"] {{
                        {active_style}
                        border-radius:10px !important;
                        height:38px !important;
                        min-height:38px !important;
                        padding:0 12px !important;
                        font-size:0.88rem !important;
                        font-weight:500 !important;
                        color:#2C3E2D !important;
                        box-shadow:none !important;
                        text-align:left !important;
                        justify-content:flex-start !important;
                    }}
                    div[data-testid="stButton"] button[key="mod_edit_{mid}"]:hover {{
                        border-color:#3D5A80 !important;
                        background:#F5F0E5 !important;
                    }}
                    </style>
                    """, unsafe_allow_html=True)
                with m_cols[4]:
                    if st.button(eye_icon, key=f"vis_{mid}", help="显示/隐藏", type="secondary"):
                        mod["visible"] = not mod["visible"]
                        st.rerun()
                with m_cols[5]:
                    if st.button("🗑", key=f"del_{mid}", help="删除模块", type="secondary"):
                        sr["modules"] = [m for m in sr["modules"] if m["id"] != mid]
                        if sr["active_module_id"] == mid:
                            sr["active_module_id"] = "basic"
                        st.rerun()

            # + 添加模块（独立大按钮）
            st.markdown('<div style="height:0.6rem;"></div>', unsafe_allow_html=True)
            if st.button("➕ 添加模块", key="add_module_btn", use_container_width=True, type="secondary"):
                st.session_state["show_add_modal"] = True
                st.rerun()

            st.markdown('<div style="height:1.2rem;"></div>', unsafe_allow_html=True)

            # ===== 编辑面板：根据 active_module_id 渲染 =====
            theme_c = sr["theme"]
            st.markdown(f"""
            <div style="padding:1rem 1.1rem;background:#FFFFFF;border:1px solid #EDE5D8;border-radius:14px;">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:0.9rem;">
                    <span style="width:6px;height:22px;background:{theme_c};border-radius:3px;"></span>
                    <span style="font-weight:600;font-size:1rem;color:#2C3E2D;">
                        {"基本信息" if sr["active_module_id"] == "basic" else
                         [m["name"] for m in sr["modules"] if m["id"] == sr["active_module_id"]][0] if any(
                             m["id"] == sr["active_module_id"] for m in sr["modules"]) else "编辑"}
                    </span>
                    <span style="margin-left:auto;font-size:1rem;">✏️</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown('<div style="margin-top:-10px;"></div>', unsafe_allow_html=True)

            # 基本信息编辑
            if sr["active_module_id"] == "basic":
                b = sr["basic"]
                # 头像上传
                av_col1, av_col2 = st.columns([1, 3])
                with av_col1:
                    if b.get("avatar"):
                        st.markdown(
                            f'<img src="data:image/png;base64,{b["avatar"]}" '
                            f'style="width:78px;height:94px;border-radius:10px;object-fit:cover;display:block;" />',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            '<div style="width:78px;height:94px;border-radius:10px;'
                            'background:linear-gradient(135deg,#3D5A80cc 0%, #3D5A80 100%);'
                            'display:flex;align-items:center;justify-content:center;'
                            'color:white;font-size:28px;font-weight:700;">'
                            f'{(b.get("name") or "N")[0]}</div>',
                            unsafe_allow_html=True,
                        )
                with av_col2:
                    avatar_file = st.file_uploader(
                        "上传头像", type=["png", "jpg", "jpeg"],
                        key="avatar_uploader", label_visibility="collapsed",
                    )
                    # 上传即写入（不依赖 rerun），右侧预览读取 b["avatar"] 即可同步
                    if avatar_file is not None:
                        import base64, hashlib
                        file_bytes = avatar_file.getvalue()
                        file_hash = hashlib.md5(file_bytes).hexdigest()
                        # 只有新文件才更新（避免反复写入）
                        if st.session_state.get("avatar_last_hash") != file_hash:
                            b["avatar"] = base64.b64encode(file_bytes).decode("utf-8")
                            st.session_state["avatar_last_hash"] = file_hash
                    if b.get("avatar"):
                        if st.button("🗑 删除头像", key="del_avatar", type="secondary"):
                            b["avatar"] = ""
                            st.session_state["avatar_last_hash"] = None
                            # 通过修改 key 强制 file_uploader 重置
                            st.session_state["avatar_uploader"] = None
                            st.rerun()

                st.markdown('<div style="height:0.6rem;"></div>', unsafe_allow_html=True)
                col_n1, col_n2 = st.columns(2)
                with col_n1:
                    b["name"] = st.text_input("姓名", value=b["name"], key="b_name")
                with col_n2:
                    b["title"] = st.text_input("求职意向", value=b["title"], key="b_title")
                col_p1, col_p2 = st.columns(2)
                with col_p1:
                    b["phone"] = st.text_input("📱 电话", value=b["phone"], key="b_phone")
                with col_p2:
                    b["email"] = st.text_input("✉️ 邮箱", value=b["email"], key="b_email")
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    b["birthday"] = st.text_input("🎂 生日", value=b["birthday"], key="b_bday", placeholder="1995/01")
                with col_b2:
                    b["address"] = st.text_input("📍 地址", value=b["address"], key="b_addr")

            # 动态模块编辑
            cur_mod = next((m for m in sr["modules"] if m["id"] == sr["active_module_id"]), None)
            if cur_mod:
                cur_mod["name"] = st.text_input("模块名称", value=cur_mod["name"], key=f"mod_name_{cur_mod['id']}")

                if cur_mod["type"] in ("edu",):
                    items = cur_mod.setdefault("items", [])
                    for idx, it in enumerate(list(items)):
                        with st.container(border=True):
                            st.markdown(f"<b style='color:#2C3E2D;'>📘 学历 {idx+1}</b>", unsafe_allow_html=True)
                            ic1, ic2 = st.columns(2)
                            with ic1:
                                it["school"] = st.text_input("学校", value=it.get("school", ""),
                                                              key=f"edu_s_{cur_mod['id']}_{idx}")
                            with ic2:
                                it["major"] = st.text_input("专业", value=it.get("major", ""),
                                                             key=f"edu_m_{cur_mod['id']}_{idx}")
                            ic3, ic4, ic5 = st.columns(3)
                            with ic3:
                                it["degree"] = st.text_input("学历", value=it.get("degree", ""),
                                                              key=f"edu_d_{cur_mod['id']}_{idx}")
                            with ic4:
                                it["start"] = st.text_input("开始", value=it.get("start", ""),
                                                             key=f"edu_sd_{cur_mod['id']}_{idx}",
                                                             placeholder="2020/09")
                            with ic5:
                                it["end"] = st.text_input("结束", value=it.get("end", ""),
                                                           key=f"edu_ed_{cur_mod['id']}_{idx}",
                                                           placeholder="2024/06")
                            it["gpa"] = st.text_input("GPA (可选)", value=it.get("gpa", ""),
                                                       key=f"edu_g_{cur_mod['id']}_{idx}")
                            it["desc"] = st.text_area("主要课程 / 描述", value=it.get("desc", ""),
                                                       key=f"edu_desc_{cur_mod['id']}_{idx}", height=70,
                                                       placeholder="专业前10% | 英语四级 | 主修：...")
                            if st.button(f"🗑️ 删除学历 {idx+1}", key=f"del_edu_{cur_mod['id']}_{idx}", type="secondary"):
                                items.pop(idx)
                                st.rerun()
                    if st.button("➕ 添加学历", key=f"add_edu_{cur_mod['id']}", type="primary"):
                        items.append({"school": "", "major": "", "degree": "本科",
                                      "start": "", "end": "", "gpa": "", "desc": ""})
                        st.rerun()

                elif cur_mod["type"] in ("project", "work"):
                    items = cur_mod.setdefault("items", [])
                    for idx, it in enumerate(list(items)):
                        with st.container(border=True):
                            label = "🛠️" if cur_mod["type"] == "project" else "💼"
                            st.markdown(f"<b style='color:#2C3E2D;'>{label} 经历 {idx+1}</b>", unsafe_allow_html=True)
                            if cur_mod["type"] == "project":
                                ic1, ic2 = st.columns(2)
                                with ic1:
                                    it["name"] = st.text_input("项目名称", value=it.get("name", ""),
                                                                key=f"prj_n_{cur_mod['id']}_{idx}")
                                with ic2:
                                    it["role"] = st.text_input("我的角色", value=it.get("role", ""),
                                                                key=f"prj_r_{cur_mod['id']}_{idx}")
                            else:
                                ic1, ic2 = st.columns(2)
                                with ic1:
                                    it["company"] = st.text_input("公司", value=it.get("company", ""),
                                                                   key=f"wrk_c_{cur_mod['id']}_{idx}")
                                with ic2:
                                    it["position"] = st.text_input("职位", value=it.get("position", ""),
                                                                    key=f"wrk_p_{cur_mod['id']}_{idx}")
                            ic3, ic4 = st.columns(2)
                            with ic3:
                                it["start"] = st.text_input("开始时间", value=it.get("start", ""),
                                                             key=f"prj_s_{cur_mod['id']}_{idx}", placeholder="2025/03")
                            with ic4:
                                it["end"] = st.text_input("结束时间", value=it.get("end", ""),
                                                           key=f"prj_e_{cur_mod['id']}_{idx}", placeholder="2025/06")
                            if cur_mod["type"] == "project":
                                it["link"] = st.text_input("项目链接 (可选)", value=it.get("link", ""),
                                                            key=f"prj_l_{cur_mod['id']}_{idx}",
                                                            placeholder="https://github.com/...")
                            it["desc"] = st.text_area("描述（每行一条，推荐以•开头）",
                                                       value=it.get("desc", ""),
                                                       key=f"prj_desc_{cur_mod['id']}_{idx}",
                                                       height=120,
                                                       placeholder="• 负责XXX模块开发\n• 性能优化提升30%\n• 带领3人团队完成上线")
                            del_label = "项目" if cur_mod["type"] == "project" else "经历"
                            if st.button(f"🗑️ 删除{del_label} {idx+1}",
                                          key=f"del_prj_{cur_mod['id']}_{idx}", type="secondary"):
                                items.pop(idx)
                                st.rerun()
                    add_label = "添加项目" if cur_mod["type"] == "project" else "添加工作经历"
                    if st.button(f"➕ {add_label}", key=f"add_prj_{cur_mod['id']}", type="primary"):
                        if cur_mod["type"] == "project":
                            items.append({"name": "", "role": "", "start": "", "end": "", "link": "", "desc": ""})
                        else:
                            items.append({"company": "", "position": "", "start": "", "end": "", "desc": ""})
                        st.rerun()

                elif cur_mod["type"] == "award":
                    items = cur_mod.setdefault("items", [])
                    for idx, it in enumerate(list(items)):
                        with st.container(border=True):
                            st.markdown(f"<b style='color:#2C3E2D;'>🏆 奖项 {idx+1}</b>", unsafe_allow_html=True)
                            ic1, ic2 = st.columns(2)
                            with ic1:
                                it["name"] = st.text_input("奖项名称", value=it.get("name", ""),
                                                            key=f"awd_n_{cur_mod['id']}_{idx}")
                            with ic2:
                                it["level"] = st.text_input("级别 / 等级", value=it.get("level", ""),
                                                             key=f"awd_lv_{cur_mod['id']}_{idx}")
                            ic3, ic4 = st.columns(2)
                            with ic3:
                                it["date"] = st.text_input("获奖时间", value=it.get("date", ""),
                                                            key=f"awd_d_{cur_mod['id']}_{idx}",
                                                            placeholder="2023/10")
                            with ic4:
                                pass
                            it["desc"] = st.text_area("描述 (可选)", value=it.get("desc", ""),
                                                       key=f"awd_desc_{cur_mod['id']}_{idx}", height=60)
                            if st.button(f"🗑️ 删除奖项 {idx+1}", key=f"del_awd_{cur_mod['id']}_{idx}", type="secondary"):
                                items.pop(idx)
                                st.rerun()
                    if st.button("➕ 添加奖项", key=f"add_awd_{cur_mod['id']}", type="primary"):
                        items.append({"name": "", "level": "", "date": "", "desc": ""})
                        st.rerun()

                elif cur_mod["type"] in ("skill", "custom"):
                    cur_mod["content"] = st.text_area(
                        "内容（每行一条，推荐以•开头）",
                        value=cur_mod.get("content", ""),
                        key=f"custom_content_{cur_mod['id']}",
                        height=260,
                        placeholder="• 熟悉 Python / Java 编程语言\n• 熟练使用 LangChain / Prompt Engineering\n• 熟悉 MySQL / Redis 数据库设计"
                    )

        # ============== 右侧：简历实时预览 ==============
        with right:
            st.markdown("""
            <div style="display:flex;align-items:center;gap:6px;margin-bottom:0.8rem;font-weight:600;font-size:0.95rem;color:#2C3E2D;">
                <span>👁️</span><span>在线预览</span>
            </div>
            """, unsafe_allow_html=True)
            tc = sr["theme"]
            b = sr["basic"]
            # 构建预览 HTML
            preview_parts = []
            # 头像 + 基本信息 header
            if b.get("avatar"):
                avatar_html = (
                    f'<img src="data:image/png;base64,{b["avatar"]}" '
                    f'style="width:78px;height:94px;border-radius:10px;object-fit:cover;'
                    f'flex-shrink:0;display:block;" />'
                )
            else:
                avatar_html = (
                    f'<div style="width:78px;height:94px;border-radius:10px;'
                    f'background:linear-gradient(135deg,{tc}cc 0%, {tc} 100%);'
                    f'display:flex;align-items:center;justify-content:center;'
                    f'color:white;font-size:28px;font-weight:700;flex-shrink:0;">'
                    f'{b["name"][0] if b["name"] else "N"}</div>'
                )
            header_html = f"""
            <div style="display:flex;gap:20px;align-items:flex-start;margin-bottom:20px;">
                {avatar_html}
                <div style="flex:1;min-width:0;">
                    <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:6px;">
                        <div style="font-size:22px;font-weight:700;color:#2C3E2D;">{b['name'] or '姓名'}</div>
                    </div>
                    <div style="font-size:15px;color:{tc};font-weight:600;margin-bottom:10px;">{b['title'] or '求职意向'}</div>
                    <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#555;">
            """
            if b.get("birthday"):
                header_html += f'<div>🎂 {b["birthday"]}</div>'
            if b.get("phone"):
                header_html += f'<div>📞 {b["phone"]}</div>'
            if b.get("email"):
                header_html += f'<div>✉️ {b["email"]}</div>'
            if b.get("address"):
                header_html += f'<div>📍 {b["address"]}</div>'
            header_html += "</div></div></div>"
            preview_parts.append(header_html)

            # 模块渲染
            for mod in sr["modules"]:
                if not mod["visible"]:
                    continue
                mt = mod["type"]
                sec_html = f'<div style="margin-top:20px;">'
                sec_html += f'''
                <div style="font-size:16px;font-weight:700;color:#2C3E2D;margin-bottom:12px;letter-spacing:0.3px;">
                    {mod["name"]}
                </div>
                '''
                if mt == "edu":
                    for it in mod.get("items", []):
                        date_range = ""
                        if it.get("start") or it.get("end"):
                            date_range = f"{it.get('start','')} - {it.get('end','')}".strip(" -")
                        gpa = f'<span style="margin-left:12px;color:#666;font-size:13px;">GPA: {it["gpa"]}</span>' if it.get("gpa") else ""
                        top_line = f'<div style="display:flex;justify-content:space-between;align-items:baseline;"><b style="font-size:14.5px;color:#2C3E2D;">{it.get("school","")}</b><span style="font-size:13px;color:#777;">{date_range}</span></div>'
                        sub_line = f'<div style="font-size:13.5px;color:#444;margin-top:3px;">{it.get("major","")}{" · " + it.get("degree","") if it.get("degree") else ""}{gpa}</div>'
                        desc = ""
                        if it.get("desc"):
                            lines = [ln.strip() for ln in it["desc"].split("\n") if ln.strip()]
                            desc = '<div style="font-size:13px;color:#444;margin-top:6px;line-height:1.7;">' + "<br>".join(lines) + "</div>"
                        sec_html += f'<div style="padding:8px 0;">{top_line}{sub_line}{desc}</div>'

                elif mt in ("project", "work"):
                    for it in mod.get("items", []):
                        date_range = ""
                        if it.get("start") or it.get("end"):
                            date_range = f"{it.get('start','')} - {it.get('end','')}".strip(" -")
                        if mt == "project":
                            title = f'{it.get("name","")}<span style="font-size:12.5px;color:#777;margin-left:8px;">{it.get("role","")}</span>'
                        else:
                            title = f'{it.get("company","")}<span style="font-size:12.5px;color:#777;margin-left:8px;">{it.get("position","")}</span>'
                        top_line = f'<div style="display:flex;justify-content:space-between;align-items:baseline;"><b style="font-size:14.5px;color:#2C3E2D;">{title}</b><span style="font-size:13px;color:#777;">{date_range}</span></div>'
                        link_line = ""
                        if it.get("link"):
                            link_line = f'<div style="font-size:12.5px;color:{tc};margin-top:3px;word-break:break-all;">🔗 {it["link"]}</div>'
                        desc = ""
                        if it.get("desc"):
                            lines = [ln.strip() for ln in it["desc"].split("\n") if ln.strip()]
                            desc = '<div style="font-size:13px;color:#444;margin-top:6px;line-height:1.7;">' + "<br>".join(lines) + "</div>"
                        sec_html += f'<div style="padding:8px 0;">{top_line}{link_line}{desc}</div>'

                elif mt == "award":
                    for it in mod.get("items", []):
                        date = it.get("date", "")
                        level = f'<span style="margin-left:8px;color:#888;font-size:12.5px;">{it.get("level","")}</span>' if it.get("level") else ""
                        top = f'<div style="display:flex;justify-content:space-between;align-items:baseline;"><b style="font-size:14px;color:#2C3E2D;">🏆 {it.get("name","")}{level}</b><span style="font-size:12.5px;color:#777;">{date}</span></div>'
                        d = ""
                        if it.get("desc"):
                            d = f'<div style="font-size:12.5px;color:#555;margin-top:3px;">{it["desc"]}</div>'
                        sec_html += f'<div style="padding:6px 0;">{top}{d}</div>'

                elif mt in ("skill", "custom"):
                    content = mod.get("content", "")
                    if content:
                        lines = [ln.strip() for ln in content.split("\n") if ln.strip()]
                        sec_html += '<div style="font-size:13.5px;color:#333;line-height:1.9;">' + "<br>".join(lines) + "</div>"

                sec_html += "</div>"
                preview_parts.append(sec_html)

            full_preview = "".join(preview_parts)
            st.markdown(f"""
            <div style="background:#FFFFFF;border:1px solid #EDE5D8;border-radius:16px;padding:28px 32px 40px;min-height:700px;box-shadow:0 2px 10px rgba(0,0,0,0.04);">
                {full_preview}
            </div>
            """, unsafe_allow_html=True)

            # 导出 PDF
            st.markdown('<div style="height:1rem;"></div>', unsafe_allow_html=True)
            from reportlab.lib.units import mm
            from reportlab.lib import colors
            from reportlab.platypus import Paragraph, Spacer, HRFlowable, Table, TableStyle

            buf, doc, cn_font = _new_pdf_doc(f"{b.get('name') or '简历'} - 简历")
            styles = _make_pdf_styles(cn_font)
            name_style = styles["name"]
            title_style = styles["title"]
            contact_style = styles["contact"]
            section_style = styles["section"]
            item_title_style = styles["item_title"]
            item_meta_style = styles["item_meta"]
            body_style = styles["body"]

            story = []
            _append_pdf_header(story, b, name_style, title_style, contact_style)

            # 模块
            for mod in sr["modules"]:
                if not mod["visible"]:
                    continue
                mt = mod["type"]
                story.append(Paragraph(mod["name"], section_style))
                story.append(HRFlowable(width="100%", thickness=0.5,
                                        color=colors.HexColor("#E5DFD3"),
                                        spaceBefore=0, spaceAfter=6))

                if mt == "edu":
                    for it in mod.get("items", []):
                        line1 = (
                            f"<b>{it.get('school') or '学校'}</b>"
                            f"&nbsp;&nbsp;{it.get('degree') or ''}"
                            f"&nbsp;&nbsp;{it.get('major') or ''}"
                        )
                        line1r = (
                            f"{it.get('start') or ''} - {it.get('end') or ''}"
                        )
                        data = [[Paragraph(line1, item_title_style),
                                 Paragraph(line1r, item_meta_style)]]
                        tbl = Table(data, colWidths=[None, 70 * mm])
                        tbl.setStyle(TableStyle([
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(tbl)
                        if it.get("gpa"):
                            story.append(Paragraph(f"GPA: {it['gpa']}", item_meta_style))
                        if it.get("desc"):
                            story.append(Paragraph(_format_desc_pdf(it["desc"]), body_style))
                        story.append(Spacer(1, 4))

                elif mt == "project":
                    for it in mod.get("items", []):
                        line1 = f"<b>{it.get('name') or '项目名称'}</b>"
                        line1r = (
                            f"{it.get('start') or ''} - {it.get('end') or ''}"
                        )
                        data = [[Paragraph(line1, item_title_style),
                                 Paragraph(line1r, item_meta_style)]]
                        tbl = Table(data, colWidths=[None, 70 * mm])
                        tbl.setStyle(TableStyle([
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(tbl)
                        sub = []
                        if it.get("role"):
                            sub.append(f"角色: {it['role']}")
                        if it.get("link"):
                            sub.append(f"链接: {it['link']}")
                        if sub:
                            story.append(Paragraph("&nbsp;&nbsp;· ".join(sub), item_meta_style))
                        if it.get("desc"):
                            story.append(Paragraph(_format_desc_pdf(it["desc"]), body_style))
                        story.append(Spacer(1, 4))

                elif mt == "work":
                    for it in mod.get("items", []):
                        line1 = f"<b>{it.get('company') or '公司'}</b>&nbsp;&nbsp;{it.get('position') or ''}"
                        line1r = f"{it.get('start') or ''} - {it.get('end') or ''}"
                        data = [[Paragraph(line1, item_title_style),
                                 Paragraph(line1r, item_meta_style)]]
                        tbl = Table(data, colWidths=[None, 70 * mm])
                        tbl.setStyle(TableStyle([
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(tbl)
                        if it.get("desc"):
                            story.append(Paragraph(_format_desc_pdf(it["desc"]), body_style))
                        story.append(Spacer(1, 4))

                elif mt == "award":
                    for it in mod.get("items", []):
                        line1 = f"<b>{it.get('name') or '奖项'}</b>"
                        line1r = it.get("date") or ""
                        data = [[Paragraph(line1, item_title_style),
                                 Paragraph(line1r, item_meta_style)]]
                        tbl = Table(data, colWidths=[None, 70 * mm])
                        tbl.setStyle(TableStyle([
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                        ]))
                        story.append(tbl)
                        if it.get("level"):
                            story.append(Paragraph(f"级别: {it['level']}", item_meta_style))
                        if it.get("desc"):
                            story.append(Paragraph(_format_desc_pdf(it["desc"]), body_style))
                        story.append(Spacer(1, 4))

                elif mt in ("skill", "custom"):
                    content = mod.get("content", "")
                    if content:
                        lines = [ln.strip() for ln in content.split("\n") if ln.strip()]
                        story.append(Paragraph("<br/>".join(lines), body_style))
                        story.append(Spacer(1, 4))

            doc.build(story)
            pdf_bytes = buf.getvalue()
            buf.close()

            dl_cols = st.columns([3, 1])
            with dl_cols[1]:
                st.download_button(
                    "📥 下载 PDF",
                    data=pdf_bytes,
                    file_name=f"{b.get('name') or 'resume'}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    type="primary",
                )

    # ---------- 底部固定操作栏 ----------
    st.markdown('<div style="height:80px;"></div>', unsafe_allow_html=True)  # 占位避遮挡
    st.markdown("""
    <div class="bottom-action-bar">
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b, col_c = st.columns([5, 1.2, 1.5])
    with col_b:
        if st.button("🔄 重新分析", type="secondary", use_container_width=True, key="reanalyze"):
            for k in ["analysis_result", "resume_meta", "job_meta", "analysis_time", "filter_tab",
                      "optimize_result", "optimize_show"]:
                st.session_state.pop(k, None)
            st.session_state["current_page"] = "upload"
            st.rerun()
    with col_c:
        if st.button("✨ 一键优化简历", type="primary", use_container_width=True, key="optimize"):
            st.session_state["optimize_show"] = True

    # ---------- 一键优化简历 ----------
    if st.session_state.get("optimize_show"):
        # 用 container 做优化区域的 UI
        opt_container = st.container()
        with opt_container:
            st.markdown("---")
            st.markdown("""
            <div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">
                <span style="font-size:1.2rem;">✨</span>
                <span style="font-size:1.05rem;font-weight:700;color:#2C3E2D;">AI 简历优化</span>
                <span style="font-size:0.8rem;color:#999;">基于分析结果，AI 自动优化简历措辞与内容</span>
            </div>
            """, unsafe_allow_html=True)

            # 如果还没执行优化，显示开始按钮
            if "optimize_result" not in st.session_state:
                if st.button("🚀 开始优化", type="primary", use_container_width=True, key="start_optimize"):
                    with st.spinner("🤖 AI 正在优化简历，请稍候..."):
                        try:
                            # 取当前的简历原文（可能是编辑后的）
                            current_text = resume_meta.get("text", "")
                            result = optimize_resume(
                                current_text,
                                job_meta.get("text", ""),
                                llm_config=st.session_state.get("llm_config"),
                            )
                            st.session_state["optimize_result"] = {
                                "optimized_resume": result.optimized_resume,
                                "changes_summary": result.changes_summary,
                                "highlights": result.highlights,
                            }
                            st.rerun()
                        except Exception as e:
                            logger.exception("简历优化失败")
                            st.error(f"❌ 优化失败：{e}")
            else:
                # 显示优化结果
                opt_result = st.session_state["optimize_result"]

                st.markdown(f"""
                <div style="background:linear-gradient(135deg,#F0F7F0 0%,#E8F5E9 100%);
                            border:1px solid #C8E6C9;border-radius:12px;padding:16px 20px;margin-bottom:16px;">
                    <div style="font-size:0.9rem;font-weight:700;color:#2E7D32;margin-bottom:6px;">优化亮点</div>
                    <div style="font-size:0.85rem;color:#33691E;line-height:1.6;">
                        {opt_result['highlights']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("""
                <div style="font-size:0.9rem;font-weight:600;color:#2C3E2D;margin-bottom:6px;">具体改动</div>
                """, unsafe_allow_html=True)
                for i, change in enumerate(opt_result["changes_summary"], 1):
                    st.markdown(f"""
                    <div style="display:flex;gap:10px;padding:8px 12px;background:#FAFAFA;
                                border-radius:8px;margin-bottom:4px;font-size:0.85rem;color:#333;">
                        <span style="color:#7CA982;font-weight:700;min-width:20px;">{i}.</span>
                        <span>{change}</span>
                    </div>
                    """, unsafe_allow_html=True)

                st.markdown('<div style="height:0.8rem;"></div>', unsafe_allow_html=True)
                dl_cols = st.columns([3, 1, 1])
                with dl_cols[1]:
                    # 生成优化后的 PDF（复用 PDF 生成逻辑，用优化文本替换模块内容）
                    from reportlab.lib import colors
                    from reportlab.platypus import Paragraph, Spacer, HRFlowable

                    _buf, _doc, _cn = _new_pdf_doc(f"{b.get('name') or 'resume'} - 优化简历")
                    _styles = _make_pdf_styles(_cn)
                    _name_s = _styles["name"]
                    _title_s = _styles["title"]
                    _contact_s = _styles["contact"]
                    _sec_s = _styles["section"]
                    _body_s = _styles["body"]

                    _story = []
                    _append_pdf_header(_story, b, _name_s, _title_s, _contact_s, title_fallback="")

                    # 用优化文本渲染模块内容（保持原模块顺序和结构）
                    _opt_lines = opt_result["optimized_resume"].split("\n")
                    _section_names = ("基本信息","教育经历","学历","专业技能",
                                      "项目经历","工作经历","获奖经历","个人优势",
                                      "自我评价","证书 / 资质","自定义模块")
                    _cur_sec = None
                    _sec_buf = []

                    def _flush_section():
                        if _cur_sec and _sec_buf:
                            _story.append(Paragraph(_cur_sec, _sec_s))
                            _story.append(HRFlowable(width="100%", thickness=0.5,
                                color=colors.HexColor("#E5DFD3"), spaceBefore=0, spaceAfter=6))
                            _text = "<br/>".join(_sec_buf)
                            if _text:
                                _story.append(Paragraph(_text, _body_s))
                            _story.append(Spacer(1, 4))

                    for _line in _opt_lines:
                        _s = _line.strip()
                        if not _s:
                            continue
                        if _s in _section_names:
                            _flush_section()
                            _cur_sec = _s
                            _sec_buf = []
                        elif _s.startswith("•") or _s.startswith("-"):
                            _escaped = _s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
                            _sec_buf.append(_escaped)
                        else:
                            _escaped = _s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
                            _sec_buf.append(_escaped)
                    _flush_section()

                    _doc.build(_story)
                    _pdf_bytes = _buf.getvalue()
                    _buf.close()

                    st.download_button(
                        "📥 下载优化后 PDF",
                        data=_pdf_bytes,
                        file_name=f"optimized_{b.get('name') or 'resume'}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        type="secondary",
                    )
                with dl_cols[2]:
                    if st.button("✕ 关闭", key="close_optimize", use_container_width=True, type="secondary"):
                        for k in ["optimize_result", "optimize_show"]:
                            st.session_state.pop(k, None)
                        st.rerun()

                # 优化后简历预览（与原简历预览格式一致，包含头像）
                with st.expander("📝 查看优化后简历全文", expanded=False):
                    opt_text = opt_result["optimized_resume"]
                    lines = opt_text.split("\n")
                    # 头像头部
                    if b.get("avatar"):
                        avatar_html = (
                            f'<img src="data:image/png;base64,{b["avatar"]}" '
                            f'style="width:78px;height:94px;border-radius:10px;object-fit:cover;'
                            f'flex-shrink:0;display:block;" />'
                        )
                    else:
                        avatar_html = (
                            f'<div style="width:78px;height:94px;border-radius:10px;'
                            f'background:linear-gradient(135deg,#3D5A80cc 0%, #3D5A80 100%);'
                            f'display:flex;align-items:center;justify-content:center;'
                            f'color:white;font-size:28px;font-weight:700;flex-shrink:0;">'
                            f'{b["name"][0] if b["name"] else "N"}</div>'
                        )
                    opt_preview = f'''
                    <div style="padding:20px 0;font-family:PingFang SC,Microsoft YaHei,Arial,sans-serif;">
                        <div style="display:flex;gap:20px;align-items:flex-start;margin-bottom:20px;">
                            {avatar_html}
                            <div style="flex:1;min-width:0;overflow:hidden;">
                                <div style="font-size:22px;font-weight:700;color:#2C3E2D;margin-bottom:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                                    {b.get("name") or "姓名"}
                                </div>
                                <div style="font-size:15px;color:#3D5A80;font-weight:600;margin-bottom:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                                    {b.get("title") or "求职意向"}
                                </div>
                                <div style="display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#555;">
                    '''
                    if b.get("birthday"):
                        opt_preview += f'<div>🎂 {b["birthday"]}</div>'
                    if b.get("phone"):
                        opt_preview += f'<div>📞 {b["phone"]}</div>'
                    if b.get("email"):
                        opt_preview += f'<div>✉️ {b["email"]}</div>'
                    if b.get("address"):
                        opt_preview += f'<div>📍 {b["address"]}</div>'
                    opt_preview += '</div></div></div>'

                    # 模块内容（跳过开头的基本信息，因为已在 HTML 头部显示）
                    _found_first_section = False
                    for line in lines:
                        stripped = line.strip()
                        if not stripped:
                            if not _found_first_section:
                                continue  # 跳过开头的空行
                            opt_preview += '<div style="height:6px;"></div>'
                        elif stripped in ("基本信息", "教育经历", "学历", "专业技能",
                                          "项目经历", "工作经历", "获奖经历", "个人优势",
                                          "自我评价", "证书 / 资质", "自定义模块"):
                            if stripped == "基本信息":
                                continue  # 跳过"基本信息"标题
                            _found_first_section = True
                            opt_preview += f'''
                            <div style="font-size:16px;font-weight:700;color:#2C3E2D;
                                        margin:16px 0 8px;letter-spacing:0.3px;">
                                {stripped}
                            </div>
                            <div style="border-bottom:1.5px dashed #E5DFD3;margin-bottom:8px;"></div>
                            '''
                        elif not _found_first_section:
                            continue  # 跳过第一个 section 之前的所有内容（姓名、求职意向等）
                        elif stripped.startswith("•") or stripped.startswith("-"):
                            opt_preview += f'''
                            <div style="font-size:13.5px;color:#333;line-height:1.9;
                                        padding-left:12px;">{stripped}</div>
                            '''
                        else:
                            opt_preview += f'''
                            <div style="font-size:13.5px;color:#444;line-height:1.8;">
                                {stripped}
                            </div>
                            '''
                    opt_preview += "</div>"
                    full_opt_html = f"""
                    <div style="background:#FFFFFF;border:1px solid #EDE5D8;border-radius:16px;
                                padding:24px 28px;box-shadow:0 2px 10px rgba(0,0,0,0.04);">
                        {opt_preview}
                    </div>
                    """
                    components.html(full_opt_html, height=800, scrolling=True)


# ---------------------------------------------------------------------------
# 分析历史页
# ---------------------------------------------------------------------------
def render_history_page():
    from sqlalchemy import func

    st.markdown("""
    <div class="page-header">
        <div class="page-icon green">📋</div>
        <div>
            <div class="page-title">分析历史</div>
            <div class="page-subtitle">查看过往简历分析记录</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ----- 顶部统计卡 + 清空按钮 -----
    db = SessionLocal()
    try:
        total = db.query(func.count(ResumeAnalysis.id)).scalar() or 0
    finally:
        db.close()

    top_c1, top_c2 = st.columns([4, 1])
    with top_c1:
        st.markdown(f"""
        <div class="stat-card" style="max-width:260px;">
            <div class="stat-label">累计分析</div>
            <div class="stat-value">{total}</div>
            <div class="stat-foot">份简历</div>
        </div>
        """, unsafe_allow_html=True)
    with top_c2:
        if total > 0:
            if st.button("🧹 清空所有历史", key="clear_all_history", use_container_width=True, type="secondary"):
                st.session_state["confirm_clear_history"] = True
                st.rerun()

    # 清空确认对话框
    _render_clear_history_dialog(
        flag_key="confirm_clear_history",
        cancel_key="clear_cancel",
        confirm_key="clear_confirm",
        count=total,
    )

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ----- 筛选条 -----
    fc1, fc2, fc3 = st.columns([2, 1.5, 1.5])
    with fc1:
        keyword = st.text_input("🔍 搜索", placeholder="按文件名 / JD 标题搜索...", label_visibility="collapsed")
    with fc2:
        score_filter = st.selectbox(
            "匹配度",
            ["全部", "高 (≥80)", "中 (60-79)", "低 (<60)"],
            label_visibility="collapsed",
        )
    with fc3:
        sort_by = st.selectbox("排序", ["最新优先", "最旧优先", "分数高 → 低", "分数低 → 高"], label_visibility="collapsed")

    # ----- 列表 -----
    db = SessionLocal()
    try:
        q = db.query(ResumeAnalysis)
        if keyword.strip():
            like = f"%{keyword.strip()}%"
            q = q.filter(
                (ResumeAnalysis.resume_filename.like(like)) |
                (ResumeAnalysis.job_filename.like(like)) |
                (ResumeAnalysis.summary.like(like))
            )
        if score_filter == "高 (≥80)":
            q = q.filter(ResumeAnalysis.fit_score >= 80)
        elif score_filter == "中 (60-79)":
            q = q.filter(ResumeAnalysis.fit_score.between(60, 79))
        elif score_filter == "低 (<60)":
            q = q.filter(ResumeAnalysis.fit_score < 60)

        if "最旧" in sort_by:
            q = q.order_by(ResumeAnalysis.id.asc())
        elif "分数高" in sort_by:
            q = q.order_by(ResumeAnalysis.fit_score.desc())
        elif "分数低" in sort_by:
            q = q.order_by(ResumeAnalysis.fit_score.asc())
        else:
            q = q.order_by(ResumeAnalysis.id.desc())

        records = q.limit(50).all()
    finally:
        db.close()

    if not records:
        st.markdown("""
        <div class="empty-state">
            <div style="font-size:3rem;margin-bottom:0.5rem;">📭</div>
            <div style="color:#5C6B5D;font-weight:600;">暂无分析记录</div>
            <div style="color:#8B9A8C;font-size:0.85rem;margin-top:0.4rem;">完成一次简历分析后，记录会自动保存在这里</div>
        </div>
        """, unsafe_allow_html=True)
        return

    for idx, rec in enumerate(records):
        score_label, badge_class = score_badge_info(rec.fit_score)
        ts = rec.created_at.strftime("%Y-%m-%d %H:%M") if rec.created_at else "-"
        resume_name = rec.resume_filename or "未命名简历"
        job_name = rec.job_filename or "粘贴文本"

        st.markdown(f"""
        <div class="history-card">
            <div class="history-left">
                <div class="history-score-big {badge_class}">{rec.fit_score}</div>
                <div class="history-score-label">{score_label}</div>
            </div>
            <div class="history-mid">
                <div class="history-title">📄 {resume_name}</div>
                <div class="history-meta">
                    <span class="meta-tag">🎯 {job_name}</span>
                    <span class="meta-tag">🕒 {ts}</span>
                </div>
                <div class="history-summary">{(rec.summary or '')[:140]}{'...' if rec.summary and len(rec.summary) > 140 else ''}</div>
            </div>
            <div class="history-right">
                <span class="history-id">#{rec.id}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("查看完整分析", expanded=False):
            t1, t2, t3 = st.tabs(["📝 总结", "✅ 优势", "💡 建议"])
            with t1:
                st.markdown(rec.summary or "_无_")
            with t2:
                if rec.key_strengths:
                    for s in rec.key_strengths:
                        st.markdown(f"- ✅ {s}")
                else:
                    st.caption("无")
            with t3:
                if rec.recommendations:
                    for r in rec.recommendations:
                        st.markdown(f"- 💡 {r}")
                else:
                    st.caption("无")

            btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 4])
            with btn_col1:
                if st.button("🔍 查看", key=f"view_{rec.id}", use_container_width=True):
                    # 从 raw_output 恢复完整分析结果
                    try:
                        result_dict = json.loads(rec.raw_output) if rec.raw_output else {}
                    except Exception:
                        result_dict = {
                            "fit_score": rec.fit_score,
                            "key_strengths": rec.key_strengths or [],
                            "recommendations": rec.recommendations or [],
                            "summary": rec.summary or "",
                            "matched_keywords": [],
                            "missing_keywords": [],
                        }
                    st.session_state["analysis_result"] = result_dict
                    st.session_state["resume_meta"] = {
                        "filename": rec.resume_filename or "未命名简历",
                        "file_size": len(rec.resume_text.encode("utf-8")) if rec.resume_text else 0,
                        "text": rec.resume_text or "",
                    }
                    st.session_state["job_meta"] = {
                        "filename": rec.job_filename or "粘贴文本",
                        "file_size": len(rec.job_text.encode("utf-8")) if rec.job_text else 0,
                        "text": rec.job_text or "",
                    }
                    st.session_state["analysis_time"] = rec.created_at or datetime.now()
                    st.session_state["current_page"] = "result"
                    st.session_state["from_history"] = True
                    st.rerun()
            with btn_col2:
                if st.button("🗑 删除", key=f"del_{rec.id}", use_container_width=True):
                    st.session_state[f"confirm_delete_{rec.id}"] = True
                    st.rerun()

    # 单条删除确认弹窗
    _pending_del = None
    for _k in list(st.session_state.keys()):
        if isinstance(_k, str) and _k.startswith("confirm_delete_") and st.session_state[_k]:
            _pending_del = int(_k.split("_")[-1])
            break
    if _pending_del is not None:
        @st.dialog("确认删除此条记录")
        def _confirm_delete_single_dialog(_rec_id=_pending_del):
            st.warning(f"⚠️ 此操作将永久删除 **#{_rec_id}** 记录，且不可恢复！")
            dlg_c1, dlg_c2 = st.columns(2)
            with dlg_c1:
                if st.button("取消", key=f"del_cancel_{_rec_id}", use_container_width=True):
                    st.session_state[f"confirm_delete_{_rec_id}"] = False
                    st.rerun()
            with dlg_c2:
                if st.button("确认删除", key=f"del_confirm_{_rec_id}", use_container_width=True, type="primary"):
                    db = SessionLocal()
                    try:
                        db.query(ResumeAnalysis).filter(ResumeAnalysis.id == _rec_id).delete()
                        db.commit()
                    finally:
                        db.close()
                    st.session_state[f"confirm_delete_{_rec_id}"] = False
                    st.success("已删除")
                    st.rerun()
        _confirm_delete_single_dialog()


# ---------------------------------------------------------------------------
# 模型设置页
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 模型预设（URL + 默认模型 + 厂商） —— 供"快速预设"芯片使用
# ---------------------------------------------------------------------------
QUICK_PRESETS = [
    ("🤖 OpenAI",       "https://api.openai.com/v1",                       "gpt-4o-mini",                "openai"),
    ("🐋 DeepSeek",     "https://api.deepseek.com",                        "deepseek-chat",              "deepseek"),
    ("🇨🇳 通义千问",    "https://dashscope.aliyuncs.com/compatible-mode",  "qwen-plus",                  "qwen"),
    ("🧡 Claude",       "https://api.anthropic.com",                       "claude-3-5-sonnet-20241022", "anthropic"),
    ("🛠 自定义",       "",                                                 "",                            "custom"),
]


def render_settings_page():
    st.markdown("""
    <div class="page-header">
        <div class="page-icon purple">⚙️</div>
        <div>
            <div class="page-title">模型设置</div>
            <div class="page-subtitle">任意 OpenAI 兼容端点 · 配置自动保存在浏览器，下次打开自动使用</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 当前生效配置
    active = st.session_state.get("llm_config", {})

    # ===== 1. 快速预设芯片 =====
    st.markdown('<div class="settings-section-title">🚀 快速预设</div>', unsafe_allow_html=True)
    st.caption("点击下方芯片可一键填入接口地址 + 默认模型，API Key 仍需手动填写")
    chip_cols = st.columns(5)
    for i, (label, url, model, provider) in enumerate(QUICK_PRESETS):
        with chip_cols[i]:
            if st.button(label, key=f"quick_preset_{i}", use_container_width=True):
                new_cfg = dict(active)
                new_cfg["base_url"] = url
                new_cfg["model"] = model
                new_cfg["provider"] = provider
                st.session_state["llm_config"] = new_cfg
                st.toast(f"已填入预设：{label} / {model or '—'}", icon="✅")
                st.rerun()

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # ===== 2. 基础连接配置 =====
    st.markdown('<div class="settings-section-title">🔌 基础连接配置</div>', unsafe_allow_html=True)

    # 接口地址
    new_base_url = st.text_input(
        "接口地址 (Base URL)",
        value=active.get("base_url", ""),
        placeholder="例如：https://api.deepseek.com",
        help="OpenAI 兼容协议的 API 端点；Anthropic 需填 https://api.anthropic.com",
    )

    # API Key
    new_api_key = st.text_input(
        "API Key",
        value=active.get("api_key", ""),
        type="password",
        placeholder="sk-...",
        help="厂商控制台获取的 API 密钥；仅保存在本地浏览器（localStorage）与本地文件中，不上传任何服务器",
    )

    # 模型名称（手动 + 预设芯片）
    mkey = "_model_input"
    if mkey not in st.session_state:
        st.session_state[mkey] = active.get("model", "")

    new_model = st.text_input(
        "模型名称",
        key=mkey,
        placeholder="例如：qwen-max、deepseek-v3、gpt-4o",
        help="支持任意模型 tag",
    )

    st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)

    # ===== 3. 高级设置（折叠） =====
    with st.expander("⚙️ 高级设置", expanded=False):
        st.caption("一般无需调整；仅在结果不稳定或想控制输出长度时修改")

        new_temp = st.slider(
            "🌡️ Temperature（采样温度）",
            min_value=0.0, max_value=1.0,
            value=float(active.get("temperature", 0.3)),
            step=0.05,
            help="控制输出随机性：0 = 稳定/确定，1 = 创造性/多样。简历匹配建议 0.1–0.3",
        )

        new_max_tokens = st.number_input(
            "📏 Max Tokens（最大输出长度）",
            min_value=100, max_value=32000,
            value=int(active.get("max_tokens", 4000)),
            step=100,
            help="LLM 单次回复的最大 token 数。结构化 JSON 输出建议 ≥ 2000",
        )

        new_top_p = st.slider(
            "🎯 Top P（核采样阈值）",
            min_value=0.0, max_value=1.0,
            value=float(active.get("top_p", 0.95)),
            step=0.05,
            help="仅从累计概率 ≥ top_p 的候选 token 中采样。0.9–0.95 平衡质量与多样性",
        )

    st.markdown("<div style='height:0.4rem'></div>", unsafe_allow_html=True)

    # ===== 4. 操作按钮 =====
    btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 2])
    with btn_col1:
        test_clicked = st.button("🔌 测试连接", type="primary", use_container_width=True)
    with btn_col2:
        apply_clicked = st.button("💾 应用此配置", type="secondary", use_container_width=True)
    with btn_col3:
        if st.button("🔄 重置为默认", use_container_width=True):
            st.session_state.pop("llm_config", None)
            st.session_state.pop(mkey, None)
            clear_config_from_browser()
            st.warning("♻️ 配置已重置为默认值，浏览器中保存的配置已清除。请重新填写模型设置。")

    if test_clicked:
        _test_provider_connection(new_base_url, new_api_key)

    if apply_clicked:
        if not new_base_url.strip():
            st.error("❌ 请填写接口地址")
        elif not new_api_key.strip():
            st.error("❌ 请填写 API Key")
        elif not new_model.strip():
            st.error("❌ 请填写模型名称")
        else:
            cfg = {
                "base_url": new_base_url.strip(),
                "api_key": new_api_key.strip(),
                "model": new_model.strip(),
                "temperature": new_temp,
                "max_tokens": int(new_max_tokens),
                "top_p": new_top_p,
            }
            st.session_state["llm_config"] = cfg
            persist_config_to_browser(cfg)
            st.success(f"✅ 配置已成功应用并保存！\n\n模型：{new_model.strip()}\n接口地址：{new_base_url.strip()}\n\n下次打开将自动使用此配置。")

    # 测试结果
    _render_test_status()

    # ===== 5. 数据持久化 =====
    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
    st.markdown('<div class="settings-section-title">💾 数据持久化</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div class="setting-row">
            <div class="setting-key">数据库 URL</div>
            <div class="setting-val mono">{settings.database_url}</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        from sqlalchemy import func
        db = SessionLocal()
        try:
            cnt = db.query(func.count(ResumeAnalysis.id)).scalar() or 0
            st.markdown(f"""
            <div class="setting-row">
                <div class="setting-key">记录数</div>
                <div class="setting-val">{cnt} 条</div>
            </div>
            """, unsafe_allow_html=True)
        finally:
            db.close()

    dc1, dc2 = st.columns([1, 4])
    with dc1:
        if st.button("🧹 清空所有历史", type="secondary", use_container_width=True):
            st.session_state["confirm_clear_history_settings"] = True
            st.rerun()

    # 清空确认弹窗
    _render_clear_history_dialog(
        flag_key="confirm_clear_history_settings",
        cancel_key="settings_clear_cancel",
        confirm_key="settings_clear_confirm",
    )

    # ===== 6. 关于 =====
    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
    st.markdown('<div class="settings-section-title">ℹ️ 关于系统</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="about-card">
        <div class="about-row"><b>项目</b> 智鉴简历 v2.0</div>
        <div class="about-row"><b>技术栈</b> Streamlit · LangChain · SQLAlchemy 2.0 · Pydantic</div>
        <div class="about-row"><b>支持</b> 任意 OpenAI 兼容端点（OpenAI / DeepSeek / Qwen / 自建等） + Anthropic Claude</div>
        <div class="about-row"><b>特性</b> LLM 结构化输出 · 运行时热切换 · 高级参数可调</div>
    </div>
    """, unsafe_allow_html=True)


def _test_provider_connection(base_url: str, api_key: str):
    """根据 base_url 推断协议，发送最小请求测试连通性"""
    import requests as _req
    base_url = (base_url or "").rstrip("/")
    if not base_url:
        st.session_state["_provider_test"] = {"ok": False, "error": "请先填写接口地址"}
        return

    is_anthropic = "anthropic.com" in base_url
    if is_anthropic:
        url = base_url + "/v1/messages"
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": "claude-3-5-haiku-20241022",
            "max_tokens": 1,
            "messages": [{"role": "user", "content": "hi"}],
        }
    else:
        url = base_url + "/models"
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        payload = None

    try:
        if payload is None:
            r = _req.get(url, headers=headers, timeout=8)
        else:
            r = _req.post(url, headers=headers, json=payload, timeout=8)
        ok = r.status_code in (200, 201)
        models = _extract_models(r) if ok and not is_anthropic else []
        st.session_state["_provider_test"] = {
            "ok": ok,
            "status": r.status_code,
            "models": models,
            "error": None if ok else (r.text[:200] if r.text else "无响应"),
            "anthropic": is_anthropic,
        }
    except Exception as e:
        st.session_state["_provider_test"] = {"ok": False, "error": str(e)}


def _extract_models(response) -> list[str]:
    try:
        data = response.json()
        items = data.get("data", [])
        return [m.get("id") for m in items if m.get("id")]
    except Exception:
        return []


def _render_test_status():
    t = st.session_state.get("_provider_test")
    if not t:
        return
    if t.get("ok"):
        st.success(f"✅ 连接成功 (HTTP {t.get('status')})")
        if t.get("models"):
            st.markdown("**可用模型：**")
            cols_per_row = 5
            models = t["models"]
            for i in range(0, len(models), cols_per_row):
                row = models[i:i + cols_per_row]
                cs = st.columns(len(row))
                for j, m in enumerate(row):
                    cs[j].markdown(
                        f'<div class="model-chip">{m}</div>',
                        unsafe_allow_html=True,
                    )
        elif t.get("anthropic"):
            st.info("💡 Anthropic 连接正常，请手动输入模型名称")
        else:
            st.info("💡 连接正常，未列出具体模型（可直接填入模型名）")
    else:
        st.error(f"❌ 测试失败：{t.get('error') or '未知错误'}")


# ---------------------------------------------------------------------------
# 浏览器持久化：模型配置自动记忆（localStorage 优先 + 本地文件兜底）
# 保存一次即永久生效：下次打开应用自动恢复，除非用户主动修改/重置
# ---------------------------------------------------------------------------
_BROWSER_CFG_KEY = "zhijian_llm_config"
_LOCAL_CFG_FILE = Path.home() / ".zhijian_resume" / "llm_config.json"

# 本地组件桥：web/local_storage_bridge/index.html（纯 JS，零依赖，用于读写浏览器 localStorage）
_local_storage_bridge = components.declare_component(
    "local_storage_bridge",
    path=str(Path(__file__).resolve().parent / "web" / "local_storage_bridge"),
)


def _load_config_from_local_file() -> dict | None:
    try:
        if _LOCAL_CFG_FILE.exists():
            data = json.loads(_LOCAL_CFG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("api_key"):
                return data
    except Exception:
        logger.warning("读取本地模型配置失败", exc_info=True)
    return None


def _save_config_to_local_file(cfg: dict) -> None:
    try:
        _LOCAL_CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
        _LOCAL_CFG_FILE.write_text(
            json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception:
        logger.warning("写入本地模型配置失败", exc_info=True)


def bootstrap_llm_config_from_browser() -> None:
    """应用启动时自动恢复上次保存的模型配置，仅执行一次。"""
    if st.session_state.get("_browser_cfg_loaded"):
        return
    attempt = st.session_state.get("_browser_cfg_attempts", 0) + 1
    st.session_state["_browser_cfg_attempts"] = attempt
    raw = _local_storage_bridge(action="read", key=_BROWSER_CFG_KEY, default=None)
    if raw is None:
        # iframe 尚未执行 JS：重试一次后仍无返回值则直接走文件兜底
        if attempt >= 2:
            st.session_state["_browser_cfg_loaded"] = True
            cfg = _load_config_from_local_file()
            if cfg:
                st.session_state["llm_config"] = cfg
        return
    st.session_state["_browser_cfg_loaded"] = True
    if raw in ("__none__", "__unavailable__"):
        cfg = _load_config_from_local_file()  # 文件兜底
        if cfg:
            st.session_state["llm_config"] = cfg
        return
    try:
        cfg = json.loads(raw)
        if isinstance(cfg, dict) and cfg.get("api_key"):
            st.session_state["llm_config"] = cfg
            _save_config_to_local_file(cfg)
    except Exception:
        logger.warning("解析浏览器模型配置失败", exc_info=True)


def persist_config_to_browser(cfg: dict) -> None:
    """保存模型配置：浏览器 localStorage + 本地文件兜底。"""
    _save_config_to_local_file(cfg)
    _local_storage_bridge(
        action="write", key=_BROWSER_CFG_KEY, value=json.dumps(cfg, ensure_ascii=False)
    )


def clear_config_from_browser() -> None:
    """清除已保存的模型配置。"""
    try:
        if _LOCAL_CFG_FILE.exists():
            _LOCAL_CFG_FILE.unlink()
    except Exception:
        logger.warning("删除本地模型配置失败", exc_info=True)
    _local_storage_bridge(action="clear", key=_BROWSER_CFG_KEY)


# ---------------------------------------------------------------------------
# 路由
# ---------------------------------------------------------------------------
bootstrap_llm_config_from_browser()
_page = st.session_state.get("current_page", "upload")
if _page == "history":
    render_history_page()
elif _page == "settings":
    render_settings_page()
elif _page == "result" or "analysis_result" in st.session_state:
    st.session_state["current_page"] = "result"
    render_result_page()
else:
    st.session_state["current_page"] = "upload"
    render_upload_page()