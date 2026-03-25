from typing import List, Literal, Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatResponse(BaseModel):
    response: str
    history: List[ChatMessage]


class ChatRequest(BaseModel):
    input_inicial: str
    history: List[ChatMessage] = []
    user_message: Optional[str] = None
    llm_temperature: float = 0.5
    system_template: str = "chat_system_instructions"
    context_label: str = "TRANSCRITO"
