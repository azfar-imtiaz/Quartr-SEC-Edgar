import logging
import tempfile
from pathlib import Path
from typing import List, Dict
from playwright.sync_api import sync_playwright, Browser

from app.sec_client import SECClient
from app.pdf_converter import PDFConverter
from app.config import settings


sec_client = SECClient(user_agent=settings.sec_user_agent, request_delay=settings.request_delay)
pdf_converter = PDFConverter()
logger = logging.getLogger(__name__)


def fetch_10k_reports(company_names: List[str]) -> Dict:
    """
    Given a list of company names, fetch their 10-K reports and save their PDF files to the directory specified in
    config.settings.
    :param company_names: List of company names
    :return: Dict containing successful and failed conversions data for each company
    """
    output = {
        "successful_conversions": {},
        "failed_conversions": {},
    }

    logger.debug("Creating temporary directory to store .htm files in...")
    with tempfile.TemporaryDirectory() as tmp_dir:
        htm_dir = Path(tmp_dir)

        with sync_playwright() as pw:
            try:
                logger.debug("Launching Chromium browser...")
                browser = pw.chromium.launch()
                # using set to remove potential duplicates, factoring in leading/trailing whitespaces
                for company in set([c.strip() for c in company_names]):
                    logger.info("Company being processed: %s", company)
                    try:
                        path_to_pdf_report = _fetch_10k_report(company, htm_dir, browser)
                        output["successful_conversions"][company] = path_to_pdf_report
                        logger.info("Successfully processed %s", company)
                    except Exception as e:
                        logger.error("Failed to process %s", company)
                        output["failed_conversions"][company] = str(e)
            finally:
                logger.debug("Closing the Chromium browser...")
                browser.close()
    return output


def _fetch_10k_report(company_name: str, htm_dir: Path, browser: Browser) -> str:
    """
    Given a company name, fetch its 10-K report, convert it to PDF and store it to the directory specified in
    config.settings.
    :param company_name: Company name
    :param htm_dir: Path to directory for temporarily storing .htm files
    :param browser: Browser object to load .htm file in
    :return: Path to converted PDF file
    """
    report_filepath = sec_client.get_10k_report(company_name, htm_dir)
    path_to_pdf_report = pdf_converter.convert_htm_to_pdf(report_filepath, browser)
    return path_to_pdf_report