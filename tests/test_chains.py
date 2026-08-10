"""
测试 schemas —— Pydantic 结构化输出的校验逻辑。
"""
import pytest
from pydantic import ValidationError

from schemas import MatchAnalysis


class TestMatchAnalysis:
    """MatchAnalysis schema 校验测试"""

    def test_valid_data(self):
        """正常数据应通过校验"""
        data = MatchAnalysis(
            fit_score=85,
            key_strengths=["Python 经验丰富", "项目匹配度高", "沟通能力强"],
            recommendations=["建议补充量化成果", "突出团队管理经验"],
            summary="整体匹配度较高，建议针对性地补充量化指标。",
        )
        assert data.fit_score == 85
        assert len(data.key_strengths) == 3
        assert len(data.recommendations) == 2

    def test_fit_score_boundary(self):
        """fit_score 边界值测试"""
        # 边界 0
        assert MatchAnalysis(
            fit_score=0,
            key_strengths=[],
            recommendations=[],
            summary="不匹配",
        ).fit_score == 0

        # 边界 100
        assert MatchAnalysis(
            fit_score=100,
            key_strengths=[],
            recommendations=[],
            summary="完美匹配",
        ).fit_score == 100

    def test_fit_score_out_of_range(self):
        """fit_score 超出 0-100 应抛出 ValidationError"""
        with pytest.raises(ValidationError):
            MatchAnalysis(
                fit_score=150,
                key_strengths=[],
                recommendations=[],
                summary="test",
            )

        with pytest.raises(ValidationError):
            MatchAnalysis(
                fit_score=-1,
                key_strengths=[],
                recommendations=[],
                summary="test",
            )

    def test_model_dump_json(self):
        """model_dump_json 应输出有效 JSON"""
        data = MatchAnalysis(
            fit_score=70,
            key_strengths=["a"],
            recommendations=["b"],
            summary="c",
        )
        json_str = data.model_dump_json(indent=2)
        assert '"fit_score": 70' in json_str
        assert '"key_strengths"' in json_str