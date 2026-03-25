"""
Chat Service - Lógica de negócio para interações de chat.

Implementa padrão Service Layer com injeção de dependência.
"""

import logging

from typing import Annotated

from fastapi import Depends

from src.common.utils.llm import LLMService
from src.prompt_engineering.prompt_loader import load_prompt

from .models.schemas import ChatMessage, ChatRequest

logger = logging.getLogger(__name__)


class ChatService:
    """
    Service responsável pela lógica de negócio do chat.

    Benefícios:
    - Centraliza lógica de negócio
    - Facilita testes (mockável)
    - Reutilizável via DI
    - Singleton (compartilhado entre requests)
    """

    def __init__(self) -> None:
        self.llm_service = LLMService()

    def prepare_messages_for_llm(self, input_inicial : str, chat_history: list, system_template: str = "chat_system_instructions", context_label: str = "TRANSCRITO") -> list:
        """
        Prepara o histórico de mensagens para enviar ao LLM.

        Args:
            input_inicial : Texto completo prontuário
            chat_history: Histórico de mensagens anteriores
            system_template: Nome do template de instruções do sistema
            context_label: Rótulo do bloco de contexto (ex: TRANSCRITO, PRONTUÁRIO)
        """
        # Carregar template de arquivo externo
        system_content = load_prompt(system_template)
        logger.info("📥 Instruções do sistema carregadas para o chat %s", system_content)

        system_message = ChatMessage(
            role="system",
            content=system_content,
        )
        messages_for_response = [system_message]

        # Adicionar contexto como assistente
        if input_inicial :
            logger.info("📄 Usando contexto: %s", context_label)
            messages_for_response.append(
                ChatMessage(role="assistant", content=f"# {context_label}\n\n" + input_inicial )
            )

        if chat_history:
            messages_for_response.extend(chat_history)
        return messages_for_response

    def convert_to_dicts(self, messages: list[ChatMessage]) -> list[dict]:
        """Converte mensagens internas para dicts {role, content}."""
        return [{"role": msg.role, "content": msg.content} for msg in messages]

    async def get_chat_response(self, request: ChatRequest):
        """
        Centraliza toda a lógica de negócio do chat: prepara mensagens, chama LLM, atualiza histórico.

        Args:
            request: Requisição de chat com input_inicial , history, user_message

        Returns:
            tuple: (response_text, new_history)
        """
        input_inicial  = request.input_inicial 
        history = request.history
        user_message = request.user_message
        llm_temperature = request.llm_temperature if request.llm_temperature is not None else 0.7

        messages_for_response = self.prepare_messages_for_llm(
            input_inicial , history,
            system_template=request.system_template,
            context_label=request.context_label,
        )
        if user_message:
            messages_for_response.append(ChatMessage(role="user", content=user_message))

        langchain_messages = self.convert_to_dicts(messages_for_response)
        response_text = await self.llm_service.get_response(langchain_messages, llm_temperature=llm_temperature)

        new_history = history.copy() if history else []
        if user_message:
            new_history.append(ChatMessage(role="user", content=user_message))
        new_history.append(ChatMessage(role="assistant", content=response_text))
        return response_text, new_history






def get_chat_service() -> ChatService:
    return ChatService()




ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]

