"""
智鉴简历 - 自定义 CSS 样式。
从 app.py 抽离，独立维护 UI 外观。
"""
import streamlit as st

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


def inject_css() -> None:
    """将自定义 CSS 注入 Streamlit 页面。"""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)