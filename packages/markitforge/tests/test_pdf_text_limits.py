# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""PDFs with more text than max_pdf_chars_per_page or max_pdf_chars allow are
refused, on every backend; 0 lifts the limit."""

from pathlib import Path
from typing import Any

import pytest

from markitforge import MarkitForge, ResourceLimitException
from markitforge._config import LIMIT_KEYS
from markitforge.converters._pdf_converter import _Options

pytest.importorskip("reportlab")

from reportlab.pdfgen import canvas  # noqa: E402

LINE = "The quick brown fox jumps over the lazy dog."  # 44 characters


@pytest.fixture
def text_pdf(tmp_path: Path) -> Path:
    """Two pages of 20 lines each: about 880 characters a page."""
    path = tmp_path / "text.pdf"
    c = canvas.Canvas(str(path), pagesize=(612, 792), invariant=1)
    for _page in range(2):
        c.setFont("Helvetica", 10)
        for i in range(20):
            c.drawString(72, 720 - 14 * i, LINE)
        c.showPage()
    c.save()
    return path


def _convert(path: Path, **kwargs: Any) -> str:
    return MarkitForge().convert(str(path), **kwargs).markdown


def test_defaults_and_config_keys() -> None:
    opts = _Options.from_kwargs({})
    assert opts.max_pdf_chars_per_page == 100_000
    assert opts.max_pdf_chars == 2_000_000
    assert {"max_pdf_chars", "max_pdf_chars_per_page"} <= LIMIT_KEYS
    assert {"max_image_pixels", "max_image_bytes"} <= LIMIT_KEYS
    with pytest.raises(ValueError, match="max_pdf_chars"):
        _Options.from_kwargs({"max_pdf_chars": -5})


@pytest.mark.parametrize("backend", ["auto", "pdfminer"])
def test_page_limit(text_pdf: Path, backend: str) -> None:
    with pytest.raises(ResourceLimitException, match="max_pdf_chars_per_page"):
        _convert(text_pdf, max_pdf_chars_per_page=500, pdf_backend=backend)
    assert LINE in _convert(text_pdf, max_pdf_chars_per_page=5000, pdf_backend=backend)


@pytest.mark.parametrize("backend", ["auto", "pdfminer"])
def test_document_limit(text_pdf: Path, backend: str) -> None:
    # Each page fits on its own; the two together do not.
    with pytest.raises(ResourceLimitException, match="max_pdf_chars\\)"):
        _convert(text_pdf, max_pdf_chars=1200, pdf_backend=backend)
    assert LINE in _convert(text_pdf, max_pdf_chars=5000, pdf_backend=backend)


def test_zero_means_unlimited(text_pdf: Path) -> None:
    assert LINE in _convert(text_pdf, max_pdf_chars=0, max_pdf_chars_per_page=0)


def test_legacy_text_path_counts_pages_too(text_pdf: Path) -> None:
    with pytest.raises(ResourceLimitException, match="max_pdf_chars_per_page"):
        _convert(
            text_pdf,
            max_pdf_chars_per_page=500,
            pdf_reading_order="simple",
            pdf_reflow=False,
        )
