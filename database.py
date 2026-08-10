"""
SQLAlchemy 数据库引擎 + session 管理。
面试可讲：ORM 抽象层，换 PostgreSQL 只改一个连接字符串。
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from config import settings

engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {},
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """所有 ORM 模型的基类"""
    pass


def init_db() -> None:
    """创建所有表（幂等，已存在的表不会重复创建）"""
    Base.metadata.create_all(bind=engine)