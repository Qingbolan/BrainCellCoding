#!/usr/bin/env python3
"""
Agent Plan管理模块
负责计划和TODO的管理
"""

from typing import Any, Dict
from datetime import datetime


class PlanMixin:
    """Plan管理混入类"""

    def process_plan_update(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理plan更新"""
        plan_entry = {
            "timestamp": self._get_current_timestamp(),
            "plan_data": plan_data,
            "status": "active"
        }

        # 添加到plan历史
        self.plan_history.append(plan_entry)

        # 更新agent memory中的计划信息
        if "user_intent_observations" not in self.agent_memory:
            self.agent_memory["user_intent_observations"] = {}

        if "current_plans" not in self.agent_memory["user_intent_observations"]:
            self.agent_memory["user_intent_observations"]["current_plans"] = []

        self.agent_memory["user_intent_observations"]["current_plans"].append(plan_data)

        return {
            "action": "plan_updated",
            "payload": plan_entry
        }

    def process_todo_update(self, action: str, event: str, additional_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """处理TODO更新"""
        todo_data = {
            "timestamp": self._get_current_timestamp(),
            "action": action,
            "event": event,
            "additional_data": additional_data or {},
            "status": "pending" if action == "add" else "completed"
        }

        # 更新agent memory中的TODO信息
        if "situation_tracking" not in self.agent_memory:
            self.agent_memory["situation_tracking"] = {}

        if "current_todos" not in self.agent_memory["situation_tracking"]:
            self.agent_memory["situation_tracking"]["current_todos"] = []

        if action == "add":
            self.agent_memory["situation_tracking"]["current_todos"].append(todo_data)
        elif action == "complete":
            # 标记相应的TODO为完成
            for todo in self.agent_memory["situation_tracking"]["current_todos"]:
                if todo.get("event") == event:
                    todo["status"] = "completed"
                    todo["completed_at"] = self._get_current_timestamp()

        return {
            "action": "todo_updated",
            "payload": todo_data
        }

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()