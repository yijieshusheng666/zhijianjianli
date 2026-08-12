"""
RAG 语义检索模块 —— 历史简历语义搜索。
面试可讲：
- HuggingFaceEmbeddings 本地 embedding，无需 API Key
- FAISS 向量索引，L2 距离做相似度排序
- 懒加载 + 模块级缓存，避免重复下载模型 / 重建索引
- 构建索引时拼接简历 + JD + 匹配度，让查询更精准
"""
import logging

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

_embedding_model = None
_vector_store = None
_index_record_count = 0


def _get_embeddings() -> HuggingFaceEmbeddings:
    """懒加载 embedding 模型（模块级单例）。"""
    global _embedding_model
    if _embedding_model is None:
        logger.info("首次加载 embedding 模型：%s（约 420MB，仅下载一次）", EMBEDDING_MODEL)
        _embedding_model = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        logger.info("embedding 模型加载完成")
    return _embedding_model


def build_index(records: list[dict]) -> None:
    """
    从历史分析记录构建 FAISS 向量索引。

    每条记录将「简历文件名 + JD 文件名 + 匹配度 + 简历摘要」拼接为检索文本，
    让语义搜索能同时匹配文件名、岗位方向和内容。

    Args:
        records: 字典列表，每个包含 id, resume_text, job_text, resume_filename,
                 job_filename, fit_score
    """
    global _vector_store, _index_record_count

    if not records:
        _vector_store = None
        _index_record_count = 0
        return

    embeddings = _get_embeddings()
    documents = []

    for rec in records:
        # 拼接检索文本：文件名 + 岗位名 + 简历内容摘要，多维度覆盖
        content_parts = [
            f"简历文件：{rec.get('resume_filename', '')}",
            f"目标岗位：{rec.get('job_filename', '')}",
            f"匹配度：{rec.get('fit_score', 0)}分",
        ]
        # 简历前 600 字作为内容摘要
        resume_text = (rec.get("resume_text") or "")[:600]
        if resume_text:
            content_parts.append(f"简历内容：{resume_text}")
        # JD 前 400 字
        job_text = (rec.get("job_text") or "")[:400]
        if job_text:
            content_parts.append(f"岗位描述：{job_text}")

        content = "\n".join(content_parts)
        doc = Document(
            page_content=content,
            metadata={
                "id": rec["id"],
                "resume_filename": rec.get("resume_filename", ""),
                "job_filename": rec.get("job_filename", ""),
                "fit_score": rec.get("fit_score", 0),
            },
        )
        documents.append(doc)

    _vector_store = FAISS.from_documents(documents, embeddings)
    _index_record_count = len(records)
    logger.info("FAISS 索引构建完成，共 %d 条记录", len(documents))


def search(query: str, k: int = 10) -> list[dict]:
    """
    语义搜索历史分析记录。

    Args:
        query: 自然语言查询，如 "之前分析的 AI 岗位简历"
        k: 返回结果数量

    Returns:
        匹配的记录列表，每个包含 id, resume_filename, job_filename, fit_score, score
        score 为 L2 距离（越小越相似），已归一化到 0-1 区间便于展示
    """
    if _vector_store is None:
        return []

    docs_with_scores = _vector_store.similarity_search_with_score(query, k=k)
    # 归一化 score：L2 距离越大越不相似，取倒数做相似度
    results = []
    for doc, score in docs_with_scores:
        # L2 距离转相似度：1/(1+score)，映射到 (0, 1]
        similarity = 1.0 / (1.0 + score)
        results.append({
            "id": doc.metadata["id"],
            "resume_filename": doc.metadata.get("resume_filename", ""),
            "job_filename": doc.metadata.get("job_filename", ""),
            "fit_score": doc.metadata.get("fit_score", 0),
            "score": round(similarity, 4),
        })
    return results


def is_ready() -> bool:
    return _vector_store is not None


def needs_rebuild(record_count: int) -> bool:
    return _index_record_count != record_count