"""
测试脚本 - 验证基础环境配置

运行此脚本确保所有依赖已正确安装
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent))


def test_imports():
    """测试核心模块导入"""
    print("[测试] 测试模块导入...")

    try:
        # 测试基础依赖
        print("  [通过] Python - OK")
    except Exception as e:
        print(f"  [失败] Python - 失败: {e}")
        return False

    # 测试Pydantic
    try:
        import pydantic
        print(f"  [通过] Pydantic {pydantic.__version__} - OK")
    except ImportError as e:
        print(f"  [失败] Pydantic - 未安装 (pip install pydantic)")
        return False

    # 测试LangChain
    try:
        import langchain
        print(f"  [通过] LangChain {langchain.__version__} - OK")
    except ImportError as e:
        print(f"  [失败] LangChain - 未安装 (pip install langchain)")
        return False

    # 测试DeepSeek
    try:
        from langchain_deepseek import ChatDeepSeek
        print(f"  [通过] langchain-deepseek - OK")
    except ImportError as e:
        print(f"  [失败] langchain-deepseek - 未安装 (pip install langchain-deepseek)")
        return False

    # 测试python-dotenv
    try:
        from dotenv import load_dotenv
        print(f"  [通过] python-dotenv - OK")
    except ImportError as e:
        print(f"  [失败] python-dotenv - 未安装 (pip install python-dotenv)")
        return False

    return True


def test_tools_import():
    """测试工具模块导入"""
    print("\n[测试] 测试工具模块...")

    # 测试python-docx
    try:
        import docx
        print(f"  [通过] python-docx - OK")
    except ImportError:
        print(f"  ⚠️  python-docx - 未安装 (pip install python-docx)")
        print(f"      Word工具将无法使用")

    # 测试openpyxl
    try:
        import openpyxl
        print(f"  [通过] openpyxl - OK")
    except ImportError:
        print(f"  ⚠️  openpyxl - 未安装 (pip install openpyxl)")
        print(f"      Excel工具将无法使用")

    # 测试pandas
    try:
        import pandas
        print(f"  [通过] pandas {pandas.__version__} - OK")
    except ImportError:
        print(f"  ⚠️  pandas - 未安装 (pip install pandas)")
        print(f"      数据分析功能将受限")

    # 测试requests
    try:
        import requests
        print(f"  [通过] requests - OK")
    except ImportError:
        print(f"  ⚠️  requests - 未安装 (pip install requests)")
        print(f"      钉钉工具将无法使用")


def test_config():
    """测试配置加载"""
    print("\n[测试] 测试配置加载...")

    try:
        from agent.config import get_config
        config = get_config()

        print(f"  [通过] 配置模块 - OK")
        print(f"     模型: {config.deepseek_model}")
        print(f"     数据目录: {config.data_dir}")
        print(f"     存储目录: {config.storage_dir}")

        # 检查API密钥
        if config.deepseek_api_key and len(config.deepseek_api_key) > 10:
            print(f"  [通过] API密钥 - 已配置")
        else:
            print(f"  ⚠️  API密钥 - 未配置或无效，请检查.env文件")

        return True
    except Exception as e:
        print(f"  [失败] 配置加载 - 失败: {e}")
        return False


def test_agent_creation():
    """测试Agent创建"""
    print("\n[测试] 测试Agent创建...")

    try:
        from agent import OfficeAssistantAgent
        agent = OfficeAssistantAgent()
        print(f"  [通过] Agent创建 - OK")
        return True
    except Exception as e:
        print(f"  [失败] Agent创建 - 失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_llm_connection():
    """测试LLM连接"""
    print("\n[测试] 测试LLM连接...")

    try:
        from agent.my_llm import deepseek_llm

        # 简单测试调用
        response = deepseek_llm.invoke("请回答: 1+1=?")
        print(f"  [通过] LLM连接 - OK")
        print(f"     响应: {response.content[:100]}...")
        return True
    except Exception as e:
        print(f"  [失败] LLM连接 - 失败: {e}")
        return False


def test_tools():
    """测试工具功能"""
    print("\n[测试] 测试工具功能...")

    from agent.tools import get_tool

    # 测试Word工具
    try:
        word_tool = get_tool("word")
        result = word_tool.execute_with_retry(
            max_retries=0,
            action="create",
            filename="test.docx"
        )
        print(f"  [通过] Word工具 - {'OK' if result.get('success') else '跳过 (python-docx未安装)'}")
    except Exception as e:
        print(f"  ⚠️  Word工具 - {e}")

    # 测试Excel工具
    try:
        excel_tool = get_tool("excel")
        result = excel_tool.execute_with_retry(
            max_retries=0,
            action="create",
            filename="test.xlsx"
        )
        print(f"  [通过] Excel工具 - {'OK' if result.get('success') else '跳过 (openpyxl未安装)'}")
    except Exception as e:
        print(f"  ⚠️  Excel工具 - {e}")


def main():
    """主测试函数"""
    print("="*70)
    print("🧪 AI职场办公助手 - 环境测试")
    print("="*70)

    results = []

    # 运行各项测试
    results.append(("模块导入", test_imports()))
    test_tools_import()  # 工具导入测试不阻塞
    results.append(("配置加载", test_config()))
    results.append(("Agent创建", test_agent_creation()))

    # LLM连接测试（仅在配置成功后运行）
    if results[1][1]:  # 配置加载成功
        results.append(("LLM连接", test_llm_connection()))

    # 工具测试
    test_tools()

    # 汇总结果
    print("\n" + "="*70)
    print("📊 测试结果汇总")
    print("="*70)

    for name, passed in results:
        status = "[通过] 通过" if passed else "[失败] 失败"
        print(f"  {name:.<30} {status}")

    total = len(results)
    passed = sum(1 for _, p in results if p)

    print(f"\n总计: {passed}/{total} 测试通过")

    if passed == total:
        print("\n🎉 所有测试通过！环境配置正确，可以开始使用。")
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查上述错误信息。")

    print("="*70 + "\n")

    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)