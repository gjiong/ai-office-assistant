"""
大模型配置模块

配置DeepSeek模型，替换原有的my_llm.py以保持兼容性
"""
import sys
from pathlib import Path

# 添加父目录到路径（兼容旧代码）
sys.path.insert(0, str(Path(__file__).parent))

from langchain_deepseek import ChatDeepSeek
from env_util import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

# 创建DeepSeek LLM实例
deepseek_llm = ChatDeepSeek(
    model_name='deepseek-v4-pro',
    temperature=0.5,
    api_key=DEEPSEEK_API_KEY,
    api_base=DEEPSEEK_BASE_URL
)