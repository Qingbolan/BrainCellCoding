# Brain Cell Coding - 架构设计文档

## 🎯 项目理解总结

基于你的描述和ref文件夹中的逻辑，我已经实现了一个完整的Runtime状态机架构，支持：

### 核心理念
- **BrainCell（脑细胞）**：每次运行都从runtime存储更新状态，激发后返回处理结果，结束后存储状态
- **Runtime状态机**：管理workflow的存储，作为下一个step或stage的依据
- **多BrainCell支持**：Runtime存储状态时区分不同的BrainCell

## 🏗️ 实现的架构组件

### 1. BrainCell状态管理器 (`runtime/stateMachine/brain_cell_state_manager.py`)

**功能**：
- 多BrainCell状态隔离存储
- 线程安全的状态同步
- 状态持久化到JSON文件
- 前端状态同步支持

**核心特性**：
```python
# 每个BrainCell独立的状态空间
{
  "brain_cell_id": "data_analyst",
  "workflow_context": {
    "current_stage_id": "analysis_stage",
    "current_step_id": "step_1",
    "execution_history": []
  },
  "agent_memory": {...},
  "variables": {...},
  "frontend_state": {...}
}
```

### 2. 工作流状态机 (`runtime/stateMachine/workflow_state_machine.py`)

**功能**：
- 完整的Stage -> Step -> Behavior -> Action层级管理
- 基于事件的状态转换
- 自动状态效果执行
- 执行历史记录

**状态转换流程**：
```
IDLE → STAGE_RUNNING → STEP_RUNNING → BEHAVIOR_RUNNING → ACTION_RUNNING
  ↑                                                           ↓
  └── WORKFLOW_COMPLETED ← STAGE_COMPLETED ← STEP_COMPLETED ← ACTION_COMPLETED
```

### 3. 操作执行器 (`runtime/execute/operation_executor.py`)

**功能**：
- 接收操作JSON并路由到对应BrainCell
- 状态恢复和保存
- 流式响应处理
- 错误处理和恢复

**执行流程**：
```python
# 1. 从状态管理器恢复BrainCell状态
# 2. 执行BrainCell操作（如answer方法）
# 3. 流式返回操作JSON
# 4. 保存状态到状态管理器
```

### 4. Runtime API (`runtime/execute/runtime_api.py`)

**功能**：
- 简化的API接口
- BrainCell生命周期管理
- 便捷的操作函数

**使用示例**：
```python
# 创建BrainCell
create_brain_cell("my_brain", config)

# 向BrainCell提问
for response in ask_brain_cell("my_brain", "问题"):
    print(response)

# 查看状态
status = get_brain_cell_status("my_brain")
```

## 🔄 完整的执行流程

### 1. BrainCell创建和注册
```python
# 创建BrainCell实例
brain_cell = BrainCell(config)

# 注册到执行器
executor.register_brain_cell("brain_id", brain_cell)

# 在状态管理器中注册
state_manager.register_brain_cell("brain_id")
```

### 2. 操作执行
```python
# 接收操作JSON
operation_json = {
    "brain_cell_id": "data_analyst",
    "operation": "answer",
    "data": {
        "question": "帮我画张折线图",
        "frontend_state": {...}
    }
}

# 执行流程
for result in executor.execute_operation(operation_json):
    # 流式返回结果
    yield result
```

### 3. 状态同步
```python
# 从前端同步状态
state_manager.sync_from_frontend(brain_cell_id, frontend_state)

# 恢复到BrainCell
executor._restore_brain_cell_state(brain_cell_id, brain_cell)

# 执行后保存状态
executor._save_brain_cell_state(brain_cell_id, brain_cell)
```

## 📊 状态存储结构

### BrainCell状态文件 (`runtime/storage/brain_cell_*.json`)
```json
{
  "brain_cell_id": "data_analyst",
  "created_at": "2025-08-15T13:00:00",
  "last_updated": "2025-08-15T13:05:00",
  "workflow_context": {
    "current_stage_id": "analysis_stage",
    "current_step_id": "step_1",
    "execution_history": []
  },
  "agent_memory": {
    "thinking_history": [],
    "analysis_results": [],
    "user_preferences": []
  },
  "variables": {},
  "frontend_state": {},
  "execution_stats": {
    "total_executions": 5,
    "last_execution_time": "2025-08-15T13:05:00"
  }
}
```

## 🎯 关键设计决策

### 1. 状态隔离
- 每个BrainCell有完全独立的状态空间
- 支持并发执行多个BrainCell
- 线程安全的状态管理

### 2. 持久化存储
- 状态自动持久化到文件系统
- 支持BrainCell重启后状态恢复
- JSON格式便于调试和检查

### 3. 前端兼容
- 保持与现有前端接口的兼容性
- 支持前端状态同步
- 流式操作JSON返回

### 4. 工作流支持
- 完整的状态机实现
- 支持复杂的工作流定义
- 自动状态转换和错误处理

## 🚀 使用场景

### 1. 多专业Agent协作
```python
# 数据分析师
create_brain_cell("data_analyst", {
    "enabled_abilities": ["code_generation", "variable_management"]
})

# 文档写手
create_brain_cell("doc_writer", {
    "enabled_abilities": ["documentation", "advanced_thinking"]
})

# 分别处理不同任务
ask_brain_cell("data_analyst", "分析数据")
ask_brain_cell("doc_writer", "写文档")
```

### 2. 工作流状态机
```python
# 创建状态机
state_machine = WorkflowStateMachine("brain_id")

# 设置工作流模板
state_machine.set_workflow_template(template)

# 启动执行
state_machine.start_workflow({"stage_id": "planning"})
```

### 3. 状态恢复
```python
# BrainCell重启后自动恢复状态
brain_cell = BrainCell()
executor.register_brain_cell("existing_id", brain_cell)
# 状态自动从存储恢复
```

## 🔧 扩展点

### 1. 自定义状态机
- 继承`WorkflowStateMachine`
- 重写状态效果处理器
- 定义自定义状态转换

### 2. 新操作类型
- 在`OperationExecutor`中添加处理逻辑
- 在`BrainCell`中实现对应方法
- 更新前端操作JSON格式

### 3. 状态存储后端
- 实现不同的存储后端（数据库、Redis等）
- 保持相同的接口
- 支持分布式部署

## ✅ 测试验证

所有核心功能都通过了测试：
- ✅ BrainCell管理功能
- ✅ 状态持久化
- ✅ 工作流状态机
- ✅ BrainCell执行
- ✅ 多BrainCell并发

## 📝 总结

这个架构完全符合你描述的需求：

1. **BrainCell作为核心**：每次运行从runtime更新状态，激发后返回结果，结束后存储状态
2. **Runtime状态机**：管理workflow存储，支持下一个step/stage的依据
3. **多BrainCell支持**：Runtime存储时区分不同BrainCell
4. **完整的状态管理**：从创建到执行到销毁的完整生命周期
5. **前端兼容**：保持与现有系统的兼容性

这个实现为Brain Cell Coding项目提供了一个强大、灵活、可扩展的Runtime基础架构。
