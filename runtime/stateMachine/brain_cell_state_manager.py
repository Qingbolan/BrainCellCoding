#!/usr/bin/env python3
"""
BrainCell状态管理器
负责管理多个BrainCell的状态存储、同步和恢复
"""

from typing import Dict, Any, Optional, List
import json
import time
from datetime import datetime
import threading
from pathlib import Path


class BrainCellStateManager:
    """
    BrainCell状态管理器
    
    功能：
    1. 多BrainCell状态隔离存储
    2. 状态同步和恢复
    3. Workflow上下文管理
    4. 状态持久化
    """
    
    def __init__(self, storage_path: str = "runtime/storage"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # 内存中的状态缓存 {brain_cell_id: state}
        self._state_cache: Dict[str, Dict[str, Any]] = {}
        
        # 状态锁，确保线程安全
        self._state_locks: Dict[str, threading.Lock] = {}
        self._global_lock = threading.Lock()
        
        # 加载已存在的状态
        self._load_existing_states()
    
    def _load_existing_states(self):
        """加载已存在的状态文件"""
        for state_file in self.storage_path.glob("brain_cell_*.json"):
            brain_cell_id = state_file.stem.replace("brain_cell_", "")
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)
                    self._state_cache[brain_cell_id] = state
                    self._state_locks[brain_cell_id] = threading.Lock()
            except Exception as e:
                print(f"⚠️ 加载状态文件失败 {state_file}: {e}")
    
    def get_brain_cell_lock(self, brain_cell_id: str) -> threading.Lock:
        """获取指定BrainCell的锁"""
        with self._global_lock:
            if brain_cell_id not in self._state_locks:
                self._state_locks[brain_cell_id] = threading.Lock()
            return self._state_locks[brain_cell_id]
    
    def register_brain_cell(self, brain_cell_id: str, initial_state: Dict[str, Any] = None) -> bool:
        """
        注册新的BrainCell
        
        Args:
            brain_cell_id: BrainCell唯一标识
            initial_state: 初始状态
            
        Returns:
            bool: 注册是否成功
        """
        lock = self.get_brain_cell_lock(brain_cell_id)
        
        with lock:
            if brain_cell_id in self._state_cache:
                print(f"⚠️ BrainCell {brain_cell_id} 已存在，跳过注册")
                return False
            
            # 创建初始状态
            state = initial_state or self._create_initial_state()
            state['brain_cell_id'] = brain_cell_id
            state['created_at'] = datetime.now().isoformat()
            state['last_updated'] = datetime.now().isoformat()
            
            self._state_cache[brain_cell_id] = state
            
            # 持久化
            self._persist_state(brain_cell_id, state)
            
            print(f"✅ BrainCell {brain_cell_id} 注册成功")
            return True
    
    def _create_initial_state(self) -> Dict[str, Any]:
        """创建初始状态结构"""
        return {
            "workflow_context": {
                "current_stage_id": None,
                "current_step_id": None,
                "current_behavior_id": None,
                "execution_history": []
            },
            "agent_memory": {
                "thinking_history": [],
                "analysis_results": [],
                "data_insights": [],
                "learned_patterns": [],
                "user_intent_observations": [],
                "situation_tracking": [],
                "long_term_memory": [],
                "user_preferences": []
            },
            "variables": {},
            "frontend_state": {
                "notebook": {
                    "chapters": [],
                    "variables": {},
                    "memory": {},
                    "context": {}
                },
                "workflow_state": {},
                "agent": {}
            },
            "execution_stats": {
                "total_executions": 0,
                "last_execution_time": None,
                "average_execution_time": 0
            }
        }
    
    def update_brain_cell_state(self, brain_cell_id: str, state_updates: Dict[str, Any]) -> bool:
        """
        更新BrainCell状态
        
        Args:
            brain_cell_id: BrainCell标识
            state_updates: 状态更新数据
            
        Returns:
            bool: 更新是否成功
        """
        lock = self.get_brain_cell_lock(brain_cell_id)
        
        with lock:
            if brain_cell_id not in self._state_cache:
                print(f"❌ BrainCell {brain_cell_id} 不存在")
                return False
            
            # 深度合并状态更新
            current_state = self._state_cache[brain_cell_id]
            updated_state = self._deep_merge(current_state, state_updates)
            updated_state['last_updated'] = datetime.now().isoformat()
            
            self._state_cache[brain_cell_id] = updated_state
            
            # 持久化
            self._persist_state(brain_cell_id, updated_state)
            
            return True
    
    def get_brain_cell_state(self, brain_cell_id: str) -> Optional[Dict[str, Any]]:
        """
        获取BrainCell状态
        
        Args:
            brain_cell_id: BrainCell标识
            
        Returns:
            Dict: BrainCell状态，如果不存在返回None
        """
        lock = self.get_brain_cell_lock(brain_cell_id)
        
        with lock:
            if brain_cell_id not in self._state_cache:
                return None
            
            # 返回状态的深拷贝，避免外部修改
            return json.loads(json.dumps(self._state_cache[brain_cell_id]))
    
    def sync_from_frontend(self, brain_cell_id: str, frontend_state: Dict[str, Any]) -> bool:
        """
        从前端同步状态到BrainCell
        
        Args:
            brain_cell_id: BrainCell标识
            frontend_state: 前端状态
            
        Returns:
            bool: 同步是否成功
        """
        state_updates = {
            "frontend_state": frontend_state,
            "last_frontend_sync": datetime.now().isoformat()
        }
        
        # 提取workflow上下文
        if "workflow_state" in frontend_state:
            workflow_updates = {
                "workflow_context": {
                    "current_stage_id": frontend_state["workflow_state"].get("current_chapter_id"),
                    "current_step_id": frontend_state["workflow_state"].get("current_section_id"),
                    "frontend_workflow_type": frontend_state["workflow_state"].get("dynamic_workflow", {}).get("workflow_type", "default")
                }
            }
            state_updates.update(workflow_updates)
        
        return self.update_brain_cell_state(brain_cell_id, state_updates)
    
    def sync_to_frontend(self, brain_cell_id: str) -> Optional[Dict[str, Any]]:
        """
        将BrainCell状态同步到前端格式
        
        Args:
            brain_cell_id: BrainCell标识
            
        Returns:
            Dict: 前端格式的状态
        """
        state = self.get_brain_cell_state(brain_cell_id)
        if not state:
            return None
        
        # 转换为前端格式
        frontend_state = state.get("frontend_state", {})
        
        # 添加workflow上下文
        workflow_context = state.get("workflow_context", {})
        if workflow_context:
            frontend_state["workflow_state"] = {
                "current_chapter_id": workflow_context.get("current_stage_id"),
                "current_section_id": workflow_context.get("current_step_id"),
                "execution_history": workflow_context.get("execution_history", [])
            }
        
        return frontend_state
    
    def _deep_merge(self, base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
        """深度合并字典"""
        result = base.copy()
        
        for key, value in updates.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _persist_state(self, brain_cell_id: str, state: Dict[str, Any]):
        """持久化状态到文件"""
        try:
            state_file = self.storage_path / f"brain_cell_{brain_cell_id}.json"
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 持久化状态失败 {brain_cell_id}: {e}")
    
    def list_brain_cells(self) -> List[str]:
        """列出所有注册的BrainCell"""
        return list(self._state_cache.keys())
    
    def remove_brain_cell(self, brain_cell_id: str) -> bool:
        """移除BrainCell及其状态"""
        lock = self.get_brain_cell_lock(brain_cell_id)
        
        with lock:
            if brain_cell_id not in self._state_cache:
                return False
            
            # 删除内存状态
            del self._state_cache[brain_cell_id]
            del self._state_locks[brain_cell_id]
            
            # 删除持久化文件
            try:
                state_file = self.storage_path / f"brain_cell_{brain_cell_id}.json"
                if state_file.exists():
                    state_file.unlink()
            except Exception as e:
                print(f"⚠️ 删除状态文件失败: {e}")
            
            print(f"✅ BrainCell {brain_cell_id} 已移除")
            return True


# 全局状态管理器实例
_global_state_manager = None

def get_state_manager() -> BrainCellStateManager:
    """获取全局状态管理器实例"""
    global _global_state_manager
    if _global_state_manager is None:
        _global_state_manager = BrainCellStateManager()
    return _global_state_manager
