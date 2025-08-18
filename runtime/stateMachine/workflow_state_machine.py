#!/usr/bin/env python3
"""
Workflow状态机 - Python版本
基于ref/workflowStateMachine.ts的Python实现
"""

from typing import Dict, Any, List, Optional, Callable
from enum import Enum
import json
import time
from datetime import datetime
from dataclasses import dataclass, field


class WorkflowState(Enum):
    """工作流状态枚举"""
    # 开始状态
    IDLE = "idle"
    
    # Stage状态
    STAGE_RUNNING = "stage_running"
    STAGE_COMPLETED = "stage_completed"
    
    # Step状态
    STEP_RUNNING = "step_running"
    STEP_COMPLETED = "step_completed"
    
    # Behavior状态
    BEHAVIOR_RUNNING = "behavior_running"
    BEHAVIOR_COMPLETED = "behavior_completed"
    
    # Action状态
    ACTION_RUNNING = "action_running"
    ACTION_COMPLETED = "action_completed"
    
    # Workflow状态
    WORKFLOW_COMPLETED = "workflow_completed"
    WORKFLOW_UPDATE_PENDING = "workflow_update_pending"
    STEP_UPDATE_PENDING = "step_update_pending"
    
    # 通用状态
    ERROR = "error"
    CANCELLED = "cancelled"


class WorkflowEvent(Enum):
    """工作流事件枚举"""
    # 启动事件
    START_WORKFLOW = "START_WORKFLOW"
    START_STEP = "START_STEP"
    START_BEHAVIOR = "START_BEHAVIOR"
    START_ACTION = "START_ACTION"
    
    # 完成事件
    COMPLETE_ACTION = "COMPLETE_ACTION"
    COMPLETE_BEHAVIOR = "COMPLETE_BEHAVIOR"
    COMPLETE_STEP = "COMPLETE_STEP"
    COMPLETE_STAGE = "COMPLETE_STAGE"
    COMPLETE_WORKFLOW = "COMPLETE_WORKFLOW"
    
    # 下一步事件
    NEXT_ACTION = "NEXT_ACTION"
    NEXT_BEHAVIOR = "NEXT_BEHAVIOR"
    NEXT_STEP = "NEXT_STEP"
    NEXT_STAGE = "NEXT_STAGE"
    
    # 更新事件
    UPDATE_WORKFLOW = "UPDATE_WORKFLOW"
    UPDATE_WORKFLOW_CONFIRMED = "UPDATE_WORKFLOW_CONFIRMED"
    UPDATE_WORKFLOW_REJECTED = "UPDATE_WORKFLOW_REJECTED"
    UPDATE_STEP = "UPDATE_STEP"
    UPDATE_STEP_CONFIRMED = "UPDATE_STEP_CONFIRMED"
    UPDATE_STEP_REJECTED = "UPDATE_STEP_REJECTED"
    
    # 控制事件
    FAIL = "FAIL"
    CANCEL = "CANCEL"
    RESET = "RESET"


@dataclass
class WorkflowStep:
    """工作流步骤"""
    step_id: str
    id: Optional[str] = None
    status: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    index: Optional[int] = None


@dataclass
class WorkflowStage:
    """工作流阶段"""
    id: str
    title: Optional[str] = None
    description: Optional[str] = None
    steps: List[WorkflowStep] = field(default_factory=list)


@dataclass
class WorkflowTemplate:
    """工作流模板"""
    name: str
    stages: List[WorkflowStage] = field(default_factory=list)


@dataclass
class WorkflowContext:
    """工作流上下文"""
    current_stage_id: Optional[str] = None
    current_step_id: Optional[str] = None
    current_behavior_id: Optional[str] = None
    current_behavior_actions: List[Any] = field(default_factory=list)
    current_action_index: int = 0


@dataclass
class ExecutionHistoryEntry:
    """执行历史条目"""
    timestamp: float
    from_state: str
    to_state: str
    event: str
    payload: Any = None
    hierarchical_id: Optional[str] = None
    stage_id: Optional[str] = None
    step_id: Optional[str] = None
    step_index: Optional[int] = None
    behaviour_counter: Optional[int] = None
    action_counter: Optional[int] = None


class WorkflowStateMachine:
    """
    工作流状态机
    
    管理Stage -> Step -> Behavior -> Action的层级执行
    """
    
    # 状态转换规则
    STATE_TRANSITIONS = {
        WorkflowState.IDLE: {
            WorkflowEvent.START_WORKFLOW: WorkflowState.STAGE_RUNNING,
        },
        WorkflowState.STAGE_RUNNING: {
            WorkflowEvent.START_STEP: WorkflowState.STEP_RUNNING,
            WorkflowEvent.COMPLETE_STAGE: WorkflowState.STAGE_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED
        },
        WorkflowState.STEP_RUNNING: {
            WorkflowEvent.START_BEHAVIOR: WorkflowState.BEHAVIOR_RUNNING,
            WorkflowEvent.COMPLETE_STEP: WorkflowState.STEP_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.BEHAVIOR_RUNNING: {
            WorkflowEvent.START_ACTION: WorkflowState.ACTION_RUNNING,
            WorkflowEvent.COMPLETE_BEHAVIOR: WorkflowState.BEHAVIOR_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.ACTION_RUNNING: {
            WorkflowEvent.COMPLETE_ACTION: WorkflowState.ACTION_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
            WorkflowEvent.UPDATE_WORKFLOW: WorkflowState.WORKFLOW_UPDATE_PENDING,
            WorkflowEvent.UPDATE_STEP: WorkflowState.STEP_UPDATE_PENDING,
        },
        WorkflowState.ACTION_COMPLETED: {
            WorkflowEvent.NEXT_ACTION: WorkflowState.ACTION_RUNNING,
            WorkflowEvent.COMPLETE_BEHAVIOR: WorkflowState.BEHAVIOR_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.BEHAVIOR_COMPLETED: {
            WorkflowEvent.NEXT_BEHAVIOR: WorkflowState.BEHAVIOR_RUNNING,
            WorkflowEvent.COMPLETE_STEP: WorkflowState.STEP_COMPLETED,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.STEP_COMPLETED: {
            WorkflowEvent.COMPLETE_STAGE: WorkflowState.STAGE_COMPLETED,
            WorkflowEvent.NEXT_STEP: WorkflowState.STEP_RUNNING,
            WorkflowEvent.FAIL: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.STAGE_COMPLETED: {
            WorkflowEvent.NEXT_STAGE: WorkflowState.STAGE_RUNNING,
            WorkflowEvent.COMPLETE_WORKFLOW: WorkflowState.WORKFLOW_COMPLETED,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.WORKFLOW_COMPLETED: {
            WorkflowEvent.RESET: WorkflowState.IDLE,
        },
        WorkflowState.WORKFLOW_UPDATE_PENDING: {
            WorkflowEvent.UPDATE_WORKFLOW_CONFIRMED: WorkflowState.ACTION_COMPLETED,
            WorkflowEvent.UPDATE_WORKFLOW_REJECTED: WorkflowState.ACTION_COMPLETED,
            WorkflowEvent.COMPLETE_ACTION: WorkflowState.WORKFLOW_UPDATE_PENDING,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.STEP_UPDATE_PENDING: {
            WorkflowEvent.UPDATE_STEP_CONFIRMED: WorkflowState.ACTION_COMPLETED,
            WorkflowEvent.UPDATE_STEP_REJECTED: WorkflowState.ERROR,
            WorkflowEvent.CANCEL: WorkflowState.CANCELLED,
        },
        WorkflowState.ERROR: {
            WorkflowEvent.RESET: WorkflowState.IDLE,
            WorkflowEvent.START_WORKFLOW: WorkflowState.STAGE_RUNNING,
            WorkflowEvent.START_BEHAVIOR: WorkflowState.BEHAVIOR_RUNNING,
        },
        WorkflowState.CANCELLED: {
            WorkflowEvent.RESET: WorkflowState.IDLE,
        },
    }
    
    def __init__(self, brain_cell_id: str):
        self.brain_cell_id = brain_cell_id
        self.current_state = WorkflowState.IDLE
        self.context = WorkflowContext()
        self.execution_history: List[ExecutionHistoryEntry] = []
        self.pending_workflow_data: Optional[Dict[str, Any]] = None
        self.workflow_template: Optional[WorkflowTemplate] = None
        
        # 状态效果处理器
        self.state_effects: Dict[WorkflowState, Callable] = {}
        self._register_state_effects()
    
    def _register_state_effects(self):
        """注册状态效果处理器"""
        self.state_effects = {
            WorkflowState.STAGE_RUNNING: self._handle_stage_running,
            WorkflowState.STEP_RUNNING: self._handle_step_running,
            WorkflowState.BEHAVIOR_RUNNING: self._handle_behavior_running,
            WorkflowState.ACTION_RUNNING: self._handle_action_running,
            WorkflowState.ACTION_COMPLETED: self._handle_action_completed,
            WorkflowState.BEHAVIOR_COMPLETED: self._handle_behavior_completed,
            WorkflowState.STEP_COMPLETED: self._handle_step_completed,
            WorkflowState.STAGE_COMPLETED: self._handle_stage_completed,
        }
    
    def transition(self, event: WorkflowEvent, payload: Any = None) -> bool:
        """
        执行状态转换
        
        Args:
            event: 触发事件
            payload: 事件载荷
            
        Returns:
            bool: 转换是否成功
        """
        from_state = self.current_state
        to_state = self.STATE_TRANSITIONS.get(from_state, {}).get(event)
        
        if not to_state:
            print(f"⚠️ [FSM] 无效转换: {from_state.value} -> {event.value}")
            return False
        
        print(f"🔄 [FSM] 状态转换: {from_state.value} -> {to_state.value} (事件: {event.value})")
        
        # 记录历史
        history_entry = ExecutionHistoryEntry(
            timestamp=time.time(),
            from_state=from_state.value,
            to_state=to_state.value,
            event=event.value,
            payload=payload,
            stage_id=self.context.current_stage_id,
            step_id=self.context.current_step_id
        )
        self.execution_history.append(history_entry)
        
        # 更新状态
        self.current_state = to_state
        
        # 执行状态效果
        if to_state in self.state_effects:
            try:
                self.state_effects[to_state](payload)
            except Exception as e:
                print(f"❌ [FSM] 状态效果执行失败: {e}")
                self.transition(WorkflowEvent.FAIL, {"error": str(e)})
        
        return True
    
    def start_workflow(self, initial_context: Dict[str, str]):
        """启动工作流"""
        self.context.current_stage_id = initial_context.get("stage_id")
        self.context.current_step_id = None  # 由状态效果确定
        self.transition(WorkflowEvent.START_WORKFLOW)
    
    def set_workflow_template(self, template: WorkflowTemplate):
        """设置工作流模板"""
        self.workflow_template = template
    
    def get_current_status(self) -> Dict[str, Any]:
        """获取当前状态"""
        return {
            "brain_cell_id": self.brain_cell_id,
            "current_state": self.current_state.value,
            "context": {
                "current_stage_id": self.context.current_stage_id,
                "current_step_id": self.context.current_step_id,
                "current_behavior_id": self.context.current_behavior_id,
                "current_action_index": self.context.current_action_index,
                "total_actions": len(self.context.current_behavior_actions)
            },
            "execution_history_count": len(self.execution_history),
            "has_workflow_template": self.workflow_template is not None
        }
    
    # 状态效果处理器
    def _handle_stage_running(self, payload):
        """处理STAGE_RUNNING状态"""
        if not self.workflow_template:
            self.transition(WorkflowEvent.FAIL, {"error": "没有工作流模板"})
            return
        
        # 找到当前stage的第一个step
        current_stage = None
        for stage in self.workflow_template.stages:
            if stage.id == self.context.current_stage_id:
                current_stage = stage
                break
        
        if not current_stage or not current_stage.steps:
            self.transition(WorkflowEvent.FAIL, {"error": f"Stage {self.context.current_stage_id} 没有步骤"})
            return
        
        # 设置第一个step
        first_step = current_stage.steps[0]
        self.context.current_step_id = first_step.step_id
        self.transition(WorkflowEvent.START_STEP)
    
    def _handle_step_running(self, payload):
        """处理STEP_RUNNING状态"""
        self.transition(WorkflowEvent.START_BEHAVIOR)
    
    def _handle_behavior_running(self, payload):
        """处理BEHAVIOR_RUNNING状态"""
        # 这里应该调用BrainCell来获取actions
        # 暂时模拟一些actions
        mock_actions = [
            {"action": "add_text", "content": "开始执行行为"},
            {"action": "add_text", "content": "执行中..."},
            {"action": "add_text", "content": "行为执行完成"}
        ]
        
        self.context.current_behavior_actions = mock_actions
        self.context.current_action_index = 0
        
        if mock_actions:
            self.transition(WorkflowEvent.START_ACTION)
        else:
            self.transition(WorkflowEvent.COMPLETE_BEHAVIOR)
    
    def _handle_action_running(self, payload):
        """处理ACTION_RUNNING状态"""
        # 模拟执行当前action
        if self.context.current_action_index < len(self.context.current_behavior_actions):
            current_action = self.context.current_behavior_actions[self.context.current_action_index]
            print(f"🎯 [FSM] 执行Action: {current_action}")
            
            # 模拟执行时间
            time.sleep(0.1)
            
            self.transition(WorkflowEvent.COMPLETE_ACTION)
    
    def _handle_action_completed(self, payload):
        """处理ACTION_COMPLETED状态"""
        # 检查是否还有更多actions
        next_action_index = self.context.current_action_index + 1
        if next_action_index < len(self.context.current_behavior_actions):
            self.context.current_action_index = next_action_index
            self.transition(WorkflowEvent.NEXT_ACTION)
        else:
            self.transition(WorkflowEvent.COMPLETE_BEHAVIOR)
    
    def _handle_behavior_completed(self, payload):
        """处理BEHAVIOR_COMPLETED状态"""
        # 这里应该调用反馈API来决定下一步
        # 暂时直接完成step
        self.transition(WorkflowEvent.COMPLETE_STEP)
    
    def _handle_step_completed(self, payload):
        """处理STEP_COMPLETED状态"""
        if not self.workflow_template:
            self.transition(WorkflowEvent.FAIL, {"error": "没有工作流模板"})
            return
        
        # 找到当前stage
        current_stage = None
        for stage in self.workflow_template.stages:
            if stage.id == self.context.current_stage_id:
                current_stage = stage
                break
        
        if not current_stage:
            self.transition(WorkflowEvent.FAIL, {"error": f"找不到stage {self.context.current_stage_id}"})
            return
        
        # 检查是否是最后一个step
        current_step_index = -1
        for i, step in enumerate(current_stage.steps):
            if step.step_id == self.context.current_step_id:
                current_step_index = i
                break
        
        if current_step_index == -1:
            self.transition(WorkflowEvent.FAIL, {"error": f"找不到step {self.context.current_step_id}"})
            return
        
        if current_step_index >= len(current_stage.steps) - 1:
            # 最后一个step，完成stage
            self.transition(WorkflowEvent.COMPLETE_STAGE)
        else:
            # 移动到下一个step
            next_step = current_stage.steps[current_step_index + 1]
            self.context.current_step_id = next_step.step_id
            self.transition(WorkflowEvent.NEXT_STEP)
    
    def _handle_stage_completed(self, payload):
        """处理STAGE_COMPLETED状态"""
        if not self.workflow_template:
            self.transition(WorkflowEvent.FAIL, {"error": "没有工作流模板"})
            return
        
        # 检查是否是最后一个stage
        current_stage_index = -1
        for i, stage in enumerate(self.workflow_template.stages):
            if stage.id == self.context.current_stage_id:
                current_stage_index = i
                break
        
        if current_stage_index == -1:
            self.transition(WorkflowEvent.FAIL, {"error": f"找不到stage {self.context.current_stage_id}"})
            return
        
        if current_stage_index >= len(self.workflow_template.stages) - 1:
            # 最后一个stage，完成workflow
            self.transition(WorkflowEvent.COMPLETE_WORKFLOW)
        else:
            # 移动到下一个stage
            next_stage = self.workflow_template.stages[current_stage_index + 1]
            self.context.current_stage_id = next_stage.id
            self.context.current_step_id = None  # 由状态效果确定
            self.transition(WorkflowEvent.NEXT_STAGE)
