#!/usr/bin/env python3
"""
Agent Memory管理模块
负责记忆存储、检索和管理
"""

from typing import Any, Dict, List
from datetime import datetime


class MemoryMixin:
    """Memory管理混入类"""

    def __init__(self):
        """初始化Memory系统"""
        # 初始化memory存储
        if not hasattr(self, 'agent_memory'):
            self.agent_memory = {}
        self.agent_memory = self.agent_memory or {}

    def _setup_memory_and_thinking(self):
        """根据Agent能力设置memory和thinking处理系统"""
        # 初始化memory存储
        if not hasattr(self, 'agent_memory'):
            self.agent_memory = {}
        self.agent_memory = self.agent_memory or {}
        self.thinking_history = []
        self.communication_history = []
        self.plan_history = []

        # 只有具备相应能力时才添加策略和规则
        if hasattr(self, '_has_ability'):
            # 设置memory相关策略（仅当有memory_management能力时）
            if self._has_ability('memory_management'):
                memory_policies = [
                    "Store important insights, lessons, and discoveries in memory for future reference",
                    "Track user preferences and environment settings for consistent behavior",
                    "Maintain a record of effective practices and methods that work well",
                    "Identify and remember limitations, risks, and things to avoid",
                    "Keep track of goals, progress, and next steps for continuity"
                ]

                for policy in memory_policies:
                    self.fokn.add_policy(policy)

            # 设置thinking处理指导（仅当有advanced_thinking能力时）
            if self._has_ability('advanced_thinking'):
                thinking_guidance = [
                    "Always use specific sub-tags within <think> to categorize your thoughts",
                    "Use <analysis> to break down the current situation",
                    "Use <insight> for new understanding or realizations",
                    "Use <lesson> for what was learned from experiences",
                    "Use <practice> for effective methods discovered",
                    "Use <memory> to store important information for future reference",
                    "Use <user-preference> to track user preferences and behaviors",
                    "Use <goal> to refine or set new objectives",
                    "Use <must-to-do> for urgent actions that must be taken",
                    "Use <should-do> for recommended next steps",
                    "Use <avoid> for things to stop doing or avoid",
                    "Use <risk> to identify potential concerns",
                    "Use <limitation> to note constraints or limitations"
                ]

                for guidance in thinking_guidance:
                    self.fokn.add_rule(guidance)

    def get_memory_summary(self) -> Dict[str, Any]:
        """获取memory摘要"""
        return {
            "thinking_history_count": len(self.thinking_history),
            "communication_history_count": len(self.communication_history),
            "plan_history_count": len(self.plan_history),
            "agent_memory_keys": list(self.agent_memory.keys()) if self.agent_memory else [],
            "recent_insights": self._get_recent_insights(),
            "active_todos": self._get_active_todos(),
            "user_preferences": self._get_stored_user_preferences()
        }

    def _get_recent_insights(self) -> List[Dict[str, Any]]:
        """获取最近的insights"""
        recent_thinking = self.thinking_history[-5:] if len(self.thinking_history) > 5 else self.thinking_history
        insights = []

        for thinking in recent_thinking:
            extracted = thinking.get("extracted_insights", {})
            if "insight" in extracted:
                insights.extend(extracted["insight"])
            if "lesson" in extracted:
                insights.extend(extracted["lesson"])

        return insights[-10:]  # 返回最近10个insights

    def _get_active_todos(self) -> List[Dict[str, Any]]:
        """获取活跃的TODOs"""
        if not self.agent_memory or "situation_tracking" not in self.agent_memory:
            return []

        todos = self.agent_memory["situation_tracking"].get("current_todos", [])
        return [todo for todo in todos if todo.get("status") == "pending"]

    def _get_stored_user_preferences(self) -> Dict[str, Any]:
        """获取存储的用户偏好"""
        if not self.agent_memory or "learned_patterns" not in self.agent_memory:
            return {}

        return self.agent_memory["learned_patterns"].get("user_preferences", {})

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()