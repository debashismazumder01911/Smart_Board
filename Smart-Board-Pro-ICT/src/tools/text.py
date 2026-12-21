"""Bangla Unicode and English text box creation tool."""

from __future__ import annotations

from src.canvas.objects import TextObject


class TextTool:
    """Creates editable Bangla & English Unicode text boxes on the board."""

    def __init__(
        self,
        font_family: str = "Nirmala UI",
        font_size: int = 24,
        color: str = "#0F172A",
        bold: bool = False,
        italic: bool = False,
        background_color: str = "",
    ) -> None:
        self.font_family = font_family
        self.font_size = font_size
        self.color = color
        self.bold = bold
        self.italic = italic
        self.background_color = background_color

    def create_text_object(self, x: float, y: float, content: str, width: float = 360.0, height: float = 90.0) -> TextObject:
        return TextObject(
            x=x,
            y=y,
            width=max(160.0, width),
            height=max(48.0, height),
            text=content,
            color=self.color,
            font_family=self.font_family,
            font_size=self.font_size,
            bold=self.bold,
            italic=self.italic,
            background_color=self.background_color,
        )
