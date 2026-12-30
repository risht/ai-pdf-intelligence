import logging

from app.core.config import settings


def setup_logging():

    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_file = settings.LOG_DIR / "application.log"

    logging.basicConfig(
        level=logging.INFO,

        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",

        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ],

        force=True
    )
