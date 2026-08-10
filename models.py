"""
SQLAlchemy 数据表定义 —— ResumeAnalysis。
面试可讲：JSON 列存 list、Text 存长文本、server_default 自动时间戳。
"""
import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, JSON

from database import Base


class ResumeAnalysis(Base):
    __tablename__ = "resume_analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    resume_filename = Column(String(255), nullable=True, comment="简历文件名")
    job_filename = Column(String(255), nullable=True, comment="JD 文件名")
    resume_text = Column(Text, nullable=False, comment="简历全文")
    job_text = Column(Text, nullable=False, comment="JD 全文")
    fit_score = Column(Integer, nullable=True, comment="匹配度 0-100")
    key_strengths = Column(JSON, nullable=True, comment="匹配优势列表")
    recommendations = Column(JSON, nullable=True, comment="改进建议列表")
    summary = Column(Text, nullable=True, comment="分析总结")
    raw_output = Column(Text, nullable=True, comment="LLM 原始输出（调试用）")
    created_at = Column(DateTime, default=datetime.datetime.now, comment="创建时间")