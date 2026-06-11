# 办公软件工具模块

本模块提供了与办公软件交互的工具，包括Word、Excel和钉钉消息推送。

## 工具列表

### 1. WordTool (Word文档操作工具)

支持的功能：
- 创建新文档
- 写入内容
- 添加标题
- 插入表格
- 追加内容
- 读取文档
- 保存文档
- 格式化

#### 使用示例

```python
from agent.tools.word_tool import WordTool

# 创建工具实例
word_tool = WordTool()

# 创建文档
result = word_tool.execute(
    action="create",
    filename="周报.docx",
    title="2025年第1周工作周报",
    author="张三",
    company="ABC公司"
)

# 写入内容
result = word_tool.execute(
    action="write",
    content="本周工作总结：\n1. 完成了项目需求分析\n2. 参与了技术评审会议"
)

# 添加标题
result = word_tool.execute(
    action="add_heading",
    title="下周计划",
    heading_level=2
)

# 插入表格
result = word_tool.execute(
    action="insert_table",
    rows=3,
    cols=3,
    headers=["任务", "负责人", "截止日期"]
)

# 读取文档
result = word_tool.execute(action="read")
print(result['result']['content'])
```

### 2. ExcelTool (Excel数据处理工具)

支持的功能：
- 创建工作簿
- 写入数据
- 添加数据行
- 读取数据
- 数据分析（摘要、统计）
- 排序
- 筛选
- 合并单元格
- 冻结窗格
- 计算公式

#### 使用示例

```python
from agent.tools.excel_tool import ExcelTool

# 创建工具实例
excel_tool = ExcelTool()

# 创建工作簿
result = excel_tool.execute(
    action="create",
    filename="员工信息表.xlsx",
    sheet_name="员工数据",
    headers=["姓名", "部门", "年龄", "薪资"]
)

# 写入数据
result = excel_tool.execute(
    action="write",
    data=[
        ["张三", "技术部", 25, 8000],
        ["李四", "市场部", 30, 9000]
    ]
)

# 添加更多数据
result = excel_tool.execute(
    action="add_rows",
    rows=[
        ["王五", "人事部", 28, 7500],
        ["赵六", "财务部", 35, 10000]
    ]
)

# 数据分析
result = excel_tool.execute(
    action="analyze",
    analysis_type="summary"
)

# 排序数据
result = excel_tool.execute(
    action="sort",
    sort_key="B",  # 按部门列排序
    sort_order="asc"  # 升序
)

# 读取数据
result = excel_tool.execute(action="read")
```

### 3. DingTalkTool (钉钉消息推送工具)

支持的功能：
- 文本消息
- Markdown消息
- ActionCard消息
- LinkCard消息
- FeedCard消息
- 批量发送

#### 使用示例

```python
from agent.tools.dingtalk_tool import DingTalkTool

# 创建工具实例
dingtalk_tool = DingTalkTool()

# 发送文本消息
result = dingtalk_tool.execute(
    message_type="text",
    content="📢 提醒：下午3点有部门会议",
    at_mobiles=["13800138000"],
    is_at_all=False
)

# 发送Markdown消息
result = dingtalk_tool.execute(
    message_type="markdown",
    title="📋 周报提醒",
    content="""
## 📋 本周工作总结

### 已完成
- ✅ 需求分析文档
- ✅ 技术评审会议

### 下周计划
- 📅 开始项目实施
    """
)

# 发送ActionCard消息
result = dingtalk_tool.execute(
    message_type="action_card",
    title="🚀 任务通知",
    content="新任务已分配给您",
    single_title="查看任务",
    single_url="https://example.com/task/123"
)

# 发送LinkCard消息
result = dingtalk_tool.execute(
    message_type="link_card",
    title="🔗 重要链接",
    text="点击查看项目文档",
    message_url="https://example.com/docs",
    pic_url="https://example.com/logo.png"
)

# 批量发送消息
messages = [
    {
        "message_type": "text",
        "content": "消息1"
    },
    {
        "message_type": "markdown",
        "title": "消息2",
        "content": "内容"
    }
]
result = dingtalk_tool.batch_send_messages(messages)
```

## 错误处理和重试机制

本模块提供了完善的错误处理机制：

### ToolErrorHandler

```python
from agent.utils.error_handler import ToolErrorHandler, with_retry

# 创建错误处理器
error_handler = ToolErrorHandler()

# 使用重试装饰器
@with_retry(error_handler, max_retries=5)
def safe_operation():
    tool = ExcelTool()
    return tool.execute(action="create", filename="test.xlsx")
```

### 功能特性：
- 自动重试：在遇到可重试的错误时自动重试
- 指数退避：重试间隔时间逐渐增加
- 熔断器：防止连续失败导致的雪崩
- 错误统计：记录和分析错误信息
- 日志记录：详细记录执行过程

## 配置说明

### 环境变量配置（.env文件）

```env
# DeepSeek API配置
DEEPSEEK_API_KEY=your_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# 钉钉配置
DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=your_secret

# 工具配置
MAX_RETRIES=3
RETRY_DELAY=1.0
```

## 依赖安装

```bash
# Word操作
pip install python-docx

# Excel操作
pip install openpyxl pandas

# HTTP请求
pip install requests

# 配置管理
pip install pydantic python-dotenv
```

## 测试工具

运行测试脚本验证工具功能：

```bash
python src/agent/tools/test_tools.py
```

## 使用示例

查看完整的使用示例：

```python
python src/agent/tools/usage_examples.py
```

## 注意事项

1. **Excel文件格式**：目前仅支持.xlsx格式
2. **钉钉配置**：使用钉钉机器人需要配置Webhook地址
3. **权限问题**：确保程序有权限读写目标文件
4. **内存使用**：大文件操作时注意内存使用
5. **并发处理**：某些操作可能不适合并发执行

## 扩展开发

要添加新的工具功能，请：

1. 继承 `BaseTool` 类
2. 实现 `execute` 方法
3. 添加适当的参数验证
4. 使用错误处理装饰器
5. 编写测试用例

## 故障排除

### 常见问题：

1. **导入错误**：确保所有依赖已安装
2. **权限错误**：检查文件读写权限
3. **API错误**：验证API密钥和配置
4. **内存错误**：处理大文件时分批进行

### 调试方法：

1. 启用详细日志
2. 使用错误处理器捕获异常
3. 检查参数格式
4. 验证文件路径