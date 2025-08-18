from models.BrainCell import BrainCell

# 创建BrainCell实例
brain_cell = BrainCell()

# 模拟前端状态
state = {
    "notebook": {
        "chapters": [],
        "variables": {},
        "memory": {},
        "context": {}
    },
    "workflow_state": {
        "current_chapter_id": "chapter_1_data_existence_establishment",
        "current_section_id": "section_1_workflow_initialization"
    },
    "agent": {
        "enabled_abilities": ["documentation", "code_generation"],
        "role": "Python教程专家"
    }
}

# 调用answer方法并处理流式响应
question = "帮我画张折线图"
print(f"📝 问题: {question}")
operation_count = 0
for operation in brain_cell.answer(question, state):
    operation_count += 1
    action = operation.get('action', 'unknown')
    data = operation.get('data', {})
    print(f"  {operation_count}. {action}: {data}")
print(f"✅ 完成！生成了 {operation_count} 个操作")
