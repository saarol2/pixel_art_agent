from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

CANVAS_WIDTH = 200
CANVAS_HEIGHT = 200
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "output"


class Canvas:
    """A 200x200 drawing canvas with PNG export."""

    def __init__(
        self,
        width: int = CANVAS_WIDTH,
        height: int = CANVAS_HEIGHT,
        background: str = "#87CEEB",
        output_dir: Path | str = DEFAULT_OUTPUT_DIR,
    ) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("Canvas width and height must be positive.")

        self.width = width
        self.height = height
        self.output_dir = Path(output_dir)
        self._image = Image.new("RGB", (width, height), color=background)
        self._draw = ImageDraw.Draw(self._image)

    def _clip_point(self, x: int, y: int) -> tuple[int, int]:
        return (
            min(max(x, 0), self.width - 1),
            min(max(y, 0), self.height - 1),
        )

    def _drawing_result(self, shape: str, clipped: bool) -> str:
        message = f"{shape} drawn successfully."
        if clipped:
            message += " Out-of-bounds coordinates were clipped to the canvas."
        return message

    def _validate_rectangle(self, x1: int, y1: int, x2: int, y2: int) -> None:
        if x1 > x2 or y1 > y2:
            raise ValueError("Rectangle coordinates must be in ascending order.")

    def draw_rectangle(
        self, x1: int, y1: int, x2: int, y2: int, color: str
    ) -> str:
        """Draw a filled rectangle on the canvas."""
        try:
            original = (x1, y1, x2, y2)
            x1, y1 = self._clip_point(x1, y1)
            x2, y2 = self._clip_point(x2, y2)
            self._validate_rectangle(x1, y1, x2, y2)
            self._draw.rectangle((x1, y1, x2, y2), fill=color)
        except ValueError as error:
            return f"ERROR: Rectangle not drawn: {error}"
        return self._drawing_result("Rectangle", (x1, y1, x2, y2) != original)

    def draw_circle(
        self, x1: int, y1: int, x2: int, y2: int, color: str
    ) -> str:
        """Draw a filled circle or ellipse on the canvas."""
        try:
            original = (x1, y1, x2, y2)
            x1, y1 = self._clip_point(x1, y1)
            x2, y2 = self._clip_point(x2, y2)
            self._validate_rectangle(x1, y1, x2, y2)
            self._draw.ellipse((x1, y1, x2, y2), fill=color)
        except ValueError as error:
            return f"ERROR: Circle not drawn: {error}"
        return self._drawing_result("Circle", (x1, y1, x2, y2) != original)

    def draw_line(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        color: str,
        width: int = 1,
    ) -> str:
        """Draw a line on the canvas."""
        try:
            original = (x1, y1, x2, y2)
            x1, y1 = self._clip_point(x1, y1)
            x2, y2 = self._clip_point(x2, y2)
            if width <= 0:
                raise ValueError("Line width must be positive.")

            self._draw.line((x1, y1, x2, y2), fill=color, width=width)
        except ValueError as error:
            return f"ERROR: Line not drawn: {error}"
        return self._drawing_result("Line", (x1, y1, x2, y2) != original)

    def draw_polygon(self, points: list[tuple[int, int]], color: str) -> str:
        """Draw a filled polygon on the canvas."""
        try:
            if len(points) < 3:
                raise ValueError("A polygon must have at least three points.")
            original_points = [(x, y) for x, y in points]
            clipped_points = [self._clip_point(x, y) for x, y in points]

            self._draw.polygon(clipped_points, fill=color)
        except ValueError as error:
            return f"ERROR: Polygon not drawn: {error}"
        return self._drawing_result(
            "Polygon", clipped_points != original_points
        )

    def save_canvas(self, round_number: int) -> str:
        """Save the current canvas as a numbered PNG image."""
        if round_number <= 0:
            raise ValueError("Round number must be positive.")

        self.output_dir.mkdir(parents=True, exist_ok=True)
        filename = self.output_dir / f"round_{round_number:03d}.png"
        self._image.save(filename, format="PNG")
        return f"Canvas saved to {filename}"

    def get_canvas_image(self) -> bytes:
        """Return the current canvas as PNG image bytes."""
        image_buffer = BytesIO()
        self._image.save(image_buffer, format="PNG")
        return image_buffer.getvalue()
