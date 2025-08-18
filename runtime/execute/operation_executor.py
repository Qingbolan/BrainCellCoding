#!/usr/bin/env python3
"""
操作执行器
接收前端操作JSON，转换为对应的BrainCell行为并执行
"""

from typing import Dict, Any, List, Optional, Generator
import json
import time
from datetime import datetime

from models.BrainCell import BrainCell
from runtime.stateMachine.brain_cell_state_manager import get_state_manager


class OperationExecutor:
    """
    操作执行器
    
    功能：
    1. 接收前端操作JSON
    2. 路由到对应的BrainCell
    3. 执行操作并返回结果
    4. 管理执行状态
    """
    
    def __init__(self):
        self.state_manager = get_state_manager()
        self.brain_cells: Dict[str, BrainCell] = {}
        
    def register_brain_cell(self, brain_cell_id: str, brain_cell: BrainCell) -> bool:
        """
        注册BrainCell实例
        
        Args:
            brain_cell_id: BrainCell唯一标识
            brain_cell: BrainCell实例
            
        Returns:
            bool: 注册是否成功
        """
        if brain_cell_id in self.brain_cells:
            print(f"⚠️ BrainCell {brain_cell_id} 已存在，将被替换")
        
        self.brain_cells[brain_cell_id] = brain_cell
        
        # 在状态管理器中注册
        self.state_manager.register_brain_cell(brain_cell_id)
        
        print(f"✅ BrainCell {brain_cell_id} 注册成功")
        return True
    
    def execute_operation(self, operation_json: Dict[str, Any]) -> Generator[Dict[str, Any], None, None]:
        """
        执行操作JSON
        
        Args:
            operation_json: 操作JSON，格式：
            {
                "brain_cell_id": "brain_cell_1",
                "operation": "answer",
                "data": {
                    "question": "帮我画张折线图",
                    "frontend_state": {...}
                }
            }
            
        Yields:
            Dict: 执行结果的流式响应
        """
        try:
            # 解析操作JSON
            brain_cell_id = operation_json.get("brain_cell_id")
            operation = operation_json.get("operation")
            data = operation_json.get("data", {})
            
            if not brain_cell_id:
                yield self._create_error_response("缺少brain_cell_id")
                return
            
            if not operation:
                yield self._create_error_response("缺少operation")
                return
            
            # 获取BrainCell实例
            brain_cell = self.brain_cells.get(brain_cell_id)
            if not brain_cell:
                yield self._create_error_response(f"BrainCell {brain_cell_id} 不存在")
                return
            
            # 从状态管理器恢复状态到BrainCell
            self._restore_brain_cell_state(brain_cell_id, brain_cell)
            
            # 执行操作
            yield from self._execute_brain_cell_operation(brain_cell_id, brain_cell, operation, data)
            
            # 保存状态到状态管理器
            self._save_brain_cell_state(brain_cell_id, brain_cell)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield self._create_error_response(f"执行操作时发生错误: {str(e)}")
    
    def _restore_brain_cell_state(self, brain_cell_id: str, brain_cell: BrainCell):
        """从状态管理器恢复BrainCell状态"""
        try:
            state = self.state_manager.get_brain_cell_state(brain_cell_id)
            if not state:
                print(f"⚠️ BrainCell {brain_cell_id} 状态不存在，使用默认状态")
                return
            
            # 恢复agent_memory
            if "agent_memory" in state:
                brain_cell.agent_memory = state["agent_memory"]
            
            # 恢复variables
            if "variables" in state:
                if hasattr(brain_cell, 'variables'):
                    brain_cell.variables.update(state["variables"])
                else:
                    brain_cell.variables = state["variables"]
            
            # 恢复workflow上下文
            if "workflow_context" in state:
                brain_cell.current_context = state["workflow_context"]
            
            print(f"✅ BrainCell {brain_cell_id} 状态恢复成功")
            
        except Exception as e:
            print(f"❌ 恢复BrainCell状态失败: {e}")
    
    def _save_brain_cell_state(self, brain_cell_id: str, brain_cell: BrainCell):
        """保存BrainCell状态到状态管理器"""
        try:
            state_updates = {}
            
            # 保存agent_memory
            if hasattr(brain_cell, 'agent_memory'):
                state_updates["agent_memory"] = brain_cell.agent_memory
            
            # 保存variables
            if hasattr(brain_cell, 'variables'):
                state_updates["variables"] = brain_cell.variables
            
            # 保存workflow上下文
            if hasattr(brain_cell, 'current_context'):
                state_updates["workflow_context"] = brain_cell.current_context
            
            # 更新执行统计
            state_updates["execution_stats"] = {
                "last_execution_time": datetime.now().isoformat(),
                "total_executions": 1  # 这里可以累加
            }
            
            self.state_manager.update_brain_cell_state(brain_cell_id, state_updates)
            print(f"✅ BrainCell {brain_cell_id} 状态保存成功")
            
        except Exception as e:
            print(f"❌ 保存BrainCell状态失败: {e}")
    
    def _execute_brain_cell_operation(self, brain_cell_id: str, brain_cell: BrainCell, 
                                    operation: str, data: Dict[str, Any]) -> Generator[Dict[str, Any], None, None]:
        """执行BrainCell操作"""
        start_time = time.time()
        
        try:
            if operation == "answer":
                # 处理answer操作
                question = data.get("question", "")
                frontend_state = data.get("frontend_state", {})
                
                # 同步前端状态
                if frontend_state:
                    self.state_manager.sync_from_frontend(brain_cell_id, frontend_state)
                
                # 执行answer方法并流式返回结果
                operation_count = 0
                for frontend_operation in brain_cell.answer(question, frontend_state):
                    operation_count += 1
                    
                    # 包装为执行结果格式
                    result = {
                        "brain_cell_id": brain_cell_id,
                        "operation": operation,
                        "result": frontend_operation,
                        "sequence": operation_count,
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    yield result
                
                # 发送完成信号
                execution_time = time.time() - start_time
                yield {
                    "brain_cell_id": brain_cell_id,
                    "operation": operation,
                    "status": "completed",
                    "total_operations": operation_count,
                    "execution_time": execution_time,
                    "timestamp": datetime.now().isoformat()
                }
                
            else:
                yield self._create_error_response(f"不支持的操作: {operation}")
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield self._create_error_response(f"执行{operation}操作失败: {str(e)}")
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """创建错误响应"""
        return {
            "status": "error",
            "error": error_message,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_brain_cell_status(self, brain_cell_id: str) -> Optional[Dict[str, Any]]:
        """获取BrainCell状态信息"""
        if brain_cell_id not in self.brain_cells:
            return None
        
        state = self.state_manager.get_brain_cell_state(brain_cell_id)
        if not state:
            return None
        
        return {
            "brain_cell_id": brain_cell_id,
            "registered": True,
            "last_updated": state.get("last_updated"),
            "execution_stats": state.get("execution_stats", {}),
            "workflow_context": state.get("workflow_context", {}),
            "memory_size": len(state.get("agent_memory", {}).get("thinking_history", [])),
            "variables_count": len(state.get("variables", {}))
        }
    
    def list_brain_cells(self) -> List[Dict[str, Any]]:
        """列出所有BrainCell的状态"""
        result = []
        for brain_cell_id in self.brain_cells.keys():
            status = self.get_brain_cell_status(brain_cell_id)
            if status:
                result.append(status)
        return result
    
    def remove_brain_cell(self, brain_cell_id: str) -> bool:
        """移除BrainCell"""
        if brain_cell_id in self.brain_cells:
            del self.brain_cells[brain_cell_id]
        
        return self.state_manager.remove_brain_cell(brain_cell_id)


# 全局执行器实例
_global_executor = None

def get_executor() -> OperationExecutor:
    """获取全局执行器实例"""
    global _global_executor
    if _global_executor is None:
        _global_executor = OperationExecutor()
    return _global_executor
