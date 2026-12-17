import io


def ocr_png(png_bytes: bytes, languages: tuple[str, ...] = ("eng",)) -> list[dict]:
    """Run Tesseract OCR when available, returning word-like positioned results."""
    try:
        import pytesseract
    except ImportError as exc:
        raise RuntimeError("OCR requested but pytesseract is not installed") from exc

    try:
        data = pytesseract.image_to_data(
            io.BytesIO(png_bytes),
            lang="+".join(languages),
            output_type=pytesseract.Output.DICT,
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError("OCR requested but the Tesseract executable was not found") from exc

    words: list[dict] = []
    for index, text in enumerate(data.get("text", [])):
        stripped = text.strip()
        if stripped:
            words.append({
                "text": stripped,
                "bbox": (
                    data["left"][index],
                    data["top"][index],
                    data["left"][index] + data["width"][index],
                    data["top"][index] + data["height"][index],
                ),
                "confidence": float(data["conf"][index]) if data["conf"][index] >= 0 else 0.0,
            })
    return words
