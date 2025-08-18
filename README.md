# Brain Cell Coding - Runtime状态机架构

一个基于状态机的AI工作流系统，支持多BrainCell实例的状态管理和执行。

## �️ 架构概述

### 核心组件

1. **BrainCell（脑细胞）**
   - 继承自Agent，是AI处理的核心单元
   - 每次运行时从runtime存储更新状态到BrainCell
   - 脑细胞激发后返回对应的处理结果（流式操作JSON）
   - 处理结束后将状态存储回runtime

2. **Runtime状态机系统**
   - **状态存储**：`BrainCellStateManager`管理多BrainCell状态
   - **工作流管理**：`WorkflowStateMachine`管理状态转换
   - **执行引擎**：`OperationExecutor`接收操作JSON并转换成对应行为

3. **多BrainCell支持**
   - 系统支持多个BrainCell实例
   - Runtime存储状态时区分不同的BrainCell
   - 每个BrainCell有独立的状态空间

### 状态机层级

```
Workflow
├── Stage (阶段)
│   ├── Step (步骤)
│   │   ├── Behavior (行为)
│   │   │   ├── Action (操作)
│   │   │   └── Action (操作)
│   │   └── Behavior (行为)
│   └── Step (步骤)
└── Stage (阶段)
```

## � 项目结构

```
BrainCellCoding/
├── models/                    # 核心模型
│   ├── BrainCell.py          # BrainCell核心类
│   ├── Behavior.py           # 行为模型
│   ├── Action.py             # 操作模型
│   └── Agent/                # Agent基础框架
├── runtime/                   # 运行时系统
│   ├── stateMachine/         # 状态机模块
│   │   ├── brain_cell_state_manager.py    # BrainCell状态管理器
│   │   └── workflow_state_machine.py      # 工作流状态机
│   ├── execute/              # 执行引擎
│   │   ├── operation_executor.py          # 操作执行器
│   │   └── runtime_api.py                 # Runtime API
│   ├── storage/              # 状态持久化存储
│   └── ref/                  # 参考实现（TypeScript）
├── interface/                # 接口模块
│   ├── workflow_manager.py   # 工作流管理器
│   └── frontend_state_sync.py # 前端状态同步
├── utils/                    # 工具模块
├── main.py                   # 主演示程序
└── demo_workflow.py          # 工作流状态机演示
```

## 🚀 快速开始

### 1. 基础使用

```python
from runtime.execute.runtime_api import create_brain_cell, ask_brain_cell

# 创建BrainCell
result = create_brain_cell("my_brain", {
    "enabled_abilities": ["documentation", "code_generation"],
    "engine": "gpt-4o-mini"
})

# 向BrainCell提问
for response in ask_brain_cell("my_brain", "帮我画张折线图"):
    if "result" in response:
        operation = response["result"]
        print(f"{operation['action']}: {operation['data']}")
```

### 2. 多BrainCell使用

```python
# 创建专门的数据分析师
create_brain_cell("data_analyst", {
    "enabled_abilities": ["code_generation", "variable_management"]
})

# 创建专门的文档写手
create_brain_cell("doc_writer", {
    "enabled_abilities": ["documentation", "advanced_thinking"]
})

# 分别使用
for response in ask_brain_cell("data_analyst", "分析这个数据"):
    # 处理数据分析结果
    pass

for response in ask_brain_cell("doc_writer", "写一段介绍"):
    # 处理文档写作结果
    pass
```

### 3. 工作流状态机

```python
from runtime.stateMachine.workflow_state_machine import WorkflowStateMachine

# 创建状态机
state_machine = WorkflowStateMachine("my_brain")

# 设置工作流模板
state_machine.set_workflow_template(template)

# 启动工作流
state_machine.start_workflow({"stage_id": "planning_stage"})

# 监控状态
status = state_machine.get_current_status()
print(f"当前状态: {status['current_state']}")
```

## 🔧 核心特性

### 1. 状态隔离
- 每个BrainCell有独立的状态空间
- 支持并发执行多个BrainCell
- 状态持久化到文件系统

### 2. 流式响应
- 实时返回AI处理结果
- 支持前端操作JSON格式
- 可中断和恢复执行

### 3. 工作流管理
- 完整的状态机实现
- 支持复杂的工作流定义
- 自动状态转换和错误处理

### 4. 前端集成
- 支持前端状态同步
- 兼容现有的前端接口
- 无缝集成到现有系统

## 📊 状态管理

### BrainCell状态结构

```json
{
  "brain_cell_id": "data_analyst",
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
    "last_execution_time": "2025-08-15T13:00:00"
  }
}
```

### 工作流状态转换

```
IDLE → STAGE_RUNNING → STEP_RUNNING → BEHAVIOR_RUNNING → ACTION_RUNNING
  ↑                                                           ↓
  └── WORKFLOW_COMPLETED ← STAGE_COMPLETED ← STEP_COMPLETED ← ACTION_COMPLETED
```

## 🎯 使用场景

1. **数据科学工作流**
   - 数据存在性建立
   - 数据清洗和预处理
   - 探索性数据分析
   - 模型训练和评估

2. **文档生成**
   - 技术文档写作
   - 代码注释生成
   - 用户手册创建

3. **多Agent协作**
   - 专业化Agent分工
   - 复杂任务分解
   - 并行处理

## 🔍 监控和调试

### 查看BrainCell状态

```python
from runtime.execute.runtime_api import get_brain_cell_status

# 查看单个BrainCell
status = get_brain_cell_status("my_brain")

# 查看所有BrainCell
all_status = get_brain_cell_status()
```

### 工作流执行历史

```python
# 获取执行历史
history = state_machine.execution_history
for entry in history:
    print(f"{entry.from_state} -> {entry.to_state} ({entry.event})")
```

## 🛠️ 扩展开发

### 添加新的操作类型

1. 在`OperationExecutor`中添加新的操作处理
2. 在`BrainCell`中实现对应的方法
3. 更新前端操作JSON格式

### 自定义状态机

1. 继承`WorkflowStateMachine`
2. 重写状态效果处理器
3. 定义自定义的状态转换规则

## 📝 运行演示

```bash
# 基础演示
python main.py

# 工作流状态机演示
python demo_workflow.py
```

## 🤝 贡献

欢迎提交Issue和Pull Request来改进这个项目！

## 📄 许可证

MIT License