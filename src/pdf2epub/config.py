from dataclasses import dataclass, field


@dataclass
class ConverterConfig:
    languages: tuple[str, ...] = ("eng",)
    ocr_mode: str = "auto"
    min_text_chars: int = 40
    min_text_blocks: int = 1
    min_usable_text_ratio: float = 0.15
    replacement_char_threshold: float = 0.02
    ocr_dpi: int = 300
    forced_ocr_pages: set[int] = field(default_factory=set)
    forced_direct_pages: set[int] = field(default_factory=set)
