from typing import Any, Dict, List, Optional
from utils.oracle import Oracle
from models.Token import Token
from models.FoKn import FoKn
from .Ability import ability, AgentAbilityMixin
from .Variable import VariableMixin
from .Memory import MemoryMixin
from .Thinking import ThinkingMixin
from .Communicate import CommunicationMixin
from .Plan import PlanMixin


class Agent(Oracle, Token, AgentAbilityMixin, VariableMixin, MemoryMixin, ThinkingMixin, CommunicationMixin, PlanMixin):
    """
    智能体基类，集成了多个功能模块
    """
    
    def __init__(self, engine: str = "gpt-4o-mini", api_key: str = None, base_url: str = None, 
                 agent_memory: Dict[str, Any] = None, current_context: Dict[str, Any] = None,
                 available_workflows: List[str] = None, workflow_context: str = None):
        """
        初始化智能体
        
        Args:
            engine: 使用的模型引擎
            api_key: API密钥
            base_url: API基础URL
            agent_memory: 智能体记忆
            current_context: 当前上下文
            available_workflows: 可用工作流
            workflow_context: 工作流上下文
        """
        # 初始化基础组件
        Oracle.__init__(self, model=engine, apikey=api_key, base_url=base_url)
        Token.__init__(self)
        AgentAbilityMixin.__init__(self)
        
        # 初始化功能模块Mixins
        VariableMixin.__init__(self)
        MemoryMixin.__init__(self)
        # ThinkingMixin, CommunicationMixin, PlanMixin 不需要显式初始化
        
        # 设置智能体属性
        self.agent_memory = agent_memory or {}
        self.current_context = current_context or {}
        self.available_workflows = available_workflows or []
        self.workflow_context = workflow_context or ""
        
        # 初始化消息列表
        self.messages = []

        # 初始化FoKn框架
        self.fokn = FoKn()

        # 设置FoKn集成
        self._setup_fokn_integration()
    
    def _setup_fokn_integration(self):
        """设置FoKn集成"""
        # 设置基础描述
        self.fokn.set_base_description(
            "You are a AI assistant can answer any question and write documentation writer behind the easy-notebook."
        )
        
        # 设置自定义能力
        self._setup_custom_abilities()
        
        # 设置自定义策略
        self._setup_custom_policies()

        # 设置自定义规则
        self._setup_custom_rules()

        # 设置自定义输出格式
        self._setup_custom_output_formats()
        
        # 设置通信智能体
        self._setup_custom_communication()
        
        # 设置memory和thinking处理
        self._setup_memory_and_thinking()
        
        # 设置variable系统（使用FoKn的variable功能）
        self._setup_variable_integration()
    
    def _setup_custom_abilities(self):
        """根据Agent能力设置自定义能力描述"""
        # 能力到描述的映射
        ability_descriptions = {
            "documentation": "Create and manage documentation",
            "code_generation": "Generate and execute Python code",
            "variable_management": "Manage variables and data",
            "memory_management": "Remember and learn from interactions",
            "plan_management": "Plan Stages and organize tasks",
            "advanced_thinking": "Handle complex reasoning and thinking",
            "agent_communication": "Communicate with other agents",
            "image_generation": "Generate images and visual content",
            "video_generation": "Create video content"
        }

        # 基础能力（所有Agent都有）
        base_abilities = ["Answer questions and provide explanations"]
        for ability in base_abilities:
            self.fokn.add_ability(ability)

        # 根据启用的能力添加相应描述
        for ability_name, description in ability_descriptions.items():
            if self._has_ability(ability_name):
                self.fokn.add_ability(description)
    
    def _setup_custom_policies(self):
        """根据Agent能力设置自定义策略"""
        # 基础策略（所有Agent都有）
        base_policies = [
            "Always provide accurate and helpful responses",
            "Use appropriate XML tags for structured output"
        ]

        # 能力相关的策略
        ability_policies = {
            "advanced_thinking": [
                "Use <think> tags with appropriate sub-tags to categorize your reasoning process",
                "Store important insights, lessons, and discoveries in memory for future reference",
                "Track user preferences and environment settings for consistent behavior",
                "Maintain a record of effective practices and methods that work well",
                "Identify and remember limitations, risks, and things to avoid",
                "Keep track of goals, progress, and next steps for continuity"
            ],
            "variable_management": [
                "Use <get-variable> and <set-variable> tags to manage variables",
                "Always specify variable type when setting variables",
                "Use meaningful variable names that describe their purpose",
                "Store intermediate results in variables for reuse",
                "Keep track of variable changes for debugging"
            ]
        }

        # 添加基础策略
        for policy in base_policies:
            self.fokn.add_policy(policy)

        # 根据能力添加相关策略
        for ability, policies in ability_policies.items():
            if self._has_ability(ability):
                for policy in policies:
                    self.fokn.add_policy(policy)

    def _setup_custom_rules(self):
        """根据Agent能力设置自定义规则"""
        # 能力相关的规则
        ability_rules = {
            "advanced_thinking": [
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
            ],
            "variable_management": [
                "Use <get-variable variable=\"name\" default=\"value\"/> to retrieve variables",
                "Use <set-variable variable=\"name\" value=\"value\" type=\"str\"/> to store variables",
                "Supported types: str, int, float, bool, list, dict",
                "Always provide default values when getting variables",
                "Variable names should be descriptive and follow naming conventions"
            ]
        }

        # 根据能力添加相关规则
        for ability, rules in ability_rules.items():
            if self._has_ability(ability):
                for rule in rules:
                    self.fokn.add_rule(rule)

    def _setup_custom_output_formats(self):
        """根据Agent能力动态设置输出格式"""
        # 根据能力动态添加输出格式
        self._add_ability_based_formats()

    def _add_ability_based_formats(self):
        """根据Agent的实际能力添加输出格式"""
        # 定义能力到输出格式的映射
        ability_format_mapping = {
            # 基础文档能力（最小能力集）
            "documentation": [
                "<update-title>the title of the notebook you want to updatee/update-title>",
                "<new-chapter>The name of the new chapter</new-chapter>",
                "<new-section>The name of the new section</new-section>",
                "<add-text>Display text to user in documentation</add-text>",
                "<answer>your answer to the user's question</answer>"
            ],

            # 代码能力
            "code_generation": [
                "<add-code language=\"python\">the code you want to write, only python code is supported!!</add-code>",
                "<call-execute event=\"name\">if you need run and get code result immediately use this tag.</call-execute>"
            ],

            # 变量管理能力
            "variable_management": [
                "<get-variable variable=\"name\" default=\"value\"/>",
                "<set-variable variable=\"name\" value=\"value\" type=\"str\"/>",
                "Variable Management:",
                "- <get-variable variable=\"name\" default=\"value\"/> - Get variable value with optional default",
                "- <set-variable variable=\"name\" value=\"value\" type=\"str\"/> - Set variable with type (str, int, float, bool, list, dict)",
                "- Supported types: str, int, float, bool, list, dict",
                "- Always use meaningful variable names",
                "- Store intermediate results for reuse"
            ],

            # 记忆能力
            "memory_management": [
                "<remember type=\"insight\">Important information</remember>"
            ],

            # 计划管理能力
            "plan_management": [
                "<update-todo action=\"add\" event=\"next\">things you need to do</update-todo>"
            ],

            # 图像生成能力
            "image_generation": [
                "<draw-image>must be a prompt to draw a picture, you can use this tag to draw a picture</draw-image>"
            ],

            # 视频生成能力
            "video_generation": [
                "<create-video>must be a prompt to create a video, you can use this tag to create a video</create-video>"
            ],

            # 通信能力
            "agent_communication": [
                "<cummunicate to=\"the other agent name\">the message you want to send to the other agent</cummunicate>",
                "<ask-for-help to=\"the other agent name\">if you need help, you can use this tag to ask the other agent for help</ask-for-help>"
            ],

            # 思考能力
            "advanced_thinking": [
                "<think>Internal agent reasoning - must use sub-tags to categorize thoughts:</think>",
                "  <think><analysis>analyze current situation</analysis></think>",
                "  <think><insight>new understanding or realization</insight></think>",
                "  <think><lesson>what was learned from this experience</lesson></think>",
                "  <think><practice>effective method or approach discovered</practice></think>",
                "  <think><state>current status or progress assessment</state></think>",
                "  <think><goal>refined or new objectives</goal></think>",
                "  <think><must-to-do>urgent actions that must be taken</must-to-do></think>",
                "  <think><should-do>recommended actions or next steps</should-do></think>",
                "  <think><avoid>things to avoid or stop doing</avoid></think>",
                "  <think><remember>important information to remember for future</remember></think>",
                "  <think><question>questions that need to be answered</question></think>",
                "  <think><risk>potential risks or concerns identified</risk></think>",
                "  <think><user-preference>user preferences discovered or confirmed</user-preference></think>",
                "  <think><environment-setting>environment or context settings</environment-setting></think>",
                "  <think><memory>important information to store for future reference</memory></think>",
                "  <think><domain-knowledge>domain-specific knowledge learned</domain-knowledge></think>",
                "  <think><limitation>limitations or constraints identified</limitation></think>",
                "  <think><special-instruction>special instructions or requirements</special-instruction></think>"
            ]
        }

        # 检查Agent具有哪些能力，只添加相应的格式
        for ability_name, formats in ability_format_mapping.items():
            if self._has_ability(ability_name):
                for format_spec in formats:
                    self.fokn.add_output_format(format_spec)

    def _has_ability(self, ability_name: str) -> bool:
        """检查Agent是否具有特定能力"""
        # 首先检查ability_registry中是否有该能力
        if hasattr(self, 'ability_registry') and self.ability_registry.has_ability(ability_name):
            return True

        # 检查enabled_abilities列表（如果存在）
        if hasattr(self, 'enabled_abilities') and self.enabled_abilities is not None:
            return ability_name in self.enabled_abilities

        # 检查默认能力（向后兼容）
        default_abilities = {
            "documentation": True,
            "code_generation": True,
            "variable_management": True,
            "memory_management": True,
            "plan_management": True,
            "advanced_thinking": True,
            "agent_communication": True,
            "image_generation": False,
            "video_generation": False,
        }

        return default_abilities.get(ability_name, False)
    
    def _setup_custom_communication(self):
        """根据Agent能力设置自定义通信智能体"""
        # 只有具备相应能力时才添加通信智能体
        if self._has_ability('image_generation'):
            self.fokn.add_available_agent("text-to-image", "who can draw a complex picture or video, if you need to draw a picture with singlereference, you can call this agent.")

        if self._has_ability('video_generation'):
            self.fokn.add_available_agent("text-to-video", "who can create a video, if you need to create a video, you can call this agent.")
    
    def add_dynamic_policy(self, policy: str, policy_type: str = "behavior") -> 'Agent':
        """
        动态添加策略到智能体
        
        Args:
            policy: 策略内容
            policy_type: 策略类型
        """
        self.fokn.add_policy(policy)
        return self
    
    # ==================== 其他方法 ====================
    
    def _build_memory_aware_prompt(self) -> str:
        """Build a memory-aware system prompt using new ability system and FoKn framework."""
        # 重新初始化FoKn以确保干净的状态
        self._setup_fokn_integration()

        # 添加智能体记忆到FoKn
        self._sync_memory_to_fokn()

        # 添加上下文信息到FoKn
        self._sync_context_to_fokn()

        # 生成最终的高质量提示词
        return self.fokn.generate_high_quality_prompt()
    
    def _sync_memory_to_fokn(self):
        """将智能体记忆同步到FoKn框架"""
        if not self.agent_memory:
            return
        
        # 1) 用户意图和目标
        if "user_intent_observations" in self.agent_memory:
            user_intent = self.agent_memory["user_intent_observations"]
            
            # 用户明确表达的目标
            if "stated_goals" in user_intent:
                goals_info = " | ".join(user_intent["stated_goals"])
                self.fokn.add_context(f"User goals: {goals_info}")
            
            # 当前计划
            if "current_plans" in user_intent:
                plans_info = " | ".join([str(plan) for plan in user_intent["current_plans"]])
                self.fokn.add_context(f"Current plans: {plans_info}")
    
    def _sync_context_to_fokn(self):
        """将上下文信息同步到FoKn框架"""
        # 工作流信息
        if self.available_workflows:
            workflows_info = f"Available workflows: {', '.join(self.available_workflows)}"
            self.fokn.add_context(workflows_info)
        
        # 背景知识
        background_knowledge = self._get_background_knowledge()
        if background_knowledge:
            self.fokn.add_domain_knowledge(background_knowledge)
        
        # 当前上下文
        things_to_know = self._get_things_to_know()
        if things_to_know:
            self.fokn.add_context(things_to_know)
        
        # 当前状态
        if self.current_context:
            current_stage = self.current_context.get("current_stage", "")
            current_step = self.current_context.get("current_step", "")
            if current_stage:
                self.fokn.add_current_state(f"Current stage: {current_stage}")
            if current_step:
                self.fokn.add_current_state(f"Current step: {current_step}")
        
    def _format_context_info(self) -> str:
        """格式化上下文信息"""
        combined_info = []
        
        # 工作流上下文
        if self.workflow_context:
            workflow_info = f"Workflow: {self.workflow_context}"
            combined_info.append(workflow_info)
        
        # 其他上下文信息
        if isinstance(self.current_context, dict):
            context_info = " | ".join([f"{k}: {v}" for k, v in self.current_context.items()])
        else:
            context_info = str(self.current_context)
        
        if context_info:
            combined_info.append(context_info)

        return " | ".join(combined_info)
        
    def to_string(self) -> str:
        """生成智能体的字符串表示（提示词）"""
        return self._build_memory_aware_prompt()
    
    def _build_system_messages(self) -> List[Dict[str, str]]:
        """Build system messages using memory-aware prompt with guardrails."""
        # Check termination
        should_terminate, terminate_reason = self._should_terminate()
        if should_terminate:
            return [
                {
                    "role": "system",
                    "content": self.fokn.to_string()
                },
                {
                    "role": "system",
                    "content": f"The task has reached its limit: {terminate_reason}. Please summarize the current issue and suggest next steps instead of continuing."
                }
            ]
            
        # 使用记忆感知的提示词
        memory_aware_prompt = self._build_memory_aware_prompt()
        return [{"role": "system", "content": memory_aware_prompt}]
        
    def _add_user_message(self, content: str):
        """Append user message."""
        self.messages.append({"role": "user", "content": content})

    def stream_response(self, question: str):
        """
        生成流式响应

        Args:
            question: 用户问题

        Yields:
            str: 流式响应内容
        """
        # 构建系统消息
        system_messages = self._build_system_messages()

        # 添加用户消息
        self._add_user_message(question)

        # 构建完整的消息列表
        messages = system_messages + self.messages

        # 调用OpenAI流式API
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
            temperature=0.7
        )

        # 流式返回内容
        for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta.content is not None:
                    yield delta.content
    
    def _should_terminate(self) -> tuple[bool, str]:
        """Check whether to terminate to avoid infinite loops and return reason."""
        if not self.agent_memory:
            return False, ""

        termination = self.agent_memory.get("termination_conditions", {})

        # Check for max iterations
        max_iterations = termination.get("max_iterations", 50)
        current_iterations = termination.get("current_iterations", 0)
        if current_iterations >= max_iterations:
            return True, f"Maximum iterations reached ({max_iterations})"

        # Check for repeated failures
        max_failures = termination.get("max_consecutive_failures", 5)
        consecutive_failures = termination.get("consecutive_failures", 0)
        if consecutive_failures >= max_failures:
            return True, f"Too many consecutive failures ({consecutive_failures})"

        return False, ""

    def _get_background_knowledge(self) -> str:
        """Construct background knowledge string from workflow and memory."""
        # From workflow context
        workflow_bg = self.workflow_context.get("background_knowledge", "") if isinstance(self.workflow_context, dict) else ""

        # From agent memory
        memory_bg = ""
        if self.agent_memory and "learned_patterns" in self.agent_memory:
            patterns = self.agent_memory["learned_patterns"]
            if "domain_knowledge" in patterns:
                memory_bg = " | ".join(patterns["domain_knowledge"])

        combined_bg = []
        if workflow_bg:
            combined_bg.append(workflow_bg)
        if memory_bg:
            combined_bg.append(memory_bg)

        return " | ".join(combined_bg)

    def _get_things_to_know(self) -> str:
        """Construct a contextual 'things to know' string for the prompt."""
        # From workflow context
        workflow_info = self.workflow_context.get("things_to_know", "") if isinstance(self.workflow_context, dict) else ""

        # From current context
        context_info = ""
        if self.current_context:
            context_items = []
            for key, value in self.current_context.items():
                if key not in ["current_stage", "current_step"]:  # These are handled separately
                    context_items.append(f"{key}: {value}")
            context_info = " | ".join(context_items)

        combined_info = []
        if workflow_info:
            combined_info.append(workflow_info)
        if context_info:
            combined_info.append(context_info)

        return " | ".join(combined_info)

    # ==================== Workflow管理方法 ====================

    @ability("Workflow Update", xml_tag="update-workflow", description="Update workflow structure")
    def update_workflow_ability(self, workflow_data: dict) -> dict:
        """更新工作流结构的能力"""
        return {"type": "update_workflow", "payload": workflow_data}

    @ability("Step Management", xml_tag="manage-step", description="Manage workflow steps")
    def manage_step_ability(self, step_data: dict) -> dict:
        """管理工作流步骤的能力"""
        return {"type": "manage_step", "payload": step_data}

    def can_update_workflow(self) -> bool:
        """Whether this agent can update workflow."""
        return self.ability_registry.has_ability("update_workflow")

    def can_manage_steps(self) -> bool:
        """Whether this agent can manage steps."""
        return (self.ability_registry.has_ability("arrange_step") or
                self.ability_registry.has_ability("step_update"))

    def can_create_plans(self) -> bool:
        """Whether this agent can create plans."""
        return self.ability_registry.has_ability("create_plan")

    def can_manage_todos(self) -> bool:
        """Whether this agent can manage TODOs."""
        return self.ability_registry.has_ability("manage_todo")

    def get_workflow_capabilities(self) -> Dict[str, bool]:
        """Return workflow-related capability map."""
        return {
            "update_workflow": self.can_update_workflow(),
            "manage_steps": self.can_manage_steps(),
            "create_plans": self.can_create_plans(),
            "manage_todos": self.can_manage_todos(),
            "workflow_analysis": self.ability_registry.has_ability("workflow_analysis")
        }

    def add_workflow_guidance(self, workflow_name: str, guidance: str) -> 'Agent':
        """
        添加工作流指导

        Args:
            workflow_name: 工作流名称
            guidance: 指导内容
        """
        workflow_guidance = f"[{workflow_name}] {guidance}"
        # 使用FoKn的domain_knowledge来存储workflow指导
        self.fokn.add_domain_knowledge(workflow_guidance)
        return self

    def _parse_workflow_context(self) -> Dict[str, Any]:
        """Parse workflow context from payload."""
        return getattr(self, 'payload', {}).get("workflow_context", {})

    def _get_available_workflows(self) -> List[str]:
        """Return a list of available workflow identifiers."""
        workflow_context = self.workflow_context
        if isinstance(workflow_context, dict):
            available = workflow_context.get("available_workflows", [])
        else:
            available = []
        return available

    def _process_workflow_action(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """处理workflow相关的action"""
        action_type = action.get("type", "")

        # 检查workflow更新权限
        if action_type == "update_workflow":
            if not self.can_update_workflow():
                return {
                    "type": "error",
                    "payload": {
                        "error": "Agent does not have workflow update capability",
                        "original_action": action
                    }
                }
            # 添加agent信息到payload
            payload = action.get("payload", {})
            payload["agent_id"] = getattr(self, "agent_id", "unknown")
            payload["agent_capabilities"] = self.get_workflow_capabilities()
            action["payload"] = payload

        # 检查step更新权限
        elif action_type == "update_workflow_step":
            if not self.can_manage_steps():
                return {
                    "type": "error",
                    "payload": {
                        "error": "Agent does not have step management capability",
                        "original_action": action
                    }
                }

        return action

    def _create_action_from_tag(self, Behavior, tag_name: str, content: str, attributes: Dict[str, str]):
        """
        根据XML标签创建对应的Behavior操作 - 使用新的能力系统

        Args:
            behavior: Behavior实例
            tag_name: XML标签名称
            content: 标签内容
            attributes: 标签属性字典

        Returns:
            更新后的Behavior实例
        """
        # 首先检查是否是已注册的能力标签
        for ability_name in self.ability_registry.list_abilities():
            ability = self.ability_registry.get_ability(ability_name)
            if ability and ability.get("xml_tag") == tag_name:
                # 调用能力处理器
                handler = ability.get("handler")
                if handler:
                    try:
                        # 准备参数
                        handler_args = {
                            "content": content,
                            "attributes": attributes,
                            "behavior": Behavior
                        }
                        # 调用处理器
                        result = handler(**handler_args)
                        # 如果处理器返回了Behavior对象，直接返回
                        if isinstance(result, Behavior.__class__):
                            return result
                    except Exception as e:
                        # 继续执行默认处理
                        pass

        # 默认标签处理（向后兼容）
        return self._handle_standard_tag(Behavior, tag_name, content, attributes)

    def _handle_standard_tag(self, behavior, tag_name: str, content: str, attributes: Dict[str, str]):
        """处理标准XML标签"""
        tag_handlers = {
            "update-title": lambda: behavior.update_title(content),
            "new-chapter": lambda: behavior.new_chapter(content),
            "new-section": lambda: behavior.new_section(content),
            "add-text": lambda: behavior.add_text(content),
            "add-code": lambda: behavior.add_code(content, metadata=self._get_code_metadata(attributes)),
            "thinking": lambda: behavior.is_thinking(customText=content),
            "call-execute": lambda: self._handle_execute(behavior, attributes),
            "get-variable": lambda: self._handle_get_variable(behavior, content, attributes),
            "set-variable": lambda: self._handle_set_variable(behavior, content, attributes),
            "remember": lambda: self._handle_remember(behavior, content, attributes),
            "update-todo": lambda: self._handle_update_todo(behavior, attributes),
            "answer": lambda: behavior.add_text(content).finish_thinking(),
            "draw-image": lambda: behavior.generate_image(content),
            "create-video": lambda: behavior.generate_video(content),
            "communicate": lambda: behavior.comunicate_with_agent(attributes.get("to", ""), content),
        }

        handler = tag_handlers.get(tag_name)
        if handler:
            try:
                return handler()
            except Exception as e:
                return behavior.add_text(f"[Error processing {tag_name}] {content}")
        else:
            # 未知标签的默认处理
            return behavior.add_text(f"[{tag_name}] {content}")

    def _get_code_metadata(self, attributes: Dict[str, str]) -> Optional[Dict[str, str]]:
        """获取代码元数据"""
        language = attributes.get("language", "python")
        return {"language": language} if language != "python" else None

    def _handle_execute(self, behavior, attributes: Dict[str, str]):
        """处理代码执行标签"""
        event_name = attributes.get("event", "")
        if event_name:
            behavior.push_todo(event_name)
        return behavior.exec_code()

    def _handle_get_variable(self, behavior, content: str, attributes: Dict[str, str]):
        """处理获取变量标签"""
        variable_name = attributes.get("variable", "")
        default_value = attributes.get("default", "")
        if variable_name:
            value = behavior.get_variable(variable_name, default_value)
            if content:
                return behavior.add_text(f"{content}: {value}")
            else:
                return behavior.add_text(str(value))
        return behavior

    def _handle_set_variable(self, behavior, content: str, attributes: Dict[str, str]):
        """处理设置变量标签"""
        variable_name = attributes.get("variable", "")
        variable_value = attributes.get("value", content)
        variable_type = attributes.get("type", "str")

        if variable_name:
            behavior.set_variable(variable_name, variable_value, variable_type)
        return behavior

    def _handle_remember(self, behavior, content: str, attributes: Dict[str, str]):
        """处理记忆标签"""
        remember_type = attributes.get("type", "general")
        behavior.remember(content, remember_type)
        return behavior

    def _handle_update_todo(self, behavior, attributes: Dict[str, str]):
        """处理TODO更新标签"""
        action = attributes.get("action", "add")
        event = attributes.get("event", "")

        if action == "add" and event:
            behavior.push_todo(event)
        elif action == "complete" and event:
            behavior.complete_todo(event)

        return behavior
