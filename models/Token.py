import re
from typing import Dict, List, Any, Optional, Tuple
from abc import ABC, abstractmethod
from .Behavior import Behavior

class Token(ABC):
    def __init__(self):
        self.buffer = ""  
        self.text_buffer = ""  # 缓存纯文本内容
        self.in_tag = False  # 是否正在处理标签内容
        self.current_tag = None  # 当前正在处理的标签信息
        self.started = False  # 是否已遇到第一个有效开始标签
        
    def parse_chunk(self, chunk: str) -> List[Dict[str, Any]]:
        actions = []
        if not chunk:
            return actions
            
        self.buffer += chunk

        while True:
            if not self.in_tag:
                action, consumed = self._try_parse_tag_start()
                if action:
                    if self.current_tag is None and isinstance(action, dict):
                        pass
                    if self.text_buffer.strip():
                        actions.append(self._create_markdown_cell_action(self.text_buffer.strip()))
                        self.text_buffer = ""
                        self.started = True
                    actions.append(action)
                    self.buffer = self.buffer[consumed:]
                    continue
                elif consumed > 0:
                    text_part = self.buffer[:consumed]
                    self._emit_or_buffer_text(text_part, actions)
                    self.buffer = self.buffer[consumed:]
                    continue
                else:
                    immediate = self._extract_immediate_text()
                    if immediate:
                        self._emit_or_buffer_text(immediate, actions)
                        continue
                    break
            else:
                end_action, consumed = self._try_parse_tag_end()
                if end_action:
                    if self.current_tag and 'content_start' in self.current_tag:
                        content_start = self.current_tag['content_start']
                        emitted_len = self.current_tag.get('emitted_len', 0)
                        content_so_far = self.buffer[content_start:consumed - len(f"</{self.current_tag['name']}>")]
                        if emitted_len < len(content_so_far):
                            delta = content_so_far[emitted_len:]
                            if delta:
                                delta_action = self._create_tag_content_update(self.current_tag['name'], delta)
                                if delta_action:
                                    actions.append(delta_action)
                        
                    actions.append(end_action)
                    self.buffer = self.buffer[consumed:]
                    self.in_tag = False
                    self.current_tag = None
                    continue
                else:
                    if self.current_tag and 'content_start' in self.current_tag:
                        content_start = self.current_tag['content_start']
                        emitted_len = self.current_tag.get('emitted_len', 0)
                        safe_len = max(0, len(self.buffer) - content_start - 5)
                        if safe_len > emitted_len:
                            delta = self.buffer[content_start + emitted_len: content_start + safe_len]
                            if delta:
                                delta_action = self._create_tag_content_update(self.current_tag['name'], delta)
                                if delta_action:
                                    actions.append(delta_action)
                                self.current_tag['emitted_len'] = safe_len
                            continue
                    break
                    
        return actions
        
    def _extract_immediate_text(self) -> str:
        """提取可以立即输出的纯文本内容"""
        if not self.buffer or self.in_tag:
            return ""
            
        next_tag_pos = self.buffer.find('<')
        
        if next_tag_pos == -1:
            if len(self.buffer) > 50:
                immediate = self.buffer[:-20]
                self.buffer = self.buffer[len(immediate):]
                return immediate
        elif next_tag_pos > 0:
            immediate = self.buffer[:next_tag_pos]
            self.buffer = self.buffer[next_tag_pos:]
            return immediate
            
        return ""
    
    def finalize(self) -> List[Dict[str, Any]]:
        """结束解析，处理剩余内容"""
        actions = []
        
        if self.text_buffer.strip():
            actions.append(self._create_markdown_cell_action(self.text_buffer.strip()))
            
        if self.buffer.strip():
            actions.append(self._create_text_action(self.buffer.strip()))
            
        self.buffer = ""
        self.text_buffer = ""
        self.in_tag = False
        self.current_tag = None
        self.started = False
        
        return actions
    
    def _try_parse_tag_start(self) -> Tuple[Optional[Dict[str, Any]], int]:
        # 跳过孤立的关闭标签，避免死锁
        if self.buffer.startswith('</'):
            gt_pos = self.buffer.find('>')
            if gt_pos != -1:
                return None, gt_pos + 1
            return None, 1
        # 查找标签开始模式 <tag-name [attributes]>
        start_pattern = r'<([\w-]+)(?:\s+([^>]*?))?>(.*?)'
        match = re.match(start_pattern, self.buffer, re.DOTALL)
        
        if not match:
            # 查找下一个 < 位置
            next_bracket = self.buffer.find('<')
            if next_bracket == -1:
                # 没有找到标签开始，消费所有内容作为文本
                return None, len(self.buffer)
            else:
                # 消费到下一个 < 之前的内容作为文本
                return None, next_bracket
        
        tag_name = match.group(1)
        attributes_str = match.group(2) or ""
        remaining_content = match.group(3)
        
        # 检查是否是自闭合标签 <tag/> 或 <tag attr="value"/>
        if self.buffer.startswith(f'<{tag_name}') and '/>' in self.buffer:
            self_close_pattern = rf'<{re.escape(tag_name)}(?:\s+([^>]*?))?\s*/>'
            self_close_match = re.match(self_close_pattern, self.buffer)
            if self_close_match:
                attributes_str = self_close_match.group(1) or ""
                attributes = self._parse_attributes(attributes_str)
                from .Behavior import Behavior
                action = self._create_action_from_tag(Behavior, tag_name, "", attributes)
                return action, self_close_match.end()
        
        # 检查是否有完整的标签结束
        end_pattern = rf'</\s*{re.escape(tag_name)}\s*>'
        end_match = re.search(end_pattern, self.buffer)
        
        if end_match:
            # 找到完整标签
            tag_content = self.buffer[match.end()-len(remaining_content):end_match.start()]
            attributes = self._parse_attributes(attributes_str)
            from .Behavior import Behavior
            action = self._create_action_from_tag(Behavior, tag_name, tag_content, attributes)
            return action, end_match.end()
        else:
            # 标签不完整，设置状态等待更多内容
            self.in_tag = True
            self.current_tag = {
                'name': tag_name,
                'attributes': self._parse_attributes(attributes_str),
                'start_pos': 0,
                'content_start': len(self.buffer) - len(remaining_content),
                'emitted_len': 0
            }
            # 第一次遇到开始标签时，发出创建单元的动作（如有）
            start_action = self._create_tag_start_action(tag_name, self.current_tag['attributes'])
            if start_action:
                self.started = True
            return start_action, 0
    
    def _try_parse_tag_end(self) -> Tuple[Optional[Dict[str, Any]], int]:
        """尝试解析标签结束，返回(action, consumed_chars)"""
        if not self.current_tag:
            return None, 0
            
        tag_name = self.current_tag['name']
        end_pattern = rf'</\s*{re.escape(tag_name)}\s*>'
        end_match = re.search(end_pattern, self.buffer)
        
        if end_match:
            # 提取标签内容
            content_start = self.current_tag['content_start']
            tag_content = self.buffer[content_start:end_match.start()]
            
            from .Behavior import Behavior
            action = self._create_action_from_tag(
                Behavior,
                tag_name,
                tag_content,
                self.current_tag['attributes']
            )
            return action, end_match.end()
        
        return None, 0
    
    def _parse_attributes(self, attr_str: str) -> Dict[str, str]:
        """解析XML标签属性"""
        attributes = {}
        if not attr_str:
            return attributes
            
        # 匹配 key="value" 或 key='value' 格式
        attr_pattern = r'(\w+)=(["\'])([^"\']*)\2'
        matches = re.finditer(attr_pattern, attr_str)
        
        for match in matches:
            key = match.group(1)
            value = match.group(3)
            attributes[key] = value
            
        return attributes
    
    @abstractmethod
    def _create_action_from_tag(self, Behavior:Behavior, tag_name: str, content: str, attributes: Dict[str, str]) -> Behavior:
        """根据XML标签创建前端action"""
        pass

    @abstractmethod
    def _create_tag_start_action(self, tag_name: str, attributes: Dict[str, str]) -> Optional[Behavior]:
        """创建标签开始时的action（可选）"""
        pass

    @abstractmethod
    def _create_tag_content_update(self, tag_name: str, content_delta: str) -> Optional[Behavior]:
        """创建标签内容更新的action（可选）"""
        pass

    def _emit_or_buffer_text(self, text: str, actions: List):
        """处理文本输出或缓冲"""
        if text.strip():
            self.text_buffer += text

    def _create_markdown_cell_action(self, text: str) -> Optional[Behavior]:
        """创建markdown单元格action"""
        from .Behavior import Behavior
        behavior = Behavior({}, {})
        behavior.add_text(text)
        return behavior

    def _extract_immediate_text(self) -> str:
        """提取立即可用的文本"""
        # 查找下一个可能的标签开始
        next_tag_pos = self.buffer.find('<')
        if next_tag_pos == -1:
            # 没有找到标签，返回所有文本
            text = self.buffer
            self.buffer = ""
            return text
        elif next_tag_pos > 0:
            # 找到标签，返回标签前的文本
            text = self.buffer[:next_tag_pos]
            self.buffer = self.buffer[next_tag_pos:]
            return text
        else:
            # 标签在开头，没有立即文本
            return ""