"""
LangChain 链定义 —— 项目的核心 AI 逻辑层。
面试可讲：
- ChatPromptTemplate 做多角色 prompt 分离（系统指令 / 用户简历 / JD 上下文）
- PydanticOutputParser 做结构化输出，LLM 返回 JSON 再用 Pydantic 校验
- RunnableSequence（| 运算符）链式调用，prompt → llm → parser，每一步可单独调试
- 工厂模式支持多 provider 切换（OpenAI / DeepSeek / Qwen / Claude / 自定义）
"""
import logging

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.language_models import BaseChatModel

from config import settings
from schemas import MatchAnalysis, ResumeOptimization

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# LLM 工厂 —— 多 provider 统一接口
# ---------------------------------------------------------------------------
def _resolve_provider(config: dict) -> str:
    """解析 provider：config 显式指定；留空时按 base_url 自动识别。"""
    provider = (config.get("provider") or "").lower().strip()
    if not provider:
        base_url = (config.get("base_url") or "").strip()
        provider = "anthropic" if "anthropic.com" in base_url else "openai"
    return provider


def create_llm_from_config(config: dict) -> BaseChatModel:
    """
    根据 config 字典创建 LLM 实例。
    config 结构: {
        "provider": str (可选, 留空时按 base_url 自动识别),
        "base_url": str,
        "model": str,
        "api_key": str,
        "temperature": float,
        "max_tokens": int,
        "top_p": float,
    }
    """
    base_url = (config.get("base_url") or "").strip()
    provider = _resolve_provider(config)
    logger.info("创建 LLM：provider=%s, model=%s, base_url=%s", provider, config.get("model"), base_url)

    model = config.get("model") or _default_model_for(provider)
    temperature = config.get("temperature", 0.3)
    max_tokens = config.get("max_tokens", 4000)
    top_p = config.get("top_p", 0.95)
    api_key = config.get("api_key") or _default_api_key_for(provider)

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
        )

    # openai / deepseek / qwen / custom：均走 OpenAI 兼容
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        api_key=api_key or "EMPTY",
        base_url=base_url or _default_base_url_for(provider),
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        top_p=top_p,
    )


def _default_model_for(provider: str) -> str:
    return {
        "openai":    settings.openai_model,
        "deepseek":  settings.deepseek_model,
        "qwen":      settings.qwen_model,
        "anthropic": settings.anthropic_model,
        "custom":    settings.custom_model or "gpt-3.5-turbo",
    }.get(provider, "gpt-3.5-turbo")


def _default_base_url_for(provider: str) -> str:
    return {
        "openai":    settings.openai_base_url,
        "deepseek":  "https://api.deepseek.com",
        "qwen":      "https://dashscope.aliyuncs.com/compatible-mode",
        "anthropic": "https://api.anthropic.com",
        "custom":    settings.custom_base_url,
    }.get(provider, "")


def _default_api_key_for(provider: str) -> str:
    return {
        "openai":    settings.openai_api_key,
        "deepseek":  settings.deepseek_api_key,
        "qwen":      settings.qwen_api_key,
        "anthropic": settings.anthropic_api_key,
        "custom":    settings.custom_api_key,
    }.get(provider, "")


# ---------------------------------------------------------------------------
# 行业检测 —— 根据 JD 关键词自动识别目标行业
# ---------------------------------------------------------------------------

# 行业关键词映射（用于自动检测）
_INDUSTRY_KEYWORDS: dict[str, list[str]] = {
    "互联网/IT": [
        "前端", "后端", "全栈", "算法", "AI", "机器学习", "深度学习", "NLP", "CV",
        "Python", "Java", "Go", "Rust", "TypeScript", "React", "Vue", "Angular",
        "Node", "Spring", "微服务", "分布式", "Kubernetes", "Docker", "DevOps",
        "大数据", "Hadoop", "Spark", "Flink", "数据仓库", "数据湖",
        "产品经理", "用户体验", "UI", "UX", "敏捷", "Scrum", "SRE", "运维",
        "后端开发", "前端开发", "测试开发", "移动端", "iOS", "Android",
        "API", "RESTful", "GraphQL", "gRPC", "CI/CD", "Terraform",
    ],
    "金融": [
        "风控", "量化", "交易", "投行", "证券", "基金", "保险", "银行", "信贷",
        "支付", "合规", "反洗钱", "KYC", "金融科技", "FINTECH", "区块链",
        "CFA", "FRM", "CPA", "估值", "尽调", "并购", "资管", "理财",
        "贷款", "存款", "利率", "汇率", "衍生品", "期货", "期权",
    ],
    "制造/硬件": [
        "嵌入式", "PLC", "自动化", "机械", "电子", "硬件", "芯片", "半导体",
        "IoT", "物联网", "供应链", "生产", "质量", "工艺",
        "PCB", "FPGA", "ARM", "单片机", "传感器", "机器人", "工业",
    ],
    "医疗/健康": [
        "临床", "医药", "医疗", "生物", "基因", "诊断", "医院", "患者",
        "药物", "医疗器械", "FDA", "GMP", "临床试验", "药理", "病理",
        "影像", "检验", "护理", "健康", "体检",
    ],
    "教育": [
        "教学", "课程", "教研", "培训", "教育", "学生", "教师",
        "在线教育", "MOOC", "K12", "考研", "留学", "雅思", "托福",
    ],
    "消费品/零售": [
        "电商", "零售", "品牌", "营销", "供应链", "物流", "消费者",
        "快消", "门店", "直播", "私域", "GMV", "转化率", "复购",
    ],
    "咨询": [
        "咨询", "战略", "管理", "麦肯锡", "BCG", "贝恩", "德勤", "安永",
        "毕马威", "四大", "MBB", "行业研究", "商业分析",
    ],
}


def detect_industry(text: str) -> str:
    """
    从 JD 文本中检测目标行业，用于调整分析侧重点。

    采用关键词频次匹配：统计各行业关键词在文本中的出现次数，
    返回命中次数最多的行业；无匹配时返回 "通用"。

    Args:
        text: JD 文本（或任何职位描述文本）

    Returns:
        行业名称字符串，如 "互联网/IT"、"金融"、"通用" 等
    """
    if not text or len(text.strip()) < 20:
        return "通用"

    text_lower = text.lower()
    scores: dict[str, int] = {}
    for industry, keywords in _INDUSTRY_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw.lower() in text_lower)
        if count > 0:
            scores[industry] = count

    if not scores:
        return "通用"
    return max(scores, key=scores.get)


# 行业分析侧重说明 —— 注入到 prompt 中，引导 LLM 关注行业特定维度
INDUSTRY_CONTEXT: dict[str, str] = {
    "互联网/IT": (
        "【行业背景】目标岗位属于互联网/IT 行业。"
        "重点关注：技术栈匹配度、系统设计能力、开源贡献、项目复杂度（QPS/DAU 等量化指标）。"
        "互联网行业对技术深度和广度要求高，实际项目经验比学历更重要。"
    ),
    "金融": (
        "【行业背景】目标岗位属于金融行业。"
        "重点关注：量化分析能力、金融产品知识、合规意识、风险管理经验。"
        "金融行业对学历背景和资格证书（CFA/FRM/CPA）有较高要求，稳定性也是加分项。"
    ),
    "制造/硬件": (
        "【行业背景】目标岗位属于制造/硬件行业。"
        "重点关注：嵌入式/硬件开发经验、工业协议熟悉度、量产经验、供应链管理能力。"
        "该行业重视工程实践能力和项目落地经验，对学历要求相对灵活。"
    ),
    "医疗/健康": (
        "【行业背景】目标岗位属于医疗/健康行业。"
        "重点关注：行业法规熟悉度、临床/实验经验、数据合规意识、专业资质认证。"
        "医疗行业对专业背景和合规要求严格，跨行业转行难度较大。"
    ),
    "教育": (
        "【行业背景】目标岗位属于教育行业。"
        "重点关注：教学/教研经验、课程设计能力、教育技术应用、学生成果数据。"
        "教育行业重视教学成果的量化展示和持续学习能力。"
    ),
    "消费品/零售": (
        "【行业背景】目标岗位属于消费品/零售行业。"
        "重点关注：电商运营经验、品牌营销能力、数据分析能力、供应链管理。"
        "该行业节奏快，结果导向，重视数据驱动决策和 ROI 意识。"
    ),
    "咨询": (
        "【行业背景】目标岗位属于咨询行业。"
        "重点关注：逻辑分析能力、报告撰写能力、行业研究方法论、沟通表达能力。"
        "咨询行业对学历背景和逻辑思维要求极高，名校和名企背景是重要加分项。"
    ),
    "通用": "",
}


# ---------------------------------------------------------------------------
# Prompt 模板 —— 系统指令与用户数据分离，不是拼字符串
# ---------------------------------------------------------------------------

SYSTEM_TEMPLATE = """你是一位资深的职业顾问和简历分析专家，拥有 10 年 HR 和猎头经验。

你的任务是对比简历内容和职位描述，给出专业的匹配分析报告。

{industry_context}

## 分析维度
1. 技能匹配度：硬技能（编程语言、工具、框架）和软技能的重叠程度
2. 经验匹配度：工作年限、项目经验、行业背景与 JD 要求的匹配
3. 教育背景：学历、专业与职位要求的匹配
4. 量化成果：简历中是否有可量化的业绩数据

## 评分标准
- 90-100：高度匹配，可直接推荐面试
- 75-89：匹配度良好，部分细节可优化
- 60-74：基本匹配，需要针对性地补充经验
- 40-59：匹配度较低，建议大幅修改简历
- 0-39：严重不匹配，建议重新定位求职方向

## 关键词差距分析
- matched_keywords：列出 5-8 个简历和 JD 都包含的核心技能关键词
- missing_keywords：列出 5-8 个 JD 中出现但简历里没有的核心关键词（来自 JD 中明确要求但简历未覆盖的）

## Few-shot 示例（参考以下分析深度和风格）

### 示例
简历摘要：3年 Python 后端开发，熟悉 Django/Flask，有 MySQL/Redis 经验，参与过电商项目，日活 50 万。
JD 要求：5年 Java 开发，Spring Boot/Spring Cloud 微服务架构，Kafka/RabbitMQ 消息队列，有高并发系统经验。

分析结果：
- industry: "互联网/IT"
- fit_score: 62
- key_strengths: ["后端开发经验基础扎实，Python 生态掌握熟练，3年开发经验可独立承担模块开发", "有数据库设计和使用经验（MySQL/Redis），具备基础的数据存储和缓存优化能力", "有电商业务领域经验，理解交易系统核心流程，对业务逻辑有较好把握", "有高日活系统（50万DAU）的实战经验，具备一定的性能优化意识"]
- recommendations: ["建议补充 Java 及 Spring 生态的学习和项目实践，这是 JD 的核心技术栈要求", "简历中缺少微服务架构相关经验，建议通过个人项目或公司内部转岗补充 Spring Cloud 实践", "未体现消息队列使用经验，Kafka/RabbitMQ 是分布式系统的关键组件，建议重点学习", "可将 50万 DAU 的电商经验进一步量化，补充 QPS、响应时间等具体性能指标", "建议在简历中突出分布式系统设计思想，强调编程范式迁移能力而非局限于具体语言"]
- summary: "候选人在后端开发领域有 3 年 Python 经验，具备电商业务理解和数据库实战能力，但 JD 要求的 Java 技术栈和微服务架构经验是明显的技术短板。建议快速补充 Java/Spring Boot 核心能力，同时将 Python 项目中的分布式设计思想提炼为可迁移经验，综合匹配度约 62%，通过针对性优化可提升至 75% 以上。"
- matched_keywords: ["后端开发", "数据库", "MySQL", "Redis", "项目经验", "电商", "高并发"]
- missing_keywords: ["Java", "Spring Boot", "Spring Cloud", "微服务", "Kafka", "RabbitMQ", "分布式系统"]

{format_instructions}

重要：只返回 JSON，不要包含任何 markdown 代码块标记、解释文字或额外输出。"""

HUMAN_TEMPLATE = """## 简历内容
{resume_text}

## 职位描述
{job_text}"""


# ---------------------------------------------------------------------------
# 链定义
# ---------------------------------------------------------------------------

def create_match_chain(llm_config: dict | None = None, industry_context: str = ""):
    """
    创建简历匹配分析链。

    链结构：ChatPromptTemplate → Chat* → PydanticOutputParser
    每一步职责清晰，可独立替换或测试。

    Args:
        llm_config: 可选，传入 {"provider", "model", "base_url", "api_key"} 覆盖默认。
                    传 None 时使用 settings 中的全局配置。
        industry_context: 行业分析侧重说明，由 detect_industry() 生成后注入 prompt。
    """
    parser = PydanticOutputParser(pydantic_object=MatchAnalysis)

    llm = create_llm_from_config(llm_config or {})

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_TEMPLATE),
        ("human", HUMAN_TEMPLATE),
    ])
    # 将 format_instructions 和 industry_context 注入为 partial variable
    prompt = prompt.partial(
        format_instructions=parser.get_format_instructions(),
        industry_context=industry_context,
    )

    chain = prompt | llm | parser
    return chain


def analyze_resume(
    resume_text: str,
    job_text: str,
    llm_config: dict | None = None,
) -> MatchAnalysis:
    """
    执行简历匹配分析，返回结构化结果。

    自动检测 JD 所属行业，注入行业分析侧重说明，提升分析精准度。

    Args:
        resume_text: 简历全文
        job_text: 职位描述全文
        llm_config: 可选 LLM 配置 dict，覆盖默认

    Returns:
        MatchAnalysis: 包含 industry、fit_score、key_strengths、recommendations、summary

    Raises:
        Exception: LLM 调用失败或输出解析失败时抛出
    """
    # 行业检测
    industry = detect_industry(job_text)
    industry_ctx = INDUSTRY_CONTEXT.get(industry, "")

    chain = create_match_chain(llm_config=llm_config, industry_context=industry_ctx)
    cfg = llm_config or {}
    provider = _resolve_provider(cfg)
    used_model = cfg.get("model") or _default_model_for(provider)
    logger.info(
        "开始简历匹配分析，行业: %s, provider: %s, model: %s，温度: %s，简历长度: %d, JD 长度: %d",
        industry, provider, used_model, cfg.get("temperature", 0.3),
        len(resume_text), len(job_text),
    )

    try:
        result = chain.invoke({
            "resume_text": resume_text,
            "job_text": job_text,
        })
        # 将检测到的行业写入结果（LLM 可能也返回了行业，以程序检测为准）
        result.industry = industry
        logger.info("分析完成，行业: %s, 匹配度: %d%%", industry, result.fit_score)
        return result
    except Exception:
        logger.exception("简历分析失败")
        raise


# ---------------------------------------------------------------------------
# 简历优化 Prompt 和链
# ---------------------------------------------------------------------------

OPTIMIZE_SYSTEM_TEMPLATE = """你是一位拥有 10 年经验的资深简历优化顾问和职业规划师。

你的任务是对用户提供的简历进行深度优化，使其更具竞争力。

{industry_context}

## 优化原则

1. **量化成果**：将模糊描述转为可量化的业绩（如"提升了效率"→"通过流程优化将处理效率提升 40%"）
2. **强化动词**：使用强有力的行为动词开头（主导、设计、实施、优化、推动、搭建、重构等）
3. **关键词优化**：结合职位描述中的关键词，自然地融入简历中，提升 ATS 筛选通过率
4. **STAR 法则**：用情境-任务-行动-结果的结构重写项目经历
5. **精简冗余**：删除空洞的形容词和无效信息，保持简洁有力
6. **格式保持**：保持原简历的段落结构和排版风格，只优化内容措辞
7. **行业用语**：使用目标行业的标准术语和表达方式，避免跨行业的生硬翻译

{format_instructions}

重要：只返回 JSON，不要包含任何 markdown 代码块标记、解释文字或额外输出。"""

OPTIMIZE_HUMAN_TEMPLATE = """## 简历原文
{resume_text}

## 职位描述（参考）
{job_text}"""


def create_optimize_chain(llm_config: dict | None = None, industry_context: str = ""):
    """创建简历优化链"""
    parser = PydanticOutputParser(pydantic_object=ResumeOptimization)
    llm = create_llm_from_config(llm_config or {})

    prompt = ChatPromptTemplate.from_messages([
        ("system", OPTIMIZE_SYSTEM_TEMPLATE),
        ("human", OPTIMIZE_HUMAN_TEMPLATE),
    ])
    # 预填充 format_instructions 和 industry_context，避免 invoke 时缺少变量
    prompt = prompt.partial(
        format_instructions=parser.get_format_instructions(),
        industry_context=industry_context,
    )

    return prompt | llm | parser


def optimize_resume(
    resume_text: str,
    job_text: str,
    llm_config: dict | None = None,
) -> ResumeOptimization:
    """
    执行简历优化，返回优化后的简历和改动清单。

    自动检测 JD 所属行业，注入行业优化侧重说明，提升优化针对性。

    Args:
        resume_text: 简历全文
        job_text: 职位描述全文（作为优化参考）
        llm_config: 可选 LLM 配置 dict

    Returns:
        ResumeOptimization: 包含 optimized_resume、changes_summary、highlights
    """
    industry = detect_industry(job_text)
    industry_ctx = INDUSTRY_CONTEXT.get(industry, "")

    chain = create_optimize_chain(llm_config=llm_config, industry_context=industry_ctx)
    cfg = llm_config or {}
    provider = _resolve_provider(cfg)
    used_model = cfg.get("model") or _default_model_for(provider)
    logger.info(
        "开始简历优化，行业: %s, provider: %s, model: %s，简历长度: %d, JD 长度: %d",
        industry, provider, used_model, len(resume_text), len(job_text),
    )

    try:
        result = chain.invoke({
            "resume_text": resume_text,
            "job_text": job_text,
        })
        logger.info("简历优化完成，改动条目数: %d", len(result.changes_summary))
        return result
    except Exception:
        logger.exception("简历优化失败")
        raise