#!/usr/bin/env python3
"""
Runtime API
提供简单的API接口用于操作BrainCell系统
"""

from typing import Dict, Any, List, Optional, Generator
import json
from models.BrainCell import BrainCell
from runtime.execute.operation_executor import get_executor


class RuntimeAPI:
    """
    Runtime API
    
    提供简化的接口用于：
    1. 注册和管理BrainCell
    2. 执行操作
    3. 查询状态
    """
    
    def __init__(self):
        self.executor = get_executor()
    
    def create_brain_cell(self, brain_cell_id: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        创建并注册新的BrainCell
        
        Args:
            brain_cell_id: BrainCell唯一标识
            config: BrainCell配置
            
        Returns:
            Dict: 创建结果
        """
        try:
            config = config or {}
            
            # 创建BrainCell实例
            brain_cell = BrainCell(
                enabled_abilities=config.get("enabled_abilities"),
                engine=config.get("engine"),
                api_key=config.get("api_key"),
                base_url=config.get("base_url")
            )
            
            # 注册到执行器
            success = self.executor.register_brain_cell(brain_cell_id, brain_cell)
            
            if success:
                return {
                    "success": True,
                    "brain_cell_id": brain_cell_id,
                    "message": f"BrainCell {brain_cell_id} 创建成功",
                    "config": brain_cell.get_config_summary()
                }
            else:
                return {
                    "success": False,
                    "error": f"BrainCell {brain_cell_id} 注册失败"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"创建BrainCell失败: {str(e)}"
            }
    
    def execute(self, brain_cell_id: str, operation: str, data: Dict[str, Any] = None) -> Generator[Dict[str, Any], None, None]:
        """
        执行BrainCell操作
        
        Args:
            brain_cell_id: BrainCell标识
            operation: 操作类型
            data: 操作数据
            
        Yields:
            Dict: 执行结果流
        """
        operation_json = {
            "brain_cell_id": brain_cell_id,
            "operation": operation,
            "data": data or {}
        }
        
        yield from self.executor.execute_operation(operation_json)
    
    def ask(self, brain_cell_id: str, question: str, frontend_state: Dict[str, Any] = None) -> Generator[Dict[str, Any], None, None]:
        """
        向BrainCell提问（简化接口）
        
        Args:
            brain_cell_id: BrainCell标识
            question: 问题
            frontend_state: 前端状态
            
        Yields:
            Dict: 回答流
        """
        data = {
            "question": question,
            "frontend_state": frontend_state or {}
        }
        
        yield from self.execute(brain_cell_id, "answer", data)
    
    def get_status(self, brain_cell_id: str = None) -> Dict[str, Any]:
        """
        获取BrainCell状态
        
        Args:
            brain_cell_id: BrainCell标识，如果为None则返回所有
            
        Returns:
            Dict: 状态信息
        """
        if brain_cell_id:
            status = self.executor.get_brain_cell_status(brain_cell_id)
            if status:
                return {"success": True, "status": status}
            else:
                return {"success": False, "error": f"BrainCell {brain_cell_id} 不存在"}
        else:
            all_status = self.executor.list_brain_cells()
            return {"success": True, "brain_cells": all_status}
    
    def remove(self, brain_cell_id: str) -> Dict[str, Any]:
        """
        移除BrainCell
        
        Args:
            brain_cell_id: BrainCell标识
            
        Returns:
            Dict: 移除结果
        """
        success = self.executor.remove_brain_cell(brain_cell_id)
        
        if success:
            return {
                "success": True,
                "message": f"BrainCell {brain_cell_id} 移除成功"
            }
        else:
            return {
                "success": False,
                "error": f"BrainCell {brain_cell_id} 移除失败"
            }


# 全局API实例
_global_api = None

def get_runtime_api() -> RuntimeAPI:
    """获取全局Runtime API实例"""
    global _global_api
    if _global_api is None:
        _global_api = RuntimeAPI()
    return _global_api


# 便捷函数
def create_brain_cell(brain_cell_id: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """创建BrainCell的便捷函数"""
    return get_runtime_api().create_brain_cell(brain_cell_id, config)

def ask_brain_cell(brain_cell_id: str, question: str, frontend_state: Dict[str, Any] = None) -> Generator[Dict[str, Any], None, None]:
    """向BrainCell提问的便捷函数"""
    yield from get_runtime_api().ask(brain_cell_id, question, frontend_state)

def get_brain_cell_status(brain_cell_id: str = None) -> Dict[str, Any]:
    """获取BrainCell状态的便捷函数"""
    return get_runtime_api().get_status(brain_cell_id)

def remove_brain_cell(brain_cell_id: str) -> Dict[str, Any]:
    """移除BrainCell的便捷函数"""
    return get_runtime_api().remove(brain_cell_id)
