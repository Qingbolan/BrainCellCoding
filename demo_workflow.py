#!/usr/bin/env python3
"""
Workflow状态机演示
展示完整的Stage -> Step -> Behavior -> Action执行流程
"""

from runtime.stateMachine.workflow_state_machine import (
    WorkflowStateMachine, WorkflowTemplate, WorkflowStage, WorkflowStep
)
from runtime.execute.runtime_api import create_brain_cell, get_brain_cell_status
import time


def create_demo_workflow() -> WorkflowTemplate:
    """创建演示用的工作流模板"""
    
    # 创建步骤
    planning_step = WorkflowStep(
        step_id="planning_step_1",
        title="设计工作流",
        description="设计自定义工作流"
    )
    
    analysis_step = WorkflowStep(
        step_id="analysis_step_1", 
        title="数据分析",
        description="执行数据分析"
    )
    
    # 创建阶段
    planning_stage = WorkflowStage(
        id="planning_stage",
        title="规划阶段",
        description="工作流规划和设计",
        steps=[planning_step]
    )
    
    analysis_stage = WorkflowStage(
        id="analysis_stage",
        title="分析阶段", 
        description="数据存在性建立和分析",
        steps=[analysis_step]
    )
    
    # 创建工作流模板
    template = WorkflowTemplate(
        name="演示工作流",
        stages=[planning_stage, analysis_stage]
    )
    
    return template


def main():
    print("🔄 Workflow状态机演示")
    print("=" * 50)
    
    # 1. 创建BrainCell
    print("\n1. 创建BrainCell...")
    result = create_brain_cell("workflow_demo", {
        "enabled_abilities": ["documentation", "code_generation"],
        "engine": "gpt-4o-mini"
    })
    print(f"   创建结果: {result['success']}")
    
    # 2. 创建工作流状态机
    print("\n2. 创建工作流状态机...")
    state_machine = WorkflowStateMachine("workflow_demo")
    
    # 3. 设置工作流模板
    print("\n3. 设置工作流模板...")
    template = create_demo_workflow()
    state_machine.set_workflow_template(template)
    print(f"   模板设置完成: {template.name}")
    print(f"   包含 {len(template.stages)} 个阶段")
    
    # 4. 启动工作流
    print("\n4. 启动工作流...")
    initial_context = {"stage_id": "planning_stage"}
    state_machine.start_workflow(initial_context)
    
    # 5. 监控执行过程
    print("\n5. 监控执行过程...")
    max_iterations = 20
    iteration = 0
    
    while iteration < max_iterations:
        status = state_machine.get_current_status()
        current_state = status["current_state"]
        
        print(f"   第{iteration+1}次迭代:")
        print(f"     当前状态: {current_state}")
        print(f"     当前阶段: {status['context']['current_stage_id']}")
        print(f"     当前步骤: {status['context']['current_step_id']}")
        print(f"     执行历史: {status['execution_history_count']} 条")
        
        # 检查是否完成
        if current_state in ["workflow_completed", "error", "cancelled"]:
            print(f"   🎯 工作流结束，最终状态: {current_state}")
            break
        
        # 等待一下再检查
        time.sleep(0.5)
        iteration += 1
    
    if iteration >= max_iterations:
        print("   ⚠️ 达到最大迭代次数，停止监控")
    
    # 6. 显示最终状态
    print("\n6. 最终状态报告...")
    final_status = state_machine.get_current_status()
    print(f"   最终状态: {final_status['current_state']}")
    print(f"   执行历史条目: {final_status['execution_history_count']}")
    
    # 显示执行历史
    if state_machine.execution_history:
        print("\n   执行历史:")
        for i, entry in enumerate(state_machine.execution_history[-10:], 1):  # 显示最后10条
            print(f"     {i}. {entry.from_state} -> {entry.to_state} ({entry.event})")
    
    # 7. 检查BrainCell状态
    print("\n7. BrainCell状态...")
    brain_status = get_brain_cell_status("workflow_demo")
    if brain_status["success"]:
        status_info = brain_status["status"]
        print(f"   BrainCell状态: 正常")
        print(f"   最后更新: {status_info['last_updated']}")
        print(f"   工作流上下文: {status_info['workflow_context']}")
    else:
        print(f"   BrainCell状态: 异常 - {brain_status['error']}")


if __name__ == "__main__":
    main()
