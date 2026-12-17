from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.y1 - self.y0)

    @property
    def is_empty(self) -> bool:
        return self.width <= 0 or self.height <= 0


@dataclass
class TextBlock:
    text: str
    bbox: tuple[float, float, float, float]
    source: Literal["native", "ocr"] = "native"
    confidence: float | None = None
    font_size: float | None = None
    font_name: str | None = None
    page_number: int | None = None
    is_italic: bool = False
    is_bold: bool = False
    lines: list[str] = field(default_factory=list)
    line_x0: list[float] = field(default_factory=list)
    line_y0: list[float] = field(default_factory=list)
    line_y1: list[float] = field(default_factory=list)


@dataclass
class ImageRegion:
    bbox: tuple[float, float, float, float]
    width: int = 0
    height: int = 0


@dataclass
class PageData:
    page_number: int
    width: float
    height: float
    text_blocks: list[TextBlock] = field(default_factory=list)
    image_regions: list[ImageRegion] = field(default_factory=list)
    structure_hints: dict = field(default_factory=dict)


@dataclass
class PagePlan:
    mode: Literal["direct", "ocr", "mixed", "skip", "review"]
    reason: str
    ocr_regions: list[tuple[float, float, float, float]] = field(default_factory=list)


@dataclass
class Paragraph:
    text: str


@dataclass
class Heading:
    text: str
    level: int = 1


@dataclass
class Element:
    kind: str
    text: str = ""
    level: int = 1
    indent: bool = False
    page_number: int | None = None


@dataclass
class Chapter:
    title: str
    elements: list[Element] = field(default_factory=list)


@dataclass
class Document:
    title: str
    language: str
    chapters: list[Chapter] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
