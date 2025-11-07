"""Управление контекстом диалога"""
from typing import Dict, List
from config import MAX_CONTEXT_MESSAGES


class ContextManager:
    """Менеджер контекста диалога в памяти"""
    
    def __init__(self):
        self.contexts: Dict[int, List[Dict[str, str]]] = {}
    
    def add_message(self, user_id: int, role: str, content: str):
        """Добавить сообщение в контекст пользователя"""
        if user_id not in self.contexts:
            self.contexts[user_id] = []
        
        self.contexts[user_id].append({
            "role": role,
            "content": content
        })
        
        # Ограничиваем количество сообщений до MAX_CONTEXT_MESSAGES (10 сообщений = 5 пар)
        if len(self.contexts[user_id]) > MAX_CONTEXT_MESSAGES:
            # Оставляем только последние MAX_CONTEXT_MESSAGES сообщений
            self.contexts[user_id] = self.contexts[user_id][-MAX_CONTEXT_MESSAGES:]
    
    def get_context(self, user_id: int) -> List[Dict[str, str]]:
        """Получить контекст пользователя"""
        return self.contexts.get(user_id, [])
    
    def clear_context(self, user_id: int):
        """Очистить контекст пользователя"""
        if user_id in self.contexts:
            self.contexts[user_id] = []
    
    def reset_context(self, user_id: int):
        """Сбросить контекст пользователя (алиас для clear_context)"""
        self.clear_context(user_id)

