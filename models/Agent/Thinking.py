#!/usr/bin/env python3
"""
Agent Thinking处理模块
负责思考内容的解析、分类和存储
"""

from typing import Any, Dict, List
import re
from datetime import datetime


class ThinkingMixin:
    """Thinking处理混入类"""

    def process_thinking_content(self, thinking_content: str) -> Dict[str, Any]:
        """处理thinking标签内容，提取并存储各种类型的思考"""
        thinking_data = {
            "timestamp": self._get_current_timestamp(),
            "content": thinking_content,
            "extracted_insights": {}
        }

        # 解析thinking子标签
        thinking_types = [
            "analysis", "insight", "lesson", "practice", "state", "goal",
            "must-to-do", "should-do", "avoid", "remember", "question",
            "risk", "user-preference", "environment-setting", "memory",
            "domain-knowledge", "limitation", "special-instruction"
        ]

        for think_type in thinking_types:
            extracted = self._extract_thinking_type(thinking_content, think_type)
            if extracted:
                thinking_data["extracted_insights"][think_type] = extracted
                # 根据类型存储到相应的memory区域
                self._store_thinking_by_type(think_type, extracted)

        # 添加到thinking历史
        self.thinking_history.append(thinking_data)

        return thinking_data

    def _extract_thinking_type(self, content: str, think_type: str) -> List[str]:
        """从thinking内容中提取特定类型的思考"""
        pattern = f"<{think_type}>(.*?)</{think_type}>"
        matches = re.findall(pattern, content, re.DOTALL)
        return [match.strip() for match in matches if match.strip()]

    def _store_thinking_by_type(self, think_type: str, content_list: List[str]):
        """根据thinking类型存储到相应的memory区域"""
        if not hasattr(self, 'agent_memory'):
            self.agent_memory = {}

        # 确保memory结构存在
        if "learned_patterns" not in self.agent_memory:
            self.agent_memory["learned_patterns"] = {}

        patterns = self.agent_memory["learned_patterns"]

        # 根据类型存储
        if think_type in ["insight", "lesson", "practice"]:
            if "effective_solutions" not in patterns:
                patterns["effective_solutions"] = {}
            for content in content_list:
                patterns["effective_solutions"][think_type] = content

        elif think_type == "user-preference":
            if "user_preferences" not in patterns:
                patterns["user_preferences"] = {}
            for content in content_list:
                patterns["user_preferences"]["discovered"] = content

        elif think_type in ["memory", "remember", "domain-knowledge"]:
            if "domain_knowledge" not in patterns:
                patterns["domain_knowledge"] = []
            patterns["domain_knowledge"].extend(content_list)

        elif think_type in ["avoid", "limitation", "risk"]:
            if "situation_tracking" not in self.agent_memory:
                self.agent_memory["situation_tracking"] = {}
            if "debug_attempts" not in self.agent_memory["situation_tracking"]:
                self.agent_memory["situation_tracking"]["debug_attempts"] = {}
            if "failed_approaches" not in self.agent_memory["situation_tracking"]["debug_attempts"]:
                self.agent_memory["situation_tracking"]["debug_attempts"]["failed_approaches"] = []
            self.agent_memory["situation_tracking"]["debug_attempts"]["failed_approaches"].extend(content_list)

        elif think_type in ["goal", "must-to-do", "should-do"]:
            if "user_intent_observations" not in self.agent_memory:
                self.agent_memory["user_intent_observations"] = {}
            if "stated_goals" not in self.agent_memory["user_intent_observations"]:
                self.agent_memory["user_intent_observations"]["stated_goals"] = []
            self.agent_memory["user_intent_observations"]["stated_goals"].extend(content_list)

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()