import json
from collections.abc import Callable

from google.adk.events import Event
from google.adk.agents.context import Context
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

AgentCallback = Callable[[Context], types.Content | None]
BeforeModelCallback = Callable[[Context, LlmRequest], LlmResponse | None]
AfterModelCallback = Callable[[Context, LlmResponse], LlmResponse | None]


def format_event(event: Event) -> list[str]:
    """Format agent text and tool activity for a conversation transcript."""
    lines: list[str] = []
    author = event.author or "agent"
    content = event.content
    if content is None:
        return lines

    for part in content.parts or []:
        if part.text:
            lines.append(f"{author}: {part.text}")
        if part.function_call:
            arguments = json.dumps(part.function_call.args or {}, default=str)
            lines.append(
                f"{author} called {part.function_call.name}({arguments})"
            )
        if part.function_response:
            response = json.dumps(
                part.function_response.response or {}, default=str
            )
            lines.append(
                f"{author} received {part.function_response.name}: {response}"
            )
    return lines
