# 📄 智鉴简历 —— 智能简历分析平台

## 🚀 功能概览

上传**简历**和**目标岗位描述（JD）**，AI 从多维度分析匹配度并提供针对性优化建议：

- ✅ **匹配度评分**（0–100）
- 💪 **匹配优势**与**关键词差距**分析（matched / missing keywords）
- 📝 **可执行的优化建议**（按优先级分类）
- ✨ **一键 AI 优化简历**，支持在线编辑并导出 PDF
- 📋 **分析历史**持久化（SQLAlchemy + SQLite）

---

## 🛠️ 技术栈

- **Python 3.11**
- **Streamlit** —— UI
- **LangChain + Pydantic** —— LLM 链与结构化输出
- **云端 LLM API** —— OpenAI / DeepSeek / Qwen / Anthropic / 任意 OpenAI 兼容端点（应用内"模型设置"页配置，API Key 保存在浏览器 localStorage + 本地文件）
- **PyMuPDF** —— PDF 解析
- **reportlab** —— 简历 PDF 导出
- **SQLAlchemy** —— 分析历史存储

---

## ⚡ 快速开始

1. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
2. 启动应用：
   ```bash
   streamlit run app.py
   ```
3. 在应用内左侧"模型设置"页填入接口地址、API Key 与模型名（或使用快速预设），
   配置保存后下次打开自动恢复。

### 环境变量（可选）

如需通过环境变量提供默认配置，可创建 `.env` 文件，前缀为 `ZJ_`，例如：
`ZJ_DEEPSEEK_API_KEY=sk-...`、`ZJ_OPENAI_BASE_URL=https://api.openai.com/v1`。
未配置时，可在应用内"模型设置"页手动填写。

---

## 📂 项目结构

- `app.py` —— Streamlit 前端与全部交互逻辑
- `chains.py` —— LLM 链、多 provider 工厂、行业检测与 Prompt
- `schemas.py` —— Pydantic 结构化输出 schema
- `database.py` / `models.py` —— SQLAlchemy 引擎与数据表
- `config.py` —— Pydantic Settings 配置管理
- `tests/` —— schema 与 ORM 单元测试
