# Pixel Art Painter–Critic

A small iterative pixel-art system built with Google's Agent Development Kit
(ADK). A Painter agent draws on a 200x200 canvas, then a Critic reviews the
rendered image and gives feedback for the next round. The loop ends when the
Critic decides the image is complete or the 30-round limit is reached.

## Requirements

- Python 3.11 or newer
- Access to the Lehmus AI API

The required Python packages are pinned in `requirements.txt`.

## Setup

From the project root, create and activate a virtual environment, then install
the dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux, activate the environment with:

```bash
source .venv/bin/activate
```

Create a `.env` file in the project root with the model settings provided for
your Lehmus AI account:

```dotenv
LEHMUS_MODEL=lehmus-model-placeholder
LEHMUS_BASE_URL=lehmus-base-url-placeholder
LEHMUS_API_KEY=lehmus-api-key-placeholder
```

## Run the drawing loop

With the virtual environment active and network access available:

```powershell
python drawing_loop.py
```

Each run creates a timestamped directory under `output/`, for example:

```text
output/
└── loop_run_YYYYMMDD_HHMMSS/
    ├── round_001.png
    ├── round_002.png
    ├── ...
    └── conversation.txt
```

The PNG files show the canvas after each Painter turn. `conversation.txt`
contains the subject, agent responses, and drawing-tool calls and results.

## Design

### Agent roles and orchestration

- **Painter** studies the current canvas, draws or refines it with tools, and
  incorporates the Critic's previous feedback.
- **Critic** receives the actual PNG image, describes strengths and
  improvements, suggests concrete next steps, and decides whether to continue
  or stop.
- An ADK `LoopAgent` runs the two agents in sequence: Painter, then Critic.
  This workflow pattern keeps each round as one drawing step followed by one
  review. The loop has a maximum of 30 rounds.
- The Critic is instructed to call ADK's `exit_loop` tool to stop. In observed
  runs, it sometimes returned `DECISION: STOP` without calling the tool, so an
  after-agent callback recognizes that exact decision and escalates the loop
  as a fallback.
- A Painter callback limits each round to one drawing-tool batch, allowing the
  Critic to review before Painter makes further changes.

### Canvas and drawing tools

`Canvas` creates a 200x200 RGB image and exposes four tools to Painter:

- `draw_rectangle` for filled areas and simple structures
- `draw_circle` for round shapes and small details
- `draw_line` for narrow details and highlights
- `draw_polygon` for irregular shapes and silhouettes

These basic primitives are enough to build the scene without adding a separate
drawing engine. Coordinates that extend beyond the image are clipped to its
edges.

The current subject is an imaginative forest landscape centered on a winding
stream. Painter chooses its mood, colors, and optional features. Critic
evaluates the resulting composition rather than requiring a fixed list of
objects.

## Observations on the output

The Painter-Critic cycle works well for the most part. However, the drawing tools are
limited to simple geometric shapes, so the resulting artwork is naturally
simple. I tried to give the Painter more artistic freedom by letting it decide
what to draw and where to place it (while staying in the subject), but the
outputs still looked very similar, with little variation in color palette
or perspective.

The Painter sometimes paints over existing details instead of preserving
them. For example, in one run the canvas already had grass, a river, and a
couple of trees. After the Critic suggested making the grass darker, the
Painter drew a large filled shape over the area. Because that area also
covered the river and trees, the new grass color obscured those details. The
Painter also sometimes misinterprets existing shapes; for example, it has
drawn bushes in the river on a couple of occasions.

Tool-call errors can become part of the feedback cycle. If the Painter
omits required parameters, the tool returns an error. In one observed run,
the Critic noticed these failures and gave the Painter an example with the
missing parameters filled in. The Painter can use that feedback later in the
same run.

The iterative process does improve the image over
several rounds. The Critic provides concrete suggestions, and the Painter can
use them to add details and refine the composition. The result is more
developed than a single drawing pass, even when the simple tools and occasional
misinterpretations remain visible.

Run length varies between executions. Some runs stop after only a few rounds,
while others approach the 30-round maximum.
