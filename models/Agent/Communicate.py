#!/usr/bin/env python3
"""
Agent Communication模块
负责Agent间的通信处理
"""

from typing import Any, Dict
from datetime import datetime


class CommunicationMixin:
    """Communication处理混入类"""

    def process_communication(self, target_agent: str, message: str) -> Dict[str, Any]:
        """处理发送给其他agent的通信"""
        communication_data = {
            "timestamp": self._get_current_timestamp(),
            "from_agent": "BrainCell",
            "to_agent": target_agent,
            "message": message,
            "type": "communication"
        }

        # 添加到通信历史
        self.communication_history.append(communication_data)

        # 根据目标agent类型处理
        if target_agent == "text-to-image":
            return self._handle_image_agent_communication(message, communication_data)
        elif target_agent == "text-to-video":
            return self._handle_video_agent_communication(message, communication_data)
        else:
            return self._handle_generic_agent_communication(target_agent, message, communication_data)

    def process_help_request(self, target_agent: str, help_message: str) -> Dict[str, Any]:
        """处理向其他agent请求帮助"""
        help_data = {
            "timestamp": self._get_current_timestamp(),
            "from_agent": "BrainCell",
            "to_agent": target_agent,
            "message": help_message,
            "type": "help_request"
        }

        # 添加到通信历史
        self.communication_history.append(help_data)

        # 根据目标agent类型处理帮助请求
        if target_agent == "text-to-image":
            return self._handle_image_agent_help(help_message, help_data)
        elif target_agent == "text-to-video":
            return self._handle_video_agent_help(help_message, help_data)
        else:
            return self._handle_generic_agent_help(target_agent, help_message, help_data)

    def receive_communication(self, from_agent: str, message: str, message_type: str = "communication") -> Dict[str, Any]:
        """接收来自其他agent的通信"""
        received_data = {
            "timestamp": self._get_current_timestamp(),
            "from_agent": from_agent,
            "to_agent": "BrainCell",
            "message": message,
            "type": f"received_{message_type}"
        }

        # 添加到通信历史
        self.communication_history.append(received_data)

        # 处理接收到的消息
        response = self._process_received_message(from_agent, message, message_type)

        return {
            "received": received_data,
            "response": response
        }

    def _handle_image_agent_communication(self, message: str, comm_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理与图像生成agent的通信"""
        return {
            "action": "forward_to_image_agent",
            "payload": {
                "prompt": message,
                "agent": "text-to-image",
                "communication_data": comm_data
            }
        }

    def _handle_video_agent_communication(self, message: str, comm_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理与视频生成agent的通信"""
        return {
            "action": "forward_to_video_agent",
            "payload": {
                "prompt": message,
                "agent": "text-to-video",
                "communication_data": comm_data
            }
        }

    def _handle_generic_agent_communication(self, target_agent: str, message: str, comm_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理与通用agent的通信"""
        return {
            "action": "forward_to_agent",
            "payload": {
                "target_agent": target_agent,
                "message": message,
                "communication_data": comm_data
            }
        }

    def _handle_image_agent_help(self, help_message: str, help_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理向图像agent请求帮助"""
        return {
            "action": "request_image_help",
            "payload": {
                "help_request": help_message,
                "agent": "text-to-image",
                "help_data": help_data
            }
        }

    def _handle_video_agent_help(self, help_message: str, help_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理向视频agent请求帮助"""
        return {
            "action": "request_video_help",
            "payload": {
                "help_request": help_message,
                "agent": "text-to-video",
                "help_data": help_data
            }
        }

    def _handle_generic_agent_help(self, target_agent: str, help_message: str, help_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理向通用agent请求帮助"""
        return {
            "action": "request_agent_help",
            "payload": {
                "target_agent": target_agent,
                "help_request": help_message,
                "help_data": help_data
            }
        }

    def _process_received_message(self, from_agent: str, message: str, message_type: str) -> Dict[str, Any]:
        """处理接收到的消息"""
        # 根据消息类型和来源agent处理
        if message_type == "help_request":
            return self._generate_help_response(from_agent, message)
        elif message_type == "communication":
            return self._generate_communication_response(from_agent, message)
        else:
            return self._generate_generic_response(from_agent, message, message_type)

    def _generate_help_response(self, from_agent: str, help_request: str) -> Dict[str, Any]:
        """生成帮助响应"""
        return {
            "type": "help_response",
            "to_agent": from_agent,
            "response": f"Received help request: {help_request}. Processing and will respond accordingly."
        }

    def _generate_communication_response(self, from_agent: str, message: str) -> Dict[str, Any]:
        """生成通信响应"""
        return {
            "type": "communication_response",
            "to_agent": from_agent,
            "response": f"Received message: {message}. Acknowledged and processed."
        }

    def _generate_generic_response(self, from_agent: str, message: str, message_type: str) -> Dict[str, Any]:
        """生成通用响应"""
        return {
            "type": "generic_response",
            "to_agent": from_agent,
            "response": f"Received {message_type} from {from_agent}: {message}"
        }

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()