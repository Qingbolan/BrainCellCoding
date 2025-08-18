#!/usr/bin/env python3
"""
Agent装饰器系统
提供简洁的装饰器配置功能，支持Agent的能力管理和格式覆盖
"""

from functools import wraps
from typing import List


# ==================== Agent配置装饰器 ====================

def agent_config(**config):
    """
    Agent配置装饰器 - 一行配置所有属性
    
    Args:
        enabled_abilities: 启用的能力列表
        engine: AI引擎 ('gpt-4o', 'gpt-4o-mini', etc.)
        role: Agent角色描述
        api_key: API密钥
        base_url: API基础URL
    
    Usage:
        @agent_config(enabled_abilities=['documentation'], engine='gpt-4o', role='文档专家')
        class DocAgent(BrainCell):
            pass
    """
    def decorator(cls):
        original_init = cls.__init__
        
        def new_init(self, **kwargs):
            # 提取BrainCell支持的参数
            brain_params = {}
            for key in ['enabled_abilities', 'engine', 'api_key', 'base_url']:
                if key in config:
                    brain_params[key] = config[key]
            
            # 合并用户参数，用户参数优先
            final_params = {**brain_params, **kwargs}
            original_init(self, **final_params)
            
            # 应用额外配置
            if 'role' in config:
                self.fokn.role = config['role']
        
        cls.__init__ = new_init
        return cls
    return decorator


# ==================== 能力检查装饰器 ====================

def requires(*abilities):
    """
    能力要求装饰器 - 自动检查方法执行权限
    
    Args:
        *abilities: 需要的能力列表
    
    Usage:
        @requires('code_generation', 'variable_management')
        def advanced_coding(self):
            pass
    """
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            missing = [a for a in abilities if not self._has_ability(a)]
            if missing:
                raise ValueError(f"方法 '{func.__name__}' 需要能力: {missing}")
            return func(self, *args, **kwargs)
        return wrapper
    return decorator


# ==================== 格式管理装饰器 ====================

def format_replace(ability: str):
    """
    格式替换装饰器 - 替换默认XML格式

    Args:
        ability: 能力名称

    Usage:
        @format_replace('agent_communication')
        def custom_formats(self):
            return ["- <msg to=\"agent\">message</msg>"]
    """
    def decorator(func):
        func._format_ability = ability
        func._format_action = "replace"
        func._is_format_override = True
        return func
    return decorator


def format_add(ability: str):
    """
    格式添加装饰器 - 添加额外XML格式

    Args:
        ability: 能力名称

    Usage:
        @format_add('documentation')
        def extra_formats(self):
            return ["- <add-image>image description</add-image>"]
    """
    def decorator(func):
        func._format_ability = ability
        func._format_action = "add"
        func._is_format_override = True
        return func
    return decorator


def format_remove(ability: str):
    """
    格式移除装饰器 - 移除指定XML格式

    Args:
        ability: 能力名称

    Usage:
        @format_remove('agent_communication')
        def unwanted_formats(self):
            return ["- <ask-for-help>...</ask-for-help>"]
    """
    def decorator(func):
        func._format_ability = ability
        func._format_action = "remove"
        func._is_format_override = True
        return func
    return decorator


# ==================== 思考方向限制装饰器 ====================

def thinking_scope(*allowed_subtags):
    """
    思考方向限制装饰器 - 限制Agent可以使用的思考子标签

    Args:
        *allowed_subtags: 允许的思考子标签列表

    Usage:
        @thinking_scope('analysis', 'insight', 'goal')
        class FocusedAgent(BrainCell):
            pass  # 只能使用analysis, insight, goal子标签思考
    """
    def decorator(cls):
        cls._thinking_allowed_subtags = list(allowed_subtags)
        cls._has_thinking_scope = True
        return cls
    return decorator


def thinking_rules(**rules):
    """
    思考规则装饰器 - 为特定思考子标签添加规则

    Args:
        **rules: 思考规则字典，key为子标签名，value为规则描述

    Usage:
        @thinking_rules(
            analysis="Focus on data and facts only",
            insight="Must relate to user goals",
            goal="Should be specific and measurable"
        )
        class RuleBasedAgent(BrainCell):
            pass
    """
    def decorator(cls):
        cls._thinking_rules = rules
        cls._has_thinking_rules = True
        return cls
    return decorator


# ==================== 能力扩展装饰器 ====================

def extend_abilities(**ability_extensions):
    """
    能力扩展装饰器 - 为BrainCell添加扩展能力

    Args:
        **ability_extensions: 扩展能力字典，key为能力名，value为能力描述

    Usage:
        @extend_abilities(
            image_generation="Generate images and visual content",
            video_generation="Create video content",
            custom_ability="Custom functionality"
        )
        class ExtendedAgent(BrainCell):
            pass
    """
    def decorator(cls):
        cls._extended_abilities = ability_extensions
        cls._has_extended_abilities = True
        return cls
    return decorator


def ability_formats(ability_name, formats):
    """
    能力格式装饰器 - 为扩展能力定义XML格式

    Args:
        ability_name: 能力名称
        formats: 格式列表或格式定义函数

    Usage:
        @ability_formats('image_generation', [
            "- <draw-image>image description</draw-image>",
            "- <generate-visual>visual content</generate-visual>"
        ])
        class ImageAgent(BrainCell):
            pass
    """
    def decorator(cls):
        if not hasattr(cls, '_ability_formats'):
            cls._ability_formats = {}
        cls._ability_formats[ability_name] = formats
        return cls
    return decorator


# ==================== 格式覆盖处理逻辑 ====================

class FormatOverrideManager:
    """格式覆盖管理器 - 处理装饰器定义的格式覆盖和思考限制"""

    @staticmethod
    def apply_format_overrides(agent_instance, formats: List[str]) -> List[str]:
        """
        应用格式覆盖装饰器

        Args:
            agent_instance: Agent实例
            formats: 原始格式列表

        Returns:
            List[str]: 应用覆盖后的格式列表
        """
        # 收集所有格式覆盖方法
        format_overrides = {}

        for method_name in dir(agent_instance):
            method = getattr(agent_instance, method_name)
            if callable(method) and hasattr(method, '_is_format_override'):
                ability = method._format_ability
                action = method._format_action

                if ability not in format_overrides:
                    format_overrides[ability] = []

                try:
                    # 调用方法获取格式
                    new_formats = method()
                    format_overrides[ability].append({
                        'action': action,
                        'method': method,
                        'formats': new_formats if isinstance(new_formats, list) else []
                    })
                except Exception as e:
                    print(f"Warning: Failed to call format override method {method_name}: {e}")

        # 应用格式覆盖
        final_formats = formats.copy()

        for ability, overrides in format_overrides.items():
            if agent_instance._has_ability(ability):
                for override in overrides:
                    action = override['action']
                    new_formats = override['formats']

                    if action == 'replace':
                        # 获取能力关键词映射
                        ability_keywords = getattr(agent_instance, '_get_ability_keywords', lambda: {})()
                        # 移除该能力的所有现有格式
                        final_formats = [f for f in final_formats if not FormatOverrideManager._is_ability_format(f, ability, ability_keywords)]
                        # 添加新格式
                        final_formats.extend(new_formats)
                    elif action == 'add':
                        # 添加新格式
                        final_formats.extend(new_formats)
                    elif action == 'remove':
                        # 移除指定格式
                        for remove_format in new_formats:
                            if remove_format in final_formats:
                                final_formats.remove(remove_format)

        # 应用思考方向限制
        final_formats = FormatOverrideManager._apply_thinking_scope(agent_instance, final_formats)

        # 应用扩展能力格式
        final_formats = FormatOverrideManager._apply_extended_ability_formats(agent_instance, final_formats)

        return final_formats
    
    @staticmethod
    def _is_ability_format(format_str: str, ability: str, ability_keywords: dict = None) -> bool:
        """
        检查格式字符串是否属于特定能力

        Args:
            format_str: 格式字符串
            ability: 能力名称
            ability_keywords: 能力关键词映射 (从BrainCell传入)

        Returns:
            bool: 是否属于该能力
        """
        if ability_keywords is None:
            ability_keywords = {}

        keywords = ability_keywords.get(ability, [])
        return any(keyword in format_str for keyword in keywords)

    @staticmethod
    def _apply_thinking_scope(agent_instance, formats: List[str]) -> List[str]:
        """
        应用思考方向限制

        Args:
            agent_instance: Agent实例
            formats: 格式列表

        Returns:
            List[str]: 应用思考限制后的格式列表
        """
        # 检查是否有思考方向限制
        if not hasattr(agent_instance.__class__, '_has_thinking_scope'):
            return formats

        allowed_subtags = getattr(agent_instance.__class__, '_thinking_allowed_subtags', [])
        thinking_rules = getattr(agent_instance.__class__, '_thinking_rules', {})

        # 找到思考相关的格式并替换
        final_formats = []
        thinking_formats_added = False

        for format_str in formats:
            if '<think>' in format_str or 'thinking' in format_str.lower():
                # 这是思考相关的格式，只添加一次自定义格式
                if not thinking_formats_added and agent_instance._has_ability('advanced_thinking'):
                    # 从BrainCell获取默认的子标签描述
                    subtag_descriptions = getattr(agent_instance, '_get_thinking_subtag_descriptions', lambda: {})()
                    custom_thinking_formats = FormatOverrideManager._generate_limited_thinking_formats(
                        allowed_subtags, thinking_rules, subtag_descriptions
                    )
                    final_formats.extend(custom_thinking_formats)
                    thinking_formats_added = True
                # 跳过原始的思考格式
                continue
            else:
                # 非思考格式，保留
                final_formats.append(format_str)

        return final_formats

    @staticmethod
    def _generate_limited_thinking_formats(allowed_subtags: List[str], rules: dict, subtag_descriptions: dict) -> List[str]:
        """
        生成限制的思考格式

        Args:
            allowed_subtags: 允许的子标签列表
            rules: 思考规则字典
            subtag_descriptions: 子标签描述字典 (从BrainCell传入)

        Returns:
            List[str]: 限制的思考格式列表
        """
        if not allowed_subtags:
            return ["- <think>Internal reasoning (no specific subtags allowed)</think>"]

        formats = ["- <think>Internal agent reasoning - must use specific sub-tags:</think>"]

        for subtag in allowed_subtags:
            description = subtag_descriptions.get(subtag, f'{subtag} thoughts')
            rule_suffix = ""

            # 添加特定规则
            if subtag in rules:
                rule_suffix = f" - {rules[subtag]}"

            formats.append(f"  - <think><{subtag}>{description}{rule_suffix}</{subtag}></think>")

        return formats

    @staticmethod
    def _apply_extended_ability_formats(agent_instance, formats: List[str]) -> List[str]:
        """
        应用扩展能力格式

        Args:
            agent_instance: Agent实例
            formats: 格式列表

        Returns:
            List[str]: 应用扩展能力格式后的列表
        """
        # 检查是否有扩展能力
        if not hasattr(agent_instance.__class__, '_has_extended_abilities'):
            return formats

        extended_abilities = getattr(agent_instance.__class__, '_extended_abilities', {})
        ability_formats = getattr(agent_instance.__class__, '_ability_formats', {})

        final_formats = formats.copy()

        # 为每个扩展能力添加格式
        for ability_name in extended_abilities:
            if ability_name in ability_formats:
                # 使用自定义格式 (替换默认格式)
                custom_formats = ability_formats[ability_name]
                if callable(custom_formats):
                    try:
                        custom_formats = custom_formats()
                    except:
                        custom_formats = []

                if isinstance(custom_formats, list):
                    final_formats.extend(custom_formats)
            else:
                # 使用默认格式
                default_formats = FormatOverrideManager._get_default_extended_ability_formats(ability_name)
                final_formats.extend(default_formats)

        return final_formats

    @staticmethod
    def _get_default_extended_ability_formats(ability_name: str) -> List[str]:
        """
        获取扩展能力的默认格式

        Args:
            ability_name: 能力名称

        Returns:
            List[str]: 默认格式列表
        """
        default_formats = {
            'image_generation': [
                "- <draw-image>image description</draw-image>",
                "- <generate-visual>visual content description</generate-visual>"
            ],
            'video_generation': [
                "- <create-video>video description</create-video>",
                "- <generate-video>video content description</generate-video>"
            ]
        }

        return default_formats.get(ability_name, [f"- <{ability_name.replace('_', '-')}>content</{ability_name.replace('_', '-')}>"])


# ==================== 装饰器工具函数 ====================

def get_decorator_info(agent_instance) -> dict:
    """
    获取Agent实例中所有装饰器的信息
    
    Args:
        agent_instance: Agent实例
        
    Returns:
        dict: 装饰器信息
    """
    decorator_info = {
        "ability_required_methods": [],
        "format_overrides": [],
        "class_configuration": {}
    }
    
    # 检查类配置装饰器
    for attr_name in dir(agent_instance.__class__):
        if attr_name.startswith('_decorator_'):
            key = attr_name.replace('_decorator_', '')
            decorator_info["class_configuration"][key] = getattr(agent_instance.__class__, attr_name)
    
    # 检查方法装饰器
    for method_name in dir(agent_instance):
        method = getattr(agent_instance, method_name)
        if callable(method):
            # 检查能力要求装饰器
            if hasattr(method, '__wrapped__'):
                # 这是一个被装饰的方法，检查是否是requires装饰器
                decorator_info["ability_required_methods"].append({
                    "method": method_name,
                    "is_decorated": True
                })
            
            # 检查格式覆盖装饰器
            if hasattr(method, '_is_format_override'):
                decorator_info["format_overrides"].append({
                    "method": method_name,
                    "ability": method._format_ability,
                    "action": method._format_action
                })
    
    return decorator_info
