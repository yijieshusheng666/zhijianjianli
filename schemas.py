"""
Pydantic 结构化输出 schema —— 用 PydanticOutputParser 强制 LLM 返回 JSON，
再用 Pydantic 校验，杜绝自由文本输出。
面试可讲：Field 约束、description 同时作为 prompt 提示词。
"""
from pydantic import BaseModel, Field


class MatchAnalysis(BaseModel):
    """简历 - 职位匹配分析结果"""

    industry: str = Field(
        default="",
        description="检测到的目标行业领域，如 互联网/IT、金融、制造/硬件 等",
    )
    fit_score: int = Field(
        ge=0,
        le=100,
        description="匹配度评分，0-100 整数，数值越高表示简历与职位越匹配",
    )
    key_strengths: list[str] = Field(
        description="简历与 JD 匹配的关键优势，列出 3-5 条具体优势",
    )
    recommendations: list[str] = Field(
        description="改进简历的具体建议，每条建议可操作、可量化",
    )
    summary: str = Field(
        description="整体分析总结，2-3 句话概括匹配情况和核心建议",
    )
    matched_keywords: list[str] = Field(
        default_factory=list,
        description="简历和 JD 都包含的核心技能关键词，5-8 个，用于评估关键词覆盖率",
    )
    missing_keywords: list[str] = Field(
        default_factory=list,
        description="JD 中出现但简历中缺失的核心关键词，5-8 个，是需要补充的方向",
    )


class ResumeOptimization(BaseModel):
    """简历优化结果"""

    optimized_resume: str = Field(
        description="优化后的完整简历文本，保持原有格式结构，只优化措辞和内容",
    )
    changes_summary: list[str] = Field(
        description="优化清单，列出 5-8 条具体改动及其原因",
    )
    highlights: str = Field(
        description="优化亮点总结，2-3 句话概括优化方向",
    )