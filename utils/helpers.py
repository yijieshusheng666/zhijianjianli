"""
智鉴简历 - 通用工具函数。
从 app.py 抽离，独立维护。
"""
import re
import fitz  # PyMuPDF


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