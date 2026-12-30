import logging

from app.core.config import settings
from app.core.logging_config import setup_logging


def main():

    setup_logging()

    logger = logging.getLogger(__name__)

    logger.info("%s is starting", settings.APP_NAME)

    print(f"Welcome to {settings.APP_NAME}")

    logger.info("Application initialized successfully")


if __name__ == "__main__":
    main()
