import os
import logging
from pathlib import Path
from playwright.sync_api import Browser

from app.config import settings


logger = logging.getLogger(__name__)


class PDFConverter:
    def convert_htm_to_pdf(self, path_to_report: str, browser: Browser) -> str:
        """
        Given the path to a .htm file, convert it to PDF using Playwright
        :param path_to_report: Path to .htm file
        :param browser: Browser object to load .htm file
        :return: Path to converted .htm file
        """
        filename = Path(path_to_report).stem
        path_to_pdf = os.path.join(settings.output_dir, f"{filename}.pdf")
        logger.debug("Opening new page in browser...")
        page = browser.new_page()

        try:
            page.goto(f"file://{path_to_report}", wait_until="load")
            logger.debug("Converting .htm file to PDF...")
            page.pdf(path=path_to_pdf, format="A4")
        finally:
            page.close()

        return path_to_pdf