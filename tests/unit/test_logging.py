import logging

from app.core.logging_config import setup_logging


def test_setup_logging_enables_info_messages():
    setup_logging()

    logger = logging.getLogger("DocumentProcessor")

    assert logger.isEnabledFor(logging.INFO)