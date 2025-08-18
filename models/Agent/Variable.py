#!/usr/bin/env python3
"""
Agent Variable管理模块
负责变量的创建、读取、更新、删除，以及与FoKn的集成
"""

from typing import Any, Dict, List
from datetime import datetime


class VariableMixin:
    """Variable管理混入类"""
    
    def __init__(self):
        """初始化Variable系统"""
        # 初始化变量历史追踪（FoKn处理存储，我们只追踪操作历史）
        self.variable_history = []
    
    def _setup_variable_integration(self):
        """根据Agent能力设置variable系统集成到FoKn"""
        # 只有具备variable_management能力时才添加策略和规则
        if hasattr(self, '_has_ability') and self._has_ability('variable_management'):
            # 设置variable相关策略
            variable_policies = [
                "Use <get-variable> and <set-variable> tags to manage variables",
                "Always specify variable type when setting variables",
                "Use meaningful variable names that describe their purpose",
                "Store intermediate results in variables for reuse",
                "Keep track of variable changes for debugging"
            ]

            for policy in variable_policies:
                self.fokn.add_policy(policy)

            # 设置variable处理指导
            variable_guidance = [
                "Use <get-variable variable=\"name\" default=\"value\"/> to retrieve variables",
                "Use <set-variable variable=\"name\" value=\"value\" type=\"str\"/> to store variables",
                "Supported types: str, int, float, bool, list, dict",
                "Always provide default values when getting variables",
                "Variable names should be descriptive and follow naming conventions"
            ]

            for guidance in variable_guidance:
                self.fokn.add_rule(guidance)
    
    def set_variable(self, name: str, value: Any, var_type: str = "auto") -> Dict[str, Any]:
        """设置变量（使用FoKn的variable系统）"""
        # 自动推断类型
        if var_type == "auto":
            if isinstance(value, bool):  # 布尔值要在int之前检查，因为bool是int的子类
                var_type = "bool"
            elif isinstance(value, int):
                var_type = "int"
            elif isinstance(value, float):
                var_type = "float"
            elif isinstance(value, str):
                var_type = "str"
            elif isinstance(value, list):
                var_type = "list"
            elif isinstance(value, dict):
                var_type = "dict"
            else:
                var_type = "str"
                value = str(value)
        
        # 类型转换
        try:
            if var_type == "str":
                converted_value = str(value)
            elif var_type == "int":
                converted_value = int(value)
            elif var_type == "float":
                converted_value = float(value)
            elif var_type == "bool":
                converted_value = bool(value) if not isinstance(value, str) else value.lower() in ['true', '1', 'yes', 'on']
            elif var_type == "list":
                converted_value = list(value) if not isinstance(value, list) else value
            elif var_type == "dict":
                converted_value = dict(value) if not isinstance(value, dict) else value
            else:
                converted_value = str(value)
                var_type = "str"
        except (ValueError, TypeError) as e:
            return {
                "action": "variable_error",
                "error": f"Type conversion failed: {str(e)}",
                "variable": name,
                "value": value,
                "type": var_type
            }
        
        # 获取旧值（从FoKn）
        old_value = self.fokn.get_variable(name) if self.fokn.has_variable(name) else None
        
        # 使用FoKn存储变量
        self.fokn.add_variable(name, converted_value, f"Type: {var_type}", var_type)
        
        # 记录变量变更历史
        change_record = {
            "timestamp": self._get_current_timestamp(),
            "action": "set",
            "variable": name,
            "old_value": old_value,
            "new_value": converted_value,
            "old_type": "unknown",  # FoKn不直接存储旧类型
            "new_type": var_type
        }
        self.variable_history.append(change_record)
        
        return {
            "action": "variable_set",
            "variable": name,
            "value": converted_value,
            "type": var_type,
            "previous_value": old_value,
            "change_record": change_record
        }
    
    def get_variable(self, name: str, default: Any = None) -> Dict[str, Any]:
        """获取变量（使用FoKn的variable系统）"""
        if self.fokn.has_variable(name):
            # FoKn返回的是实际值，不是字典结构
            value = self.fokn.get_variable(name)
            
            # 推断类型
            if isinstance(value, bool):
                var_type = "bool"
            elif isinstance(value, int):
                var_type = "int"
            elif isinstance(value, float):
                var_type = "float"
            elif isinstance(value, str):
                var_type = "str"
            elif isinstance(value, list):
                var_type = "list"
            elif isinstance(value, dict):
                var_type = "dict"
            else:
                var_type = "unknown"
            
            # 记录访问历史
            access_record = {
                "timestamp": self._get_current_timestamp(),
                "action": "get",
                "variable": name,
                "value": value,
                "type": var_type
            }
            self.variable_history.append(access_record)
            
            return {
                "action": "variable_retrieved",
                "variable": name,
                "value": value,
                "type": var_type,
                "found": True,
                "access_record": access_record
            }
        else:
            # 变量不存在，返回默认值
            access_record = {
                "timestamp": self._get_current_timestamp(),
                "action": "get_default",
                "variable": name,
                "default_value": default,
                "found": False
            }
            self.variable_history.append(access_record)
            
            return {
                "action": "variable_default",
                "variable": name,
                "value": default,
                "type": type(default).__name__ if default is not None else "None",
                "found": False,
                "access_record": access_record
            }
    
    def delete_variable(self, name: str) -> Dict[str, Any]:
        """删除变量（从FoKn）"""
        if self.fokn.has_variable(name):
            old_value = self.fokn.get_variable(name)
            
            # FoKn没有直接的删除方法，我们可以设置为None或使用其他方式
            # 这里我们记录删除操作但保留在FoKn中（设为None）
            self.fokn.update_variable(name, None)
            
            # 记录删除历史
            delete_record = {
                "timestamp": self._get_current_timestamp(),
                "action": "delete",
                "variable": name,
                "deleted_value": old_value,
                "deleted_type": "unknown"
            }
            self.variable_history.append(delete_record)
            
            return {
                "action": "variable_deleted",
                "variable": name,
                "deleted_value": old_value,
                "deleted_type": "unknown",
                "delete_record": delete_record
            }
        else:
            return {
                "action": "variable_not_found",
                "variable": name,
                "error": f"Variable '{name}' does not exist"
            }
    
    def list_variables(self) -> Dict[str, Any]:
        """列出所有变量（从FoKn）"""
        all_variables = self.fokn.get_all_variables()
        variable_list = []
        
        for name, var_data in all_variables.items():
            # FoKn存储的是字典结构，需要提取实际值
            if isinstance(var_data, dict) and 'value' in var_data:
                actual_value = var_data['value']
                stored_type = var_data.get('type', 'unknown')
                
                # 跳过值为None的变量（被删除的）
                if actual_value is None:
                    continue
                
                variable_list.append({
                    "name": name,
                    "value": actual_value,
                    "type": stored_type,
                    "value_preview": str(actual_value)[:100] + "..." if len(str(actual_value)) > 100 else str(actual_value)
                })
            else:
                # 如果不是预期的字典结构，直接使用值
                if var_data is None:
                    continue
                    
                # 推断类型
                if isinstance(var_data, bool):
                    var_type = "bool"
                elif isinstance(var_data, int):
                    var_type = "int"
                elif isinstance(var_data, float):
                    var_type = "float"
                elif isinstance(var_data, str):
                    var_type = "str"
                elif isinstance(var_data, list):
                    var_type = "list"
                elif isinstance(var_data, dict):
                    var_type = "dict"
                else:
                    var_type = "unknown"
                
                variable_list.append({
                    "name": name,
                    "value": var_data,
                    "type": var_type,
                    "value_preview": str(var_data)[:100] + "..." if len(str(var_data)) > 100 else str(var_data)
                })
        
        return {
            "action": "variables_listed",
            "count": len(variable_list),
            "variables": variable_list
        }
    
    def clear_variables(self) -> Dict[str, Any]:
        """清空所有变量（在FoKn中设为None）"""
        all_variables = self.fokn.get_all_variables()
        cleared_variables = []
        
        # 将所有变量设为None（表示删除）
        for name, value in all_variables.items():
            if isinstance(value, dict) and value.get('value') is not None:
                cleared_variables.append(name)
                self.fokn.update_variable(name, None)
            elif value is not None and not isinstance(value, dict):
                cleared_variables.append(name)
                self.fokn.update_variable(name, None)
        
        cleared_count = len(cleared_variables)
        
        # 记录清空操作
        clear_record = {
            "timestamp": self._get_current_timestamp(),
            "action": "clear_all",
            "cleared_variables": cleared_variables,
            "cleared_count": cleared_count
        }
        self.variable_history.append(clear_record)
        
        return {
            "action": "variables_cleared",
            "cleared_count": cleared_count,
            "cleared_variables": cleared_variables,
            "clear_record": clear_record
        }
    
    def get_variable_history(self, variable_name: str = None, limit: int = 10) -> Dict[str, Any]:
        """获取变量操作历史"""
        if variable_name:
            # 获取特定变量的历史
            filtered_history = [
                record for record in self.variable_history 
                if record.get("variable") == variable_name
            ]
        else:
            # 获取所有变量的历史
            filtered_history = self.variable_history
        
        # 限制返回数量
        recent_history = filtered_history[-limit:] if limit > 0 else filtered_history
        
        return {
            "action": "variable_history_retrieved",
            "variable_name": variable_name,
            "total_records": len(filtered_history),
            "returned_records": len(recent_history),
            "history": recent_history
        }
    
    def get_variable_summary(self) -> Dict[str, Any]:
        """获取变量系统摘要（从FoKn）"""
        all_variables = self.fokn.get_all_variables()
        
        type_counts = {}
        variable_names = []
        active_count = 0
        
        for name, var_data in all_variables.items():
            # 处理FoKn的字典结构
            if isinstance(var_data, dict) and 'value' in var_data:
                actual_value = var_data['value']
                stored_type = var_data.get('type', 'unknown')
                
                # 跳过值为None的变量（被删除的）
                if actual_value is None:
                    continue
                    
                variable_names.append(name)
                active_count += 1
                type_counts[stored_type] = type_counts.get(stored_type, 0) + 1
                
            else:
                # 如果不是预期的字典结构，直接处理值
                if var_data is None:
                    continue
                    
                variable_names.append(name)
                active_count += 1
                
                # 推断类型并统计
                if isinstance(var_data, bool):
                    var_type = "bool"
                elif isinstance(var_data, int):
                    var_type = "int"
                elif isinstance(var_data, float):
                    var_type = "float"
                elif isinstance(var_data, str):
                    var_type = "str"
                elif isinstance(var_data, list):
                    var_type = "list"
                elif isinstance(var_data, dict):
                    var_type = "dict"
                else:
                    var_type = "unknown"
                
                type_counts[var_type] = type_counts.get(var_type, 0) + 1
        
        return {
            "total_variables": active_count,
            "type_distribution": type_counts,
            "variable_names": variable_names,
            "history_records": len(self.variable_history),
            "recent_operations": self.variable_history[-5:] if self.variable_history else []
        }
    
    def process_variable_tag(self, tag_name: str, attributes: Dict[str, str], content: str = "") -> Dict[str, Any]:
        """处理variable相关的XML标签"""
        if tag_name == "set-variable":
            variable_name = attributes.get("variable", "")
            variable_value = attributes.get("value", content)
            variable_type = attributes.get("type", "auto")
            
            if not variable_name:
                return {
                    "action": "variable_error",
                    "error": "Variable name is required for set-variable tag"
                }
            
            return self.set_variable(variable_name, variable_value, variable_type)
        
        elif tag_name == "get-variable":
            variable_name = attributes.get("variable", "")
            default_value = attributes.get("default", None)
            
            if not variable_name:
                return {
                    "action": "variable_error",
                    "error": "Variable name is required for get-variable tag"
                }
            
            return self.get_variable(variable_name, default_value)
        
        else:
            return {
                "action": "variable_error",
                "error": f"Unknown variable tag: {tag_name}"
            }
    
    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        return datetime.now().isoformat()
