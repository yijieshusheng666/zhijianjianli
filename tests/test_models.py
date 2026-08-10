"""
测试 models —— SQLAlchemy 数据模型和数据库操作。
"""
import pytest

from database import init_db, Base, engine, SessionLocal
from models import ResumeAnalysis


@pytest.fixture(autouse=True)
def setup_db():
    """每个测试前初始化数据库，测试后清理"""
    init_db()
    yield
    # 清理测试数据
    Base.metadata.drop_all(bind=engine)


class TestResumeAnalysis:
    """ResumeAnalysis 模型测试"""

    def test_create_and_query(self):
        """创建记录并查询"""
        db = SessionLocal()
        try:
            analysis = ResumeAnalysis(
                resume_filename="test_resume.pdf",
                job_filename="test_jd.pdf",
                resume_text="Python developer with 5 years experience",
                job_text="Looking for senior Python developer",
                fit_score=85,
                key_strengths=["Python", "5年经验"],
                recommendations=["补充项目细节"],
                summary="良好匹配",
            )
            db.add(analysis)
            db.commit()
            db.refresh(analysis)

            assert analysis.id is not None
            assert analysis.fit_score == 85
            assert analysis.key_strengths == ["Python", "5年经验"]
            assert analysis.created_at is not None
        finally:
            db.close()

    def test_query_order(self):
        """按 id 倒序查询（autoincrement 保证插入顺序）"""
        db = SessionLocal()
        try:
            for i in range(3):
                db.add(ResumeAnalysis(
                    resume_filename=f"resume_{i}.pdf",
                    job_filename="jd.pdf",
                    resume_text="text",
                    job_text="text",
                    fit_score=80 + i,
                    key_strengths=[],
                    recommendations=[],
                    summary="test",
                ))
            db.commit()

            records = (
                db.query(ResumeAnalysis)
                .order_by(ResumeAnalysis.id.desc())
                .all()
            )
            assert len(records) == 3
            # 最新插入的 id 最大，排在最前面
            assert records[0].fit_score == 82
        finally:
            db.close()

    def test_json_column_roundtrip(self):
        """JSON 列存入 list 后读取应保持一致"""
        db = SessionLocal()
        try:
            strengths = ["Python", "Docker", "Team Leadership"]
            analysis = ResumeAnalysis(
                resume_filename="test.pdf",
                job_filename="test.pdf",
                resume_text="text",
                job_text="text",
                fit_score=90,
                key_strengths=strengths,
                recommendations=[],
                summary="test",
            )
            db.add(analysis)
            db.commit()
            db.refresh(analysis)

            assert analysis.key_strengths == strengths
        finally:
            db.close()