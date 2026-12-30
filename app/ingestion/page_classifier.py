
import logging

import pymupdf

logger = logging.getLogger(__name__)

IMAGE_COVERAGE_THRESHOLD = 0.50


class PageClassifier:

    def classify_page(self, page):

        logger.info("Starting PDF page classification")

        # Step 1: Extract text
        text = page.get_text("text").strip()

        if text:
            logger.info("Text detected on PDF page")
        else:
            logger.info("No extractable text detected on PDF page")

        # Step 2: Extract image information
        images = page.get_images(full=True)
        image_info = page.get_image_info(xrefs=True)

        logger.info("Embedded images detected: %s", len(images))
        logger.info("Image instances detected: %s", len(image_info))

        # Step 3: Calculate total image area
        total_image_area = 0

        page_rect = page.rect
        page_area = page_rect.get_area()

        for image in image_info:
            bbox = pymupdf.Rect(image["bbox"])
            bbox = bbox & page_rect
            total_image_area += bbox.get_area()

        logger.info("Total image area: %s", total_image_area)
        logger.info("PDF page area: %s", page_area)

        # Step 4: Calculate image coverage
        image_coverage = (
            total_image_area / page_area
            if page_area > 0
            else 0
        )

        logger.info(
            "Image coverage: %.2f%%",
            image_coverage * 100
        )

        # Step 5: Classify page
        if text and image_coverage < IMAGE_COVERAGE_THRESHOLD:
            page_type = "digital"

        elif text and image_coverage >= IMAGE_COVERAGE_THRESHOLD:
            page_type = "mixed"

        elif not text and total_image_area > 0:
            page_type = "scanned"

        else:
            page_type = "blank"

        logger.info("PDF page classified as: %s", page_type)

        return page_type
