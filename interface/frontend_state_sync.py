#!/usr/bin/env python3
"""
前端状态同步器 - 真正的前端状态驱动架构
实现前端状态到后端的完整同步，支持无状态后端设计
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import json

class FrontendStateSync:
    """
    前端状态同步器
    
    核心职责:
    1. 接收前端完整状态
    2. 同步到后端Agent实例
    3. 重新配置BrainCell
    4. 支持流式操作JSON生成
    """
    
    def __init__(self, frontend_state: Dict[str, Any]):
        """
        初始化前端状态同步器
        
        Args:
            frontend_state: 前端传来的完整状态
            {
                "notebook": {
                    "chapters": [...],
                    "variables": {...},
                    "memory": {...},
                    "context": {...}
                },
                "agent_config": {
                    "enabled_abilities": [...],
                    "role": "...",
                    "engine": "...",
                    "custom_formats": [...]
                },
                "workflow_state": {
                    "current_chapter_id": "chapter_1_data_existence_establishment",
                    "current_section_id": "section_1_workflow_initialization",
                    "chapter_progress": {
                        "chapter_0_planning": {"completed": true},
                        "chapter_1_data_existence_establishment": {"completed": false}
                    },
                    "dynamic_workflow": {
                        "selected_chapters": [...],
                        "workflow_type": "custom"
                    }
                },
                "session_info": {
                    "session_id": "...",
                    "user_id": "...",
                    "timestamp": "..."
                }
            }
        """
        self.frontend_state = frontend_state or {}
        self.notebook_state = self.frontend_state.get("notebook", {})
        self.agent_config = self.frontend_state.get("agent_config", {})
        self.workflow_state = self.frontend_state.get("workflow_state", {})
        self.session_info = self.frontend_state.get("session_info", {})
        
        # 解析状态
        self.variables = self.notebook_state.get("variables", {})
        self.memory = self.notebook_state.get("memory", {})
        self.context = self.notebook_state.get("context", {})
        self.chapters = self.notebook_state.get("chapters", [])
        
        # 同步时间戳
        self.sync_timestamp = datetime.now().isoformat()
    
    def sync_to_agent(self, agent_instance) -> bool:
        """
        将前端状态同步到Agent实例
        
        Args:
            agent_instance: BrainCell或Agent实例
            
        Returns:
            bool: 同步是否成功
        """
        try:
            # 1. 同步基础状态
            self._sync_basic_state(agent_instance)
            
            # 2. 同步Agent配置
            self._sync_agent_config(agent_instance)
            
            # 3. 同步变量系统
            self._sync_variables(agent_instance)
            
            # 4. 同步记忆系统
            self._sync_memory(agent_instance)
            
            # 5. 同步上下文
            self._sync_context(agent_instance)

            # 6. 同步workflow状态（但不存储在agent内部）
            self._sync_workflow_context(agent_instance)

            # 7. 重新初始化FoKn
            self._reinitialize_fokn(agent_instance)
            
            return True
            
        except Exception as e:
            print(f"❌ 前端状态同步失败: {e}")
            return False
    
    def _sync_basic_state(self, agent_instance):
        """同步基础状态"""
        # 清空后端状态，确保无状态
        agent_instance.messages = []
        
        # 设置会话信息
        if hasattr(agent_instance, 'session_id'):
            agent_instance.session_id = self.session_info.get("session_id", "")
        
        # 同步章节信息到上下文
        if self.chapters:
            agent_instance.current_context = agent_instance.current_context or {}
            agent_instance.current_context["chapters"] = self.chapters
            agent_instance.current_context["chapter_count"] = len(self.chapters)
    
    def _sync_agent_config(self, agent_instance):
        """同步Agent配置"""
        # 同步能力配置
        if "enabled_abilities" in self.agent_config:
            agent_instance.enabled_abilities = self.agent_config["enabled_abilities"]
        
        # 同步引擎配置
        if "engine" in self.agent_config:
            agent_instance.engine = self.agent_config["engine"]
        
        # 同步角色配置
        if "role" in self.agent_config and hasattr(agent_instance, 'fokn'):
            agent_instance.fokn.role = self.agent_config["role"]
    
    def _sync_variables(self, agent_instance):
        """同步变量系统"""
        # 完全替换后端变量
        agent_instance.variables = self.variables.copy()
        
        # 如果Agent有variable mixin，也同步到那里
        if hasattr(agent_instance, 'variable_storage'):
            agent_instance.variable_storage = self.variables.copy()
    
    def _sync_memory(self, agent_instance):
        """同步记忆系统"""
        # 完全替换后端记忆
        agent_instance.agent_memory = self.memory.copy()
        
        # 如果有thinking history，也同步
        if hasattr(agent_instance, 'thinking_history'):
            agent_instance.thinking_history = self.memory.get("thinking_history", [])
    
    def _sync_context(self, agent_instance):
        """同步上下文信息"""
        # 完全替换当前上下文
        agent_instance.current_context = self.context.copy()

        # 添加前端同步标记
        agent_instance.current_context["frontend_synced"] = True
        agent_instance.current_context["sync_timestamp"] = self.sync_timestamp

    def _sync_workflow_context(self, agent_instance):
        """
        同步workflow上下文信息到agent（仅作为执行上下文，不存储状态）

        注意：Workflow状态存储在前端，Agent只接收当前执行上下文
        """
        if not self.workflow_state:
            return

        # 将workflow上下文添加到agent的当前上下文中（临时使用）
        if not hasattr(agent_instance, 'current_context'):
            agent_instance.current_context = {}

        # 添加当前workflow位置信息（仅供执行时参考）
        agent_instance.current_context["workflow_context"] = {
            "current_chapter_id": self.workflow_state.get("current_chapter_id"),
            "current_section_id": self.workflow_state.get("current_section_id"),
            "workflow_type": self.workflow_state.get("dynamic_workflow", {}).get("workflow_type", "default"),
            "note": "这是执行上下文，不是状态存储"
        }

        # 从WorkflowManager获取当前章节的全局定义信息
        try:
            from .workflow_manager import WorkflowManager
            current_chapter_id = self.workflow_state.get("current_chapter_id")
            if current_chapter_id:
                chapter_info = WorkflowManager.AVAILABLE_CHAPTERS.get(current_chapter_id, {})
                agent_instance.current_context["current_chapter_info"] = {
                    "name": chapter_info.get("name", ""),
                    "description": chapter_info.get("description", ""),
                    "available_sections": chapter_info.get("sections", [])
                }
        except ImportError:
            pass
    
    def _reinitialize_fokn(self, agent_instance):
        """重新初始化FoKn系统"""
        if hasattr(agent_instance, 'fokn') and hasattr(agent_instance, '_setup_fokn_integration'):
            # 重新设置FoKn集成
            agent_instance._setup_fokn_integration()
            
            # 应用自定义格式
            if "custom_formats" in self.agent_config:
                for format_str in self.agent_config["custom_formats"]:
                    agent_instance.fokn.add_output_format(format_str)
    
    def generate_sync_report(self) -> Dict[str, Any]:
        """生成同步报告"""
        return {
            "sync_timestamp": self.sync_timestamp,
            "synced_data": {
                "variables_count": len(self.variables),
                "memory_keys": list(self.memory.keys()),
                "context_keys": list(self.context.keys()),
                "chapters_count": len(self.chapters),
                "enabled_abilities": self.agent_config.get("enabled_abilities", []),
                "agent_role": self.agent_config.get("role", ""),
                "engine": self.agent_config.get("engine", "")
            },
            "session_info": self.session_info,
            "status": "success"
        }
    
    def extract_frontend_operations(self, behaviors: List) -> List[Dict[str, Any]]:
        """
        从Behavior列表提取前端操作JSON
        
        Args:
            behaviors: Behavior对象列表
            
        Returns:
            List[Dict]: 前端操作JSON列表
        """
        operations = []
        
        for behavior in behaviors:
            if hasattr(behavior, 'actions'):
                for action in behavior.actions:
                    # 转换为前端操作JSON
                    frontend_action = self._convert_to_frontend_action(action)
                    if frontend_action:
                        operations.append(frontend_action)
        
        return operations
    
    def _convert_to_frontend_action(self, action: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """将后端Action转换为前端操作JSON"""
        action_type = action.get("action", "")
        content = action.get("content", "")
        attributes = action.get("attributes", {})
        
        # 映射后端action到前端操作
        action_mapping = {
            "new_chapter": {
                "action": "new_chapter",
                "data": {"title": content}
            },
            "add_text": {
                "action": "add_text", 
                "data": {"content": content}
            },
            "add_code": {
                "action": "add_code",
                "data": {
                    "code": content,
                    "language": attributes.get("language", "python")
                }
            },
            "call_execute": {
                "action": "exec_code",
                "data": {"cell_id": attributes.get("event", "")}
            },
            "set_variable": {
                "action": "set_variable",
                "data": {
                    "name": attributes.get("variable", ""),
                    "value": attributes.get("value", content),
                    "type": attributes.get("type", "str")
                }
            },
            "get_variable": {
                "action": "get_variable",
                "data": {
                    "name": attributes.get("variable", ""),
                    "default": attributes.get("default", None)
                }
            }
        }
        
        if action_type in action_mapping:
            frontend_action = action_mapping[action_type].copy()
            frontend_action["timestamp"] = datetime.now().isoformat()
            return frontend_action
        
        # 通用转换
        return {
            "action": action_type,
            "data": {"content": content, **attributes},
            "timestamp": datetime.now().isoformat()
        }
    
    def create_state_snapshot(self) -> Dict[str, Any]:
        """创建当前状态快照"""
        return {
            "snapshot_id": f"snapshot_{int(datetime.now().timestamp())}",
            "timestamp": self.sync_timestamp,
            "frontend_state": self.frontend_state,
            "parsed_state": {
                "variables": self.variables,
                "memory": self.memory,
                "context": self.context,
                "chapters": self.chapters,
                "agent_config": self.agent_config
            }
        }


def create_frontend_sync(frontend_state: Dict[str, Any]) -> FrontendStateSync:
    """
    创建前端状态同步器
    
    Args:
        frontend_state: 前端传来的完整状态
        
    Returns:
        FrontendStateSync: 状态同步器实例
    """
    return FrontendStateSync(frontend_state)


def sync_frontend_to_agent(agent_instance, frontend_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    便捷函数：将前端状态同步到Agent
    
    Args:
        agent_instance: Agent实例
        frontend_state: 前端状态
        
    Returns:
        Dict: 同步结果报告
    """
    sync_manager = create_frontend_sync(frontend_state)
    success = sync_manager.sync_to_agent(agent_instance)
    
    if success:
        return sync_manager.generate_sync_report()
    else:
        return {
            "status": "failed",
            "timestamp": datetime.now().isoformat(),
            "error": "Failed to sync frontend state to agent"
        }
