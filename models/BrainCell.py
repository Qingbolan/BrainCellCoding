#!/usr/bin/env python3
from models.Agent import Agent
from models.Agent.Decorator import FormatOverrideManager
from typing import Optional, List, Dict, Any
from models.Behavior import Behavior


class BrainCell(Agent):
    """
    BrainCell - 简洁的智能Agent核心类

    特性:
    - 能力限制: 根据enabled_abilities自动优化提示词大小
    - 格式覆盖: 支持自定义XML格式 (通过Decorator模块)
    - 简化配置: 最少参数，最大功能
    - FoKn集成: 完美的知识框架集成

    装饰器使用 (需要从Decorator模块导入):
        from models.Agent.Decorator import agent_config, requires, format_replace

        @agent_config(enabled_abilities=['documentation'], role='专家')
        class MyAgent(BrainCell):
            @requires('documentation')
            def work(self): pass

    直接使用:
        brain = BrainCell(enabled_abilities=['documentation'], engine='gpt-4o')
    """

    # ==================== 默认配置 ====================
    DEFAULT_ENGINE = "gpt-4o-mini"
    DEFAULT_ROLE = "You are a AI assistant can answer any question and write documentation writer behind the easy-notebook."

    # 默认思考子标签描述
    DEFAULT_THINKING_SUBTAG_DESCRIPTIONS = {
        'analysis': 'analyze current situation',
        'insight': 'new understanding or realization',
        'lesson': 'what was learned from this experience',
        'practice': 'effective methods discovered',
        'memory': 'store important information for future reference',
        'user-preference': 'track user preferences and behaviors',
        'goal': 'refine or set new objectives',
        'must-to-do': 'urgent actions that must be taken',
        'should-do': 'recommended next steps',
        'avoid': 'things to stop doing or avoid',
        'risk': 'identify potential concerns',
        'limitation': 'note constraints or limitations'
    }

    # 默认能力关键词映射 (核心能力)
    DEFAULT_ABILITY_KEYWORDS = {
        'agent_communication': ['cummunicate', 'ask-for-help', 'send-message', 'request-help'],
        'code_generation': ['add-code', 'call-execute'],
        'variable_management': ['get-variable', 'set-variable'],
        'memory_management': ['remember'],
        'plan_management': ['update-todo'],
        'advanced_thinking': ['think'],
        'documentation': ['answer', 'update-title', 'new-chapter', 'new-section', 'add-text']
    }

    # 扩展能力关键词映射 (通过装饰器添加)
    EXTENDED_ABILITY_KEYWORDS = {
        'image_generation': ['draw-image', 'generate-image', 'create-visual'],
        'video_generation': ['create-video', 'generate-video', 'make-video']
    }

    def __init__(self,
                 enabled_abilities: Optional[List[str]] = None,
                 engine: str = None,
                 api_key: Optional[str] = None,
                 base_url: Optional[str] = None):
        """
        初始化BrainCell - 简化配置

        Args:
            enabled_abilities: 启用的能力列表
            engine: AI引擎 (默认: gpt-4o-mini)
            api_key: API密钥
            base_url: API基础URL
        """
        # 设置默认值
        engine = engine or self.DEFAULT_ENGINE

        # 保存能力配置
        self.enabled_abilities = enabled_abilities if enabled_abilities is not None else self._get_default_abilities()

        # 调用父类初始化
        super().__init__(
            engine=engine,
            api_key=api_key,
            base_url=base_url
        )

        # 确保messages列表已初始化
        if not hasattr(self, 'messages') or self.messages is None:
            self.messages = []

        # 应用默认配置
        self._apply_default_configurations()

    def _apply_default_configurations(self):
        """应用默认配置 - 简化版本"""
        # 设置默认角色
        if not hasattr(self.fokn, 'role') or not self.fokn.role:
            self.fokn.role = self.DEFAULT_ROLE

    def _get_default_abilities(self) -> List[str]:
        """获取默认能力列表 (核心能力)"""
        return [
            "documentation",
            "code_generation",
            "variable_management",
            "memory_management",
            "plan_management",
            "advanced_thinking",
            "agent_communication"
        ]

    def answer(self, question: str, frontend_state: Dict[str, Any] = None):
        """
        回答问题的主要方法 - 支持前端状态同步

        Args:
            question: 用户提出的问题
            frontend_state: 前端传来的完整状态（包含workflow状态）

        Returns:
            异步生成器，产生流式操作JSON
        """
        # 如果有前端状态，先同步（包括workflow上下文）
        if frontend_state:
            self._sync_from_frontend(frontend_state)

        # 根据workflow上下文调整执行逻辑
        workflow_context = self._get_workflow_context()

        # 生成流式响应，并转换为前端操作JSON
        return self._stream_frontend_operations(question, workflow_context)

    def _get_workflow_context(self) -> Dict[str, Any]:
        """
        获取当前workflow执行上下文

        注意：这不是状态存储，只是从前端同步的执行上下文
        """
        if not hasattr(self, 'current_context'):
            return {}

        return self.current_context.get("workflow_context", {})

    def _sync_from_frontend(self, frontend_state: Dict[str, Any]):
        """
        从前端同步状态到后端

        Args:
            frontend_state: 前端传来的完整状态（包含workflow状态）
        """
        try:
            try:
                from ..interface.frontend_state_sync import FrontendStateSync
            except ImportError:
                from ..interface.frontend_state_sync import FrontendStateSync

            # 创建同步器并执行同步
            sync_manager = FrontendStateSync(frontend_state)
            sync_result = sync_manager.sync_to_agent(self)

            if sync_result:
                print("✅ 前端状态同步成功")
            else:
                print("❌ 前端状态同步失败")

        except ImportError:
            print("⚠️ 前端状态同步模块未找到，跳过同步")
            # 简单的手动同步
            self._manual_sync_frontend_state(frontend_state)

    def _manual_sync_frontend_state(self, frontend_state: Dict[str, Any]):
        """手动同步前端状态（降级方案）"""
        # 同步基础状态
        self.current_context = frontend_state.get("notebook", {}).get("context", {})

        # 同步workflow上下文
        workflow_state = frontend_state.get("workflow_state", {})
        if workflow_state:
            if not hasattr(self, 'current_context'):
                self.current_context = {}

            self.current_context["workflow_context"] = {
                "current_chapter_id": workflow_state.get("current_chapter_id"),
                "current_section_id": workflow_state.get("current_section_id"),
                "workflow_type": workflow_state.get("dynamic_workflow", {}).get("workflow_type", "default"),
                "note": "这是执行上下文，不是状态存储"
            }

    def _stream_frontend_operations(self, question: str, workflow_context: Dict[str, Any] = None):
        """
        生成流式前端操作JSON - 真正的AI响应

        Args:
            question: 用户问题
            workflow_context: 当前workflow执行上下文（不是状态存储）
        """
        try:
            # 直接调用Agent的stream_response方法生成真正的AI响应
            ai_response_stream = self.stream_response(question)

            chunk_count = 0
            action_count = 0
            # 使用Token解析器实时解析AI输出
            for chunk in ai_response_stream:
                chunk_count += 1

                # 检查是否是错误消息
                if chunk.startswith("Error:"):
                    print(f"❌ AI API错误: {chunk}")
                    # 降级到简单响应
                    yield {
                        "action": "add",
                        "data": {"content": f"AI服务暂时不可用，问题: {question}"},
                        "timestamp": self._get_current_timestamp()
                    }
                    return

                actions = self.parse_chunk(chunk)

                if actions:
                    for action in actions:
                        action_count += 1
                        frontend_operation = self._convert_behavior_to_frontend_json(action)
                        if frontend_operation:
                            yield frontend_operation

            # 处理流结束时的未关闭标签
            print(f"🔍 流结束检查: in_tag={self.in_tag}, current_tag={self.current_tag}")
            if self.in_tag and self.current_tag:
                print(f"🔧 处理未关闭的标签: {self.current_tag['name']}")
                # 强制关闭当前标签
                tag_name = self.current_tag['name']
                content_start = self.current_tag['content_start']
                tag_content = self.buffer[content_start:]

                from models.Behavior import Behavior
                final_action = self._create_action_from_tag(Behavior, tag_name, tag_content, self.current_tag['attributes'])
                if final_action:
                    action_count += 1
                    frontend_operation = self._convert_behavior_to_frontend_json(final_action)
                    if frontend_operation:
                        print(f"  {action_count}. {frontend_operation['action']}: {frontend_operation['data']}")
                        yield frontend_operation

                # 重置状态
                self.in_tag = False
                self.current_tag = None
                self.buffer = ""

            print(f"✅ AI响应完成，总共处理了 {chunk_count} 个块")

        except Exception as e:
            import traceback
            traceback.print_exc()
            # 降级到简单响应
            yield {
                "action": "add",
                "data": {"content": f"error to handle request: {question}"},
                "timestamp": self._get_current_timestamp()
            }

    def _convert_behavior_to_frontend_json(self, behavior) -> Dict[str, Any]:
        """
        将Behavior转换为前端操作JSON

        Args:
            behavior: Behavior实例

        Returns:
            Dict: 前端操作JSON
        """
        if hasattr(behavior, 'actions') and behavior.actions:
            latest_action = behavior.actions[-1]

            # 从action中提取数据
            action_type = latest_action.get("action", "add")
            content = latest_action.get("content", "")

            # 根据action类型构建数据
            if action_type == "new_chapter":
                data = {"title": content}
            elif action_type == "new_section":
                data = {"content": content}
            elif action_type == "update_title":
                # update_title使用title字段，不是content字段
                title = latest_action.get("title", content)
                data = {"content": title}
            elif action_type == "add":
                data = {"content": content}
            elif action_type == "finish_thinking":
                # finish_thinking可能没有content，使用默认值
                data = {"content": content or "思考完成"}
            elif action_type == "is_thinking":
                data = {"content": latest_action.get("customText", content)}
            elif action_type == "exec":
                data = {"event": "demo_loops"}
            else:
                data = {"content": content}

            # 转换为前端格式
            frontend_operation = {
                "action": action_type,
                "data": data,
                "timestamp": self._get_current_timestamp()
            }

            return frontend_operation
        else:
            # 直接从behavior对象获取信息
            action_type = "add"
            data = {}

            # 检查behavior的属性来确定action类型和数据
            if hasattr(behavior, 'shotType'):
                print(f"🔍 shotType: {behavior.shotType}")
                if behavior.shotType == 'new_chapter':
                    action_type = "new_chapter"
                    data = {"title": getattr(behavior, 'customText', '')}
                elif behavior.shotType == 'thinking':
                    action_type = "is_thinking"
                    data = {"content": getattr(behavior, 'customText', '')}
                elif behavior.shotType == 'exec':
                    action_type = "exec"
                    data = {"event": getattr(behavior, 'customText', '')}
                else:
                    action_type = "add"
                    data = {"content": getattr(behavior, 'customText', '')}
            else:
                # 默认为添加文本
                data = {"content": getattr(behavior, 'customText', '') or str(behavior)}



            return {
                "action": action_type,
                "data": data,
                "timestamp": self._get_current_timestamp()
            }


    def _extract_simple_action_data(self, action: Dict[str, Any]) -> Dict[str, Any]:
        action_type = action.get('action', 'add_text')
        content = action.get('content', '')
        attributes = action.get('attributes', {})

        if action_type in ['new_chapter', 'new_section']:
            return {'title': content}
        elif action_type == 'add_code':
            return {
                'code': content,
                'language': attributes.get('language', 'python')
            }
        elif action_type == 'set_variable':
            return {
                'variable': attributes.get('variable', ''),
                'value': attributes.get('value', content)
            }
        else:
            return {'content': content}

    def _get_current_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def to_string(self) -> str:
        """生成基于能力限制的智能体指令集"""
        # 使用FoKn系统生成提示词，这样就能使用格式覆盖功能
        return self.fokn.generate_high_quality_prompt()



    # ==================== 核心方法 ====================

    def generate_code(self, description: str) -> str:
        """生成代码"""
        if not self._has_ability('code_generation'):
            raise ValueError("需要 code_generation 能力")
        return f"# {description}\npass"

    def create_chapter(self, title: str, content: str) -> Behavior:
        """创建文档章节"""
        if not self._has_ability('documentation'):
            raise ValueError("需要 documentation 能力")
        step = {"id": "create_chapter", "name": f"创建章节: {title}"}
        behavior = Behavior(step, {})
        behavior.new_chapter(title)
        behavior.add_text(content)
        return behavior

    def get_config_summary(self) -> Dict[str, Any]:
        """获取配置摘要"""
        return {
            "engine": getattr(self, 'engine', self.DEFAULT_ENGINE),
            "role": getattr(self.fokn, 'role', self.DEFAULT_ROLE),
            "enabled_abilities": self.enabled_abilities,
            "prompt_length": len(self.to_string())
        }

    def _apply_format_overrides(self, formats: List[str]) -> List[str]:
        """应用格式覆盖装饰器 - 委托给FormatOverrideManager"""
        return FormatOverrideManager.apply_format_overrides(self, formats)

    def _get_thinking_subtag_descriptions(self) -> Dict[str, str]:
        """获取思考子标签描述 - 提供给Decorator模块使用"""
        return self.DEFAULT_THINKING_SUBTAG_DESCRIPTIONS.copy()

    def _get_ability_keywords(self) -> Dict[str, List[str]]:
        """获取能力关键词映射 - 提供给Decorator模块使用"""
        keywords = self.DEFAULT_ABILITY_KEYWORDS.copy()

        # 添加扩展能力关键词
        if hasattr(self.__class__, '_has_extended_abilities'):
            extended_abilities = getattr(self.__class__, '_extended_abilities', {})
            for ability_name in extended_abilities:
                if ability_name in self.EXTENDED_ABILITY_KEYWORDS:
                    keywords[ability_name] = self.EXTENDED_ABILITY_KEYWORDS[ability_name]

        return keywords

    def _get_extended_abilities(self) -> Dict[str, str]:
        """获取扩展能力列表"""
        if hasattr(self.__class__, '_has_extended_abilities'):
            return getattr(self.__class__, '_extended_abilities', {})
        return {}

    def _has_ability(self, ability: str) -> bool:
        """检查是否具有指定能力 (包括扩展能力)"""
        # 检查核心能力
        if ability in self.enabled_abilities:
            return True

        # 检查扩展能力
        extended_abilities = self._get_extended_abilities()
        return ability in extended_abilities

    def _add_ability_based_formats(self):
        """
        重写父类方法，支持格式覆盖装饰器
        """
        # 调用父类方法获取基础格式
        super()._add_ability_based_formats()

        # 获取当前所有格式
        current_formats = []
        if hasattr(self.fokn, 'output_format_tree') and hasattr(self.fokn.output_format_tree, 'knowledge_items'):
            current_formats = list(self.fokn.output_format_tree.knowledge_items)

        # 应用格式覆盖
        final_formats = self._apply_format_overrides(current_formats)

        # 清空并重新设置格式
        if hasattr(self.fokn, 'output_format_tree'):
            self.fokn.output_format_tree.knowledge_items = []
            for format_str in final_formats:
                self.fokn.add_output_format(format_str)


    def _create_action_from_tag(self, Behavior, tag_name, content, attributes) -> 'Behavior':
        """
        流式输出的核心转换处理器
        将Token解析的XML标签转换为前端操作JSON
        """
        # 创建Behavior实例
        step = {"id": f"{tag_name}_action", "name": f"处理{tag_name}标签"}
        state = {"variables": getattr(self, 'variables', {})}
        behavior = Behavior(step, state)

        # 特殊处理思考标签 - 装载到memory
        if tag_name == "think":
            self._process_thinking_content_to_memory(content)
            # 思考标签生成thinking操作
            behavior.is_thinking(customText=content)
            return behavior

        # 调用Agent的标准标签处理
        return self._handle_standard_tag(behavior, tag_name, content, attributes)

    def _create_tag_start_action(self, tag_name: str, attributes: Dict[str, str]) -> Optional[Behavior]:
        """
        创建标签开始时的action（可选）
        某些标签在开始时就需要创建操作，如代码块
        """
        # 对于大多数标签，不需要开始时的action
        return None

    def _create_tag_content_update(self, tag_name: str, content_delta: str) -> Optional[Behavior]:
        """
        创建标签内容更新的action（可选）
        用于流式更新标签内容
        """
        # 对于大多数标签，不需要内容更新action
        return None

    def _process_thinking_content_to_memory(self, thinking_content: str):
        """
        处理思考内容并装载到memory
        这是思考内容装载的核心逻辑
        """
        # 直接使用我们自己的思考处理逻辑，避免ThinkingMixin的冲突
        thinking_data = {
            'timestamp': self._get_current_timestamp(),
            'content': thinking_content,
            'extracted_insights': {}
        }

        # 提取各种类型的思考内容
        thinking_types = [
            'analysis', 'insight', 'lesson', 'goal', 'risk',
            'memory', 'user-preference', 'practice', 'state'
        ]

        for think_type in thinking_types:
            extracted = self._extract_thinking_type(thinking_content, think_type)
            if extracted:
                thinking_data['extracted_insights'][think_type] = extracted

        # 将处理结果装载到agent_memory
        if not hasattr(self, 'agent_memory'):
            self.agent_memory = {}

        # 装载思考历史
        if 'thinking_history' not in self.agent_memory:
            self.agent_memory['thinking_history'] = []

        self.agent_memory['thinking_history'].append(thinking_data)

        # 装载提取的洞察到对应memory区域
        extracted_insights = thinking_data.get('extracted_insights', {})
        for insight_type, insights in extracted_insights.items():
            self._load_insights_to_memory(insight_type, insights)

    def _extract_thinking_type(self, content: str, think_type: str) -> list:
        """提取特定类型的思考内容"""
        import re
        pattern = f"<{think_type}>(.*?)</{think_type}>"
        matches = re.findall(pattern, content, re.DOTALL)
        return [match.strip() for match in matches if match.strip()]

    def _load_insights_to_memory(self, insight_type: str, insights: list):
        """将洞察装载到对应的memory区域"""
        if not hasattr(self, 'agent_memory'):
            self.agent_memory = {}

        # 根据洞察类型装载到不同的memory区域
        memory_mapping = {
            'analysis': 'analysis_results',
            'insight': 'data_insights',
            'lesson': 'learned_patterns',
            'goal': 'user_intent_observations',
            'risk': 'situation_tracking',
            'memory': 'long_term_memory',
            'user-preference': 'user_preferences'
        }

        memory_key = memory_mapping.get(insight_type, 'general_insights')

        # 确保memory_key对应的是列表
        if memory_key not in self.agent_memory:
            self.agent_memory[memory_key] = []
        elif not isinstance(self.agent_memory[memory_key], list):
            # 如果不是列表，转换为列表
            self.agent_memory[memory_key] = []

        # 装载洞察内容
        for insight in insights:
            self.agent_memory[memory_key].append({
                'type': insight_type,
                'content': insight,
                'timestamp': self._get_current_timestamp()
            })
