"""
AI职场办公助手 - 主程序示例

演示如何使用办公助手系统
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent import OfficeAssistantAgent
from agent.config import get_config


def main():
    """主程序"""
    print("="*70)
    print("[AI] AI职场办公助手")
    print("="*70)

    # 初始化配置
    config = get_config()
    print(f"\n[配置] 配置信息:")
    print(f"   模型: {config.deepseek_model}")
    print(f"   温度: {config.temperature}")
    print(f"   数据目录: {config.data_dir}")
    print(f"   模板目录: {config.templates_dir}")

    # 初始化Agent
    print(f"\n[启动] 正在初始化Agent...")
    agent = OfficeAssistantAgent()
    print(f"[成功] Agent初始化完成")

    # 示例任务列表
    example_tasks = [
        "帮我生成一个周报文档，标题是'2025年第1周工作周报'",
        "创建一个Excel表格，包含姓名、年龄、部门三列，并添加3行数据",
        "发送一条钉钉消息给所有人：'今天下午3点开会'",
    ]

    print(f"\n[任务] 示例任务:")
    for i, task in enumerate(example_tasks, 1):
        print(f"   {i}. {task}")

    print(f"\n{'='*70}")
    print(f"[提示] 提示: 输入任务描述，或输入 'exit' 退出")
    print(f"{'='*70}\n")

    # 交互式循环
    while True:
        try:
            user_input = input("[输入] 请输入任务: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit", "退出"]:
                print("\n[再见] 感谢使用，再见！")
                break

            # 执行任务
            result = agent.invoke(user_input)

            # 显示结果
            if result.get("success"):
                print(f"\n{result.get('final_output', '')}")

                # 显示详细统计
                print(f"\n[统计] 执行统计:")
                print(f"   子任务数: {result.get('subtasks', 0)}")
                print(f"   质量分数: {result.get('quality_score', 0)*100:.1f}/100")
                print(f"   执行时间: {result.get('execution_time', 0):.2f}秒")
            else:
                print(f"\n[失败] 执行失败: {result.get('error', '未知错误')}")

            print(f"\n{'='*70}\n")

        except KeyboardInterrupt:
            print("\n\n[再见] 感谢使用，再见！")
            break
        except Exception as e:
            print(f"\n[失败] 发生错误: {str(e)}")
            import traceback
            traceback.print_exc()
            print(f"\n{'='*70}\n")


def run_example(task_description: str):
    """
    运行单个示例任务

    Args:
        task_description: 任务描述
    """
    print(f"\n[执行任务] {task_description}")
    print("="*60)

    agent = OfficeAssistantAgent()
    result = agent.invoke(task_description)

    if result.get("success"):
        print(result.get("final_output", ""))
    else:
        print(f"[失败] 执行失败: {result.get('error', '')}")


def run_batch_examples():
    """运行批量示例"""
    agent = OfficeAssistantAgent()

    examples = [
        "帮我生成一个Word文档，内容是今天的会议记录",
        "创建一个Excel文件，包含产品名称、销量、单价，并计算销售额",
        "测试系统功能"
    ]

    print("\n🔄 批量执行示例任务")
    print("="*70)

    results = []
    for i, example in enumerate(examples, 1):
        print(f"\n任务 {i}/{len(examples)}: {example}")
        result = agent.invoke(example)
        results.append(result)

    # 汇总结果
    print(f"\n{'='*70}")
    print(f"[统计] 批量执行汇总:")
    print(f"   总任务数: {len(results)}")
    print(f"   成功: {sum(1 for r in results if r.get('success'))}")
    print(f"   失败: {sum(1 for r in results if not r.get('success'))}")

    if results:
        avg_quality = sum(
            r.get('quality_score', 0) for r in results if r.get('success')
        ) / len([r for r in results if r.get('success')]) if any(r.get('success') for r in results) else 0
        print(f"   平均质量分数: {avg_quality*100:.1f}/100")


if __name__ == "__main__":
    # 可以选择运行模式
    import sys

    if len(sys.argv) > 1:
        mode = sys.argv[1]

        if mode == "example":
            # 运行单个示例
            task = sys.argv[2] if len(sys.argv) > 2 else "帮我生成一个Word文档"
            run_example(task)
        elif mode == "batch":
            # 批量执行示例
            run_batch_examples()
        else:
            print("用法:")
            print("  python main.py              # 交互式模式")
            print("  python main.py example      # 运行单个示例")
            print("  python main.py batch        # 批量执行示例")
    else:
        # 默认交互式模式
        main()