import logging

import numpy as np
import pymupdf

logger = logging.getLogger(__name__)

ZOOM = 2
MIN_CONTRAST = 30  # out of 255
MIN_FONT_SIZE = 4


def get_visible_text(page: pymupdf.Page) -> str:
    """Return only the text that a person reading the page can see."""
    # Draw the page, to compare the text with what is really visible
    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(ZOOM, ZOOM), colorspace=pymupdf.csGRAY, alpha=False
    )
    image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
        pixmap.height, pixmap.stride
    )

    lines = []
    hidden_count = 0

    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            visible = []
            for span in line["spans"]:
                if not span["text"].strip() or _is_visible(span, page, image):
                    visible.append(span["text"])
                else:
                    hidden_count += 1
            lines.append("".join(visible))

    if hidden_count == 0:
        return page.get_text("text").strip()

    logger.warning("Removed hidden text from page %d", page.number + 1)
    return "\n".join(line for line in lines if line.strip())


def _is_visible(span: dict, page: pymupdf.Page, image: np.ndarray) -> bool:
    if span["size"] < MIN_FONT_SIZE:
        return False

    area = pymupdf.Rect(span["bbox"]) * page.rotation_matrix * ZOOM
    area.normalize()
    # Leave out the edges, where the line above or below could appear
    margin = area.height * 0.2
    top, bottom = max(0, int(area.y0 + margin)), max(0, int(area.y1 - margin))
    left, right = max(0, int(area.x0)), max(0, int(area.x1))
    part = image[top:bottom, left:right]

    # White text on white paper has no difference between its pixels
    return part.size > 0 and int(part.max()) - int(part.min()) >= MIN_CONTRAST
