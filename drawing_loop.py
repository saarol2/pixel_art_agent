import asyncio
import re
from datetime import datetime
from pathlib import Path

from google.adk.agents import LoopAgent
from google.adk.agents.context import Context
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent_utils import format_event
from canvas import Canvas
from critic import APP_NAME, create_critic
from painter import SUBJECT_PROMPT, USER_ID, create_painter

MAX_ROUNDS = 30
MAX_PAINTER_MODEL_CALLS = 2
STOP_DECISION = re.compile(
    r"(?im)^\s*\*{0,2}\s*DECISION\s*:\s*STOP\s*\*{0,2}\s*$"
)


class DrawingSession:
    """Share the live canvas and round snapshots between the two agents."""

    def __init__(self, canvas: Canvas) -> None:
        self.canvas = canvas
        self.round_number = 0
        self.painter_model_calls = 0
        self._round_start_image: bytes | None = None

    def begin_round(self, _context: Context) -> None:
        self.round_number += 1
        self.painter_model_calls = 0
        self._round_start_image = self.canvas.get_canvas_image()

    def limit_painter_model_calls(
        self, _context: Context, llm_response: LlmResponse
    ) -> LlmResponse | None:
        self.painter_model_calls += 1
        content = llm_response.content
        has_tool_calls = content is not None and any(
            part.function_call is not None for part in content.parts or []
        )
        if (
            self.painter_model_calls < MAX_PAINTER_MODEL_CALLS
            or not has_tool_calls
        ):
            return None

        return llm_response.model_copy(
            update={
                "content": types.Content(
                    role="model",
                    parts=[
                        types.Part(
                            text=(
                                "Drawing step complete. Hand the current "
                                "canvas to the Critic for review."
                            )
                        )
                    ],
                ),
                "turn_complete": True,
            }
        )

    def attach_canvas_image(
        self, _context: Context, llm_request: LlmRequest
    ) -> None:
        image_bytes = self.canvas.get_canvas_image()
        already_attached = any(
            part.inline_data is not None
            and part.inline_data.mime_type == "image/png"
            and part.inline_data.data == image_bytes
            for content in llm_request.contents
            for part in content.parts or []
        )
        if already_attached:
            return

        llm_request.contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part(
                        text=(
                            f"Current canvas image, round {self.round_number} "
                            f"of at most {MAX_ROUNDS}:"
                        )
                    ),
                    types.Part(
                        inline_data=types.Blob(
                            mime_type="image/png",
                            data=image_bytes,
                        )
                    ),
                ],
            )
        )

    def save_painter_round(self, _context: Context) -> types.Content | None:
        if self._round_start_image is None:
            raise RuntimeError("Painter round started without a canvas snapshot.")
        unchanged = self.canvas.get_canvas_image() == self._round_start_image
        self.canvas.save_canvas(self.round_number)
        if unchanged:
            return types.Content(
                role="model",
                parts=[
                    types.Part(
                        text=(
                            "Painter made no visible changes this round. "
                            "Critic, review the current image and decide "
                            "whether another refinement is worthwhile."
                        )
                    )
                ],
            )
        return None


def stop_loop_on_critic_decision(context: Context) -> types.Content | None:
    """Translate a textual STOP decision into an ADK loop escalation."""
    critic_text = "\n".join(
        part.text
        for event in context.session.events
        if event.invocation_id == context.invocation_id
        and event.author == "critic"
        and event.content is not None
        for part in event.content.parts or []
        if part.text
    )
    if not STOP_DECISION.search(critic_text):
        return None

    context.actions.escalate = True
    return types.Content(
        role="model",
        parts=[types.Part(text="Critic decided STOP; ending the drawing loop.")],
    )


def create_drawing_loop(canvas: Canvas) -> LoopAgent:
    """Create the ADK-native Painter-then-Critic loop."""
    drawing_session = DrawingSession(canvas)
    painter = create_painter(
        canvas,
        before_model_callback=drawing_session.attach_canvas_image,
        after_model_callback=drawing_session.limit_painter_model_calls,
        before_agent_callback=drawing_session.begin_round,
        after_agent_callback=drawing_session.save_painter_round,
    )
    critic = create_critic(
        before_model_callback=drawing_session.attach_canvas_image,
        after_agent_callback=stop_loop_on_critic_decision,
    )
    return LoopAgent(
        name="drawing_loop",
        description="Painter draws, then Critic reviews; repeat until stopped.",
        sub_agents=[painter, critic],
        max_iterations=MAX_ROUNDS,
    )


async def run_drawing_loop() -> Path:
    """Run the iterative drawing loop and save its complete conversation log."""
    run_name = datetime.now().strftime("loop_run_%Y%m%d_%H%M%S")
    output_dir = Path(__file__).resolve().parent / "output" / run_name
    canvas = Canvas(output_dir=output_dir)
    drawing_loop = create_drawing_loop(canvas)
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
    )
    runner = Runner(
        agent=drawing_loop,
        app_name=APP_NAME,
        session_service=session_service,
    )
    user_message = types.Content(
        role="user",
        parts=[types.Part(text=SUBJECT_PROMPT)],
    )
    transcript = [
        f"Subject: {SUBJECT_PROMPT}",
        f"Maximum rounds: {MAX_ROUNDS}",
        "Each round runs Painter followed by Critic.",
    ]
    critic_stopped = False

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session.id,
        new_message=user_message,
    ):
        event_lines = format_event(event)
        transcript.extend(event_lines)
        for line in event_lines:
            print(line, flush=True)
        if event.actions and event.actions.escalate:
            critic_stopped = True

    if critic_stopped:
        transcript.append(
            f"Critic stopped the loop after {canvas_round_count(output_dir)} round(s)."
        )
    else:
        transcript.append(
            f"Loop ended at the {MAX_ROUNDS}-round maximum."
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / "conversation.txt"
    log_path.write_text("\n".join(transcript) + "\n", encoding="utf-8")
    print(f"\nRound images and conversation log saved to: {output_dir}")
    return log_path


def canvas_round_count(output_dir: Path) -> int:
    return len(list(output_dir.glob("round_*.png")))


if __name__ == "__main__":
    asyncio.run(run_drawing_loop())
