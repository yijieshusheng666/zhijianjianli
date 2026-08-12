"""
智鉴简历 - PDF 简历导出工具。
从 app.py 抽离，独立维护 reportlab 排版逻辑。
"""
from io import BytesIO
from base64 import b64decode

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle, Image,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont


def _build_contact_line_pdf(b):
    """拼接联系方式行（PDF 友好，避免 emoji 编码问题）"""
    fields = ["birthday", "phone", "email", "address"]
    labels = ["生日", "电话", "邮箱", "地址"]
    parts = [f"{labels[i]}: {b[f]}" for i, f in enumerate(fields) if b.get(f)]
    return "&nbsp;&nbsp;|&nbsp;&nbsp;".join(parts) if parts else ""


def _format_desc_pdf(text):
    """描述文本转 Paragraph 安全格式（保留换行）"""
    if not text:
        return ""
    lines = [ln.strip() for ln in str(text).split("\n") if ln.strip()]
    return "<br/>".join(ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") for ln in lines)


def _register_cn_font() -> str:
    """注册中文 PDF 字体（STSong-Light），失败时回退 Helvetica。"""
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        return "STSong-Light"
    except Exception:
        return "Helvetica"


def _new_pdf_doc(title: str):
    """创建 A4 PDF 文档，返回 (buffer, doc, 中文字体名)。"""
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