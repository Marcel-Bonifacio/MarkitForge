# SPDX-FileCopyrightText: 2026-present MarkitForge contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Size caps for the images that go to OCR.

A page rendered at 300 DPI or a picture embedded in a document can be far
larger than a vision model needs, and decoding or encoding it costs memory
in proportion. ``max_image_pixels`` caps what is decoded or rendered and
``max_image_bytes`` caps what is sent to the service. Both are keyword
arguments to ``convert()`` (or ``[limits]`` in the config file); 0 means
unlimited. An image over a cap is skipped with a warning; the rest of the
document converts as usual.
"""

import math
from dataclasses import dataclass
from typing import Any, Mapping

from markitforge._exceptions import ResourceLimitException

# Pixels of one picture or rendered page: 40 megapixels, about an A3 page
# at 300 DPI.
DEFAULT_MAX_IMAGE_PIXELS = 40_000_000
# Encoded bytes of one picture sent to the service.
DEFAULT_MAX_IMAGE_BYTES = 20 * 1024 * 1024


def _limit(kwargs: Mapping[str, Any], name: str, default: int) -> int:
    """A non-negative integer limit from kwargs; 0 means unlimited."""
    value = kwargs.get(name)
    if value is None:
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a whole number, got {value!r}") from None
    if number < 0:
        raise ValueError(f"{name} must be 0 (unlimited) or more, got {number}")
    return number


@dataclass(frozen=True)
class OCRLimits:
    """The configured caps; see the module docstring."""

    max_image_pixels: int = DEFAULT_MAX_IMAGE_PIXELS
    max_image_bytes: int = DEFAULT_MAX_IMAGE_BYTES

    @classmethod
    def from_kwargs(cls, kwargs: Mapping[str, Any]) -> "OCRLimits":
        return cls(
            max_image_pixels=_limit(
                kwargs, "max_image_pixels", DEFAULT_MAX_IMAGE_PIXELS
            ),
            max_image_bytes=_limit(kwargs, "max_image_bytes", DEFAULT_MAX_IMAGE_BYTES),
        )

    def check_pixels(self, width: float, height: float, scale: float = 1.0) -> None:
        """Refuse a picture of width x height, each side times ``scale``.

        Call it before rendering (with the page size in points and the
        render scale) or before decoding (with the size from the header).
        """
        if self.max_image_pixels <= 0:
            return
        # Renderers round each side up.
        pixels = math.ceil(width * scale) * math.ceil(height * scale)
        if pixels > self.max_image_pixels:
            raise ResourceLimitException(
                f"The image would be {pixels:,} pixels, more than "
                f"max_image_pixels ({self.max_image_pixels:,})."
            )

    def check_bytes(self, size: int) -> None:
        """Refuse a picture of ``size`` encoded bytes."""
        if self.max_image_bytes <= 0:
            return
        if size > self.max_image_bytes:
            raise ResourceLimitException(
                f"The image is {size:,} bytes, more than "
                f"max_image_bytes ({self.max_image_bytes:,})."
            )
