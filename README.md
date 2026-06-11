# AI职场办公助手

基于 LangChain 和 DeepSeek 模型的智能办公自动化系统，实现任务自动拆解、办公软件对接、执行效果分析与策略自优化闭环。

## 📋 项目简介

AI职场办公助手是一个面向职场场景的智能办公助手，核心采用 LangChain 进行任务流程编排与 Agent 智能调度，通过 DeepSeek 模型完成代码生成、结构化输出与函数调用，对接 Word、Excel、钉钉等工具实现文档自动生成、数据处理与消息推送。

## ✨ 核心功能

### 1. 自然语言需求解析
- 使用 LLM 将用户的自然语言需求解析为结构化任务
- 支持复杂任务的自动拆解
- 识别任务依赖关系

### 2. 工具集成
- **Word工具**: 创建、编辑、格式化Word文档
- **Excel工具**: 数据读取、写入、计算、分析
- **钉钉工具**: 发送文本、Markdown、卡片消息

### 3. Agent智能调度
- LangChain ReAct Agent
- 任务自动编排和并行执行
- 异常捕获与自动重试

### 4. 质量评估
- 完整性评分 (40%)
- 准确性评分 (35%)
- 时效性评分 (25%)
- 生成详细评估报告

### 5. 自优化闭环
- 任务执行日志记录
- 基于历史数据的 Prompt 优化
- 用户反馈收集与分析

## 🏗️ 项目结构

```
src/
├── agent/                          # 核心模块
│   ├── __init__.py                # 包初始化
│   ├── config.py                  # 配置管理
│   ├── models.py                  # 数据模型定义
│   ├── parser.py                  # 需求解析器
│   ├── agent.py                   # 主Agent
│   ├── orchestrator.py            # 任务编排器
│   ├── evaluator.py               # 质量评估器
│   ├── optimizer.py               # 自优化模块
│   ├── my_llm.py                  # LLM配置
│   ├── env_util.py                # 环境变量工具
│   └── tools/                     # 工具目录
│       ├── __init__.py
│       ├── base_tool.py           # 工具基类
│       ├── word_tool.py           # Word操作工具
│       ├── excel_tool.py          # Excel操作工具
│       └── dingtalk_tool.py       # 钉钉推送工具
├── data/                          # 数据目录
│   ├── logs/                      # 执行日志
│   ├── templates/                 # 文档模板
│   └── storage/                   # 存储（SQLite数据库）
└── main.py                        # 主程序入口
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或
.venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt
# 或使用 uv/pip
uv pip install langchain langchain-openai langchain-deepseek python-docx openpyxl pandas requests pydantic pydantic-settings python-dotenv loguru
```

### 2. 配置环境变量

在项目根目录创建 `.env` 文件：

```env
DEEPSEEK_API_KEY="your_deepseek_api_key"
DEEPSEEK_BASE_URL="https://api.deepseek.com"

# 可选：钉钉配置
DINGTALK_WEBHOOK="your_dingtalk_webhook"
DINGTALK_SECRET="your_dingtalk_secret"
```

### 3. 运行示例

```bash
# 交互式模式
cd src
python main.py

# 运行单个示例
python main.py example "帮我生成一个Word文档"

# 批量执行示例
python main.py batch
```

## 💡 使用示例

### Word文档操作

```python
from agent import OfficeAssistantAgent

agent = OfficeAssistantAgent()

# 创建Word文档
result = agent.invoke("帮我生成一个周报文档，标题是'2025年第1周工作周报'")
```

### Excel数据处理

```python
# 创建Excel表格
result = agent.invoke(
    "创建一个Excel表格，包含姓名、年龄、部门三列，并添加3行数据"
)
```

### 钉钉消息推送

```python
# 发送钉钉消息
result = agent.invoke("发送一条钉钉消息：'今天下午3点开会'")
```

## 🔧 模块说明

### Config - 配置管理
统一管理系统配置，包括API密钥、模型参数、工具配置等。

### Models - 数据模型
使用 Pydantic 定义所有数据模型，确保类型安全：
- `TaskRequest`: 任务请求
- `SubTask`: 子任务
- `TaskResult`: 执行结果
- `QualityScore`: 质量评分
- `PromptVersion`: Prompt版本

### Parser - 需求解析器
将用户的自然语言需求解析为结构化的子任务列表，支持降级处理。

### Agent - 主Agent
协调整个处理流程，包括任务解析、执行、评估和优化。

### Orchestrator - 任务编排器
负责子任务的调度和执行，支持并行处理和依赖管理。

### Evaluator - 质量评估器
从完整性、准确性、时效性三个维度评估任务执行质量。

### Optimizer - 自优化模块
记录执行历史，分析性能，优化Prompt。

### Tools - 工具集
封装办公软件操作，支持重试机制和错误处理。

## 📊 质量评分

系统从三个维度评估任务执行质量：

| 维度 | 权重 | 说明 |
|------|------|------|
| 完整性 | 40% | 子任务完成率 |
| 准确性 | 35% | 输出正确性和错误情况 |
| 时效性 | 25% | 执行时间效率 |

总分范围：0.0 - 1.0，越高越好

## 🔍 自优化机制

系统自动记录每次执行，包括：
- 任务描述和解析结果
- 执行过程和结果
- 质量评分
- 用户反馈

基于历史数据：
- 分析失败案例
- 识别低质量执行
- 生成优化建议
- 更新 Prompt 版本

## 📝 配置说明

在 `config.py` 中可以调整以下参数：

```python
# LLM配置
deepseek_model = "deepseek-v4-pro"    # 模型名称
temperature = 0.5                      # 温度参数
max_tokens = 2000                      # 最大token数

# Agent配置
max_iterations = 10                    # 最大迭代次数
max_retries = 3                        # 最大重试次数
retry_delay = 1.0                      # 重试延迟

# 质量评估权重
completeness_weight = 0.4             # 完整性权重
accuracy_weight = 0.35                # 准确性权重
timeliness_weight = 0.25              # 时效性权重
```

## 🐛 故障排查

### python-docx 未安装
```bash
pip install python-docx
```

### openpyxl 未安装
```bash
pip install openpyxl
```

### 钉钉消息发送失败
- 检查 `.env` 文件中的 `DINGTALK_WEBHOOK` 配置
- 确认网络连接正常

## 📚 扩展开发

### 添加新工具

1. 在 `tools/` 目录创建新工具类，继承 `BaseTool`
2. 实现 `execute` 方法
3. 在 `tools/__init__.py` 中注册工具
4. 在 `agent.py` 中添加工具到工具列表

```python
from .base_tool import BaseTool

class NewTool(BaseTool):
    def execute(self, **kwargs):
        # 实现工具逻辑
        return {"success": True, "result": "..."}
```

## 📄 许可证

MIT License

## 👤 作者

leileiZheng <2897399280@qq.com>

## 🙏 致谢

- [LangChain](https://github.com/langchain-ai/langchain) - 强大的LLM应用开发框架
- [DeepSeek](https://github.com/deepseek-ai) - 高性能大语言模型