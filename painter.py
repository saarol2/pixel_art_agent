from google.adk.agents import LlmAgent

from agent_utils import AfterModelCallback, AgentCallback, BeforeModelCallback
from canvas import Canvas
from config import create_litellm_model

USER_ID = "painter"
SUBJECT_PROMPT = (
    "Create an imaginative pixel-art forest landscape centered on a winding "
    "stream. Give the scene a clear sense of depth and a memorable mood. "
    "Choose the season, lighting, colors, and distinctive details yourself; "
    "you may add features such as a waterfall, bridge, wildlife, or a small "
    "shelter if they suit your composition. Develop the scene over several "
    "rounds, using the Critic's feedback to refine it."
)
AGENT_INSTRUCTIONS = """
You are Painter, an artist drawing pixel art on a 200x200 canvas.
You receive the current canvas as an image. Study it before drawing, then use
your drawing tools to create or refine the requested subject directly on it.
Apply actionable feedback from the Critic in earlier conversation turns.
Preserve the established composition and improve it rather than starting over.
Coordinates are integer pixel positions from 0 to 199 inclusive; never use
200. If a tool reports an error, read it and retry with corrected coordinates.
Make one compact, coordinated batch of meaningful drawing-tool calls per
turn. Once you have used the tools and received their results, finish your
turn so the Critic can review the image. Do not keep refining without waiting
for Critic feedback. The canvas is saved by the application; do not claim to
save it yourself.
"""


def create_painter(
    canvas: Canvas,
    *,
    before_model_callback: BeforeModelCallback | None = None,
    after_model_callback: AfterModelCallback | None = None,
    before_agent_callback: AgentCallback | None = None,
    after_agent_callback: AgentCallback | None = None,
) -> LlmAgent:
    """Create the ADK Painter agent with tools bound to the supplied canvas."""
    return LlmAgent(
        name="painter",
        model=create_litellm_model(),
        instruction=AGENT_INSTRUCTIONS,
        before_model_callback=before_model_callback,
        after_model_callback=after_model_callback,
        before_agent_callback=before_agent_callback,
        after_agent_callback=after_agent_callback,
        tools=[
            canvas.draw_rectangle,
            canvas.draw_circle,
            canvas.draw_line,
            canvas.draw_polygon,
        ],
    )
