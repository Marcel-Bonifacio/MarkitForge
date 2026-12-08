# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Pictures over max_image_pixels or max_image_bytes are skipped, not sent."""

import io
from typing import Any
from unittest.mock import Mock

import pytest
from PIL import Image

from markitforge import ResourceLimitException, StreamInfo
from markitforge_ocr._limits import OCRLimits
from markitforge_ocr._ocr_service import OCRCache, OCRResult, _FragmentCache
from markitforge_ocr._pdf_converter_with_ocr import PdfConverterWithOCR
from markitforge_ocr._docx_converter_with_ocr import DocxConverterWithOCR


def _png(size: tuple[int, int] = (60, 40)) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, format="PNG")
    return out.getvalue()


def _pdf(pages: int = 1) -> bytes:
    images = [Image.new("RGB", (60, 40), c) for c in ("red", "green")[:pages]]
    out = io.BytesIO()
    images[0].save(out, format="PDF", save_all=True, append_images=images[1:])
    return out.getvalue()


def _service() -> Any:
    return Mock(extract_text=Mock(return_value=OCRResult(text="found text")))


def test_limits_from_kwargs() -> None:
    limits = OCRLimits.from_kwargs({"max_image_pixels": "500", "max_image_bytes": 0})
    assert limits == OCRLimits(max_image_pixels=500, max_image_bytes=0)
    assert OCRLimits.from_kwargs({}) == OCRLimits()
    with pytest.raises(ValueError, match="max_image_bytes"):
        OCRLimits.from_kwargs({"max_image_bytes": -1})
    with pytest.raises(ValueError, match="max_image_pixels"):
        OCRLimits.from_kwargs({"max_image_pixels": "lots"})


def test_check_pixels_counts_the_render_scale() -> None:
    limits = OCRLimits(max_image_pixels=10_000)
    limits.check_pixels(100, 100)
    with pytest.raises(ResourceLimitException, match="max_image_pixels"):
        limits.check_pixels(100, 100, scale=2)
    OCRLimits(max_image_pixels=0).check_pixels(100_000, 100_000)


def test_ocr_cache_refuses_big_images_once() -> None:
    service = _service()
    cache = OCRCache(OCRLimits(max_image_bytes=10))
    with pytest.warns(RuntimeWarning, match="max_image_bytes"):
        first = cache.extract_text(service, io.BytesIO(_png()))
    again = cache.extract_text(service, io.BytesIO(_png()))
    assert first is again
    assert first.text == "" and "max_image_bytes" in (first.error or "")
    assert service.extract_text.call_count == 0


def test_fragment_cache_keeps_the_native_image() -> None:
    service = _service()
    cache = _FragmentCache(OCRLimits(max_image_bytes=10))
    info = StreamInfo(mimetype="image/png")
    with pytest.warns(RuntimeWarning, match="DOCX image skipped"):
        assert cache.fragment(service, io.BytesIO(_png()), info, "DOCX") is None
    assert cache.fragment(service, io.BytesIO(_png()), info, "DOCX") is None
    assert service.extract_text.call_count == 0


def test_pdf_pictures_and_page_renders_over_the_cap_are_skipped() -> None:
    service = _service()
    converter = PdfConverterWithOCR()
    with pytest.warns(RuntimeWarning, match="max_image_pixels"):
        result = converter.convert(
            io.BytesIO(_pdf()),
            StreamInfo(extension=".pdf"),
            ocr_service=service,
            max_image_pixels=100,
        )
    # The embedded picture was not sent.
    assert service.extract_text.call_count == 0
    assert "found text" not in result.markdown

    # Unlimited: the picture is recognized as before.
    result = converter.convert(
        io.BytesIO(_pdf()),
        StreamInfo(extension=".pdf"),
        ocr_service=service,
        max_image_pixels=0,
    )
    assert service.extract_text.call_count >= 1
    assert "found text" in result.markdown


def test_full_page_fallback_reports_the_cap_per_page() -> None:
    service = _service()
    markdown = PdfConverterWithOCR()._ocr_full_pages(
        io.BytesIO(_pdf(2)), service, limits=OCRLimits(max_image_pixels=100)
    )
    assert markdown.count("## Page") == 2
    assert markdown.count("max_image_pixels") == 2
    assert service.extract_text.call_count == 0


def test_docx_pictures_over_the_byte_cap_keep_the_native_image(tmp_path: Any) -> None:
    from docx import Document

    picture = tmp_path / "picture.png"
    picture.write_bytes(_png())
    document = Document()
    document.add_paragraph("Before the picture.")
    document.add_picture(str(picture))
    out = io.BytesIO()
    document.save(out)

    service = _service()
    with pytest.warns(RuntimeWarning, match="DOCX image skipped"):
        result = DocxConverterWithOCR().convert(
            io.BytesIO(out.getvalue()),
            StreamInfo(extension=".docx"),
            ocr_service=service,
            max_image_bytes=10,
        )
    assert service.extract_text.call_count == 0
    assert "found text" not in result.markdown
    assert "Before the picture." in result.markdown
