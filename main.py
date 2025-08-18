#!/usr/bin/env python3
"""
Brain Cell Coding - Runtime演示
展示新的状态机架构和多BrainCell支持
"""

from runtime.execute.runtime_api import create_brain_cell, ask_brain_cell, get_brain_cell_status

def main():
    print("🧠 Brain Cell Coding - Runtime演示")
    print("=" * 50)

    # 1. 创建多个BrainCell实例
    print("\n1. 创建BrainCell实例...")

    # 创建专门处理数据分析的BrainCell
    data_analyst_config = {
        "enabled_abilities": ["documentation", "code_generation", "variable_management"],
        "engine": "gpt-4o-mini"
    }
    result1 = create_brain_cell("data_analyst", data_analyst_config)
    print(f"   数据分析师: {result1}")

    # 创建专门处理文档的BrainCell
    doc_writer_config = {
        "enabled_abilities": ["documentation", "advanced_thinking"],
        "engine": "gpt-4o-mini"
    }
    result2 = create_brain_cell("doc_writer", doc_writer_config)
    print(f"   文档写手: {result2}")

    # 2. 查看BrainCell状态
    print("\n2. 查看BrainCell状态...")
    status = get_brain_cell_status()
    print(f"   所有BrainCell: {status}")

    # 3. 模拟前端状态
    frontend_state = {
        "notebook": {
            "chapters": [],
            "variables": {"user_goal": "创建数据可视化"},
            "memory": {},
            "context": {}
        },
        "workflow_state": {
            "current_chapter_id": "chapter_1_data_existence_establishment",
            "current_section_id": "section_1_workflow_initialization"
        },
        "agent": {
            "enabled_abilities": ["documentation", "code_generation"],
            "role": "Python数据分析专家"
        }
    }

    # 4. 向数据分析师BrainCell提问
    print("\n3. 向数据分析师提问...")
    question = "帮我画张折线图"
    print(f"   📝 问题: {question}")

    operation_count = 0
    for result in ask_brain_cell("data_analyst", question, frontend_state):
        if result.get("status") == "error":
            print(f"   ❌ 错误: {result.get('error')}")
            break
        elif result.get("status") == "completed":
            print(f"   ✅ 完成！总共 {result.get('total_operations')} 个操作，耗时 {result.get('execution_time', 0):.2f}秒")
            break
        elif "result" in result:
            operation_count += 1
            operation = result["result"]
            action = operation.get('action', 'unknown')
            data = operation.get('data', {})
            print(f"     {operation_count}. {action}: {data}")

    # 5. 向文档写手BrainCell提问
    print("\n4. 向文档写手提问...")
    doc_question = "写一段关于数据可视化的介绍"
    print(f"   📝 问题: {doc_question}")

    operation_count = 0
    for result in ask_brain_cell("doc_writer", doc_question, frontend_state):
        if result.get("status") == "error":
            print(f"   ❌ 错误: {result.get('error')}")
            break
        elif result.get("status") == "completed":
            print(f"   ✅ 完成！总共 {result.get('total_operations')} 个操作，耗时 {result.get('execution_time', 0):.2f}秒")
            break
        elif "result" in result:
            operation_count += 1
            operation = result["result"]
            action = operation.get('action', 'unknown')
            data = operation.get('data', {})
            print(f"     {operation_count}. {action}: {data}")

    # 6. 查看执行后的状态
    print("\n5. 查看执行后的状态...")
    for brain_cell_id in ["data_analyst", "doc_writer"]:
        status = get_brain_cell_status(brain_cell_id)
        if status.get("success"):
            brain_status = status["status"]
            print(f"   {brain_cell_id}:")
            print(f"     - 最后更新: {brain_status.get('last_updated')}")
            print(f"     - 执行统计: {brain_status.get('execution_stats')}")
            print(f"     - 记忆条目: {brain_status.get('memory_size')}")
            print(f"     - 变量数量: {brain_status.get('variables_count')}")

if __name__ == "__main__":
    main()
