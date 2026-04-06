import json
import time
import logging
import requests
from pathlib import Path
from typing import Dict, Optional

from app.config import settings


logger = logging.getLogger(__name__)


class SECClient:
    def __init__(self, user_agent: str, request_delay: float):
        self.user_agent = user_agent
        self.request_delay = request_delay
        self._company_tickers: Optional[dict] = None

        self.company_tickers_url = "https://www.sec.gov/files/company_tickers.json"
        self.base_submissions_url = "https://data.sec.gov/submissions/CIK{cik}.json"
        self.base_10k_report_url = "https://sec.gov/Archives/edgar/data/{cik_stripped}/{accession_number_clean}/{primary_document}"

    # --------------- HTTP private helper methods ---------------

    def _get_header(self) -> Dict:
        """
        Helper method that returns User-Agent header required for requests to SEC API
        :return: User-Agent header
        """
        return {
            "User-Agent": self.user_agent,
        }

    def _get(self, url: str, get_json: bool = False) -> str | Dict:
        """
        Helper method for making a GET request to SEC API with proper headers
        :param url: URL to fetch data from
        :param get_json: Boolean parameter to specify whether to return data in JSON format or text format
        :return: Response from SEC API in either JSON or text format
        """
        response = requests.get(url, headers=self._get_header())
        response.raise_for_status()
        # add delay between requests to cater to SEC API's max 10 requests per second limitation
        time.sleep(settings.request_delay)

        return response.json() if get_json else response.text

    # --------------- SEC specific private helper methods ---------------

    def _strip_leading_zeros_from_cik(self, cik: str) -> str:
        """
        Helper method to strip leading zeros from CIK. Required for building URL to 10-K report
        :param cik: CIK to strip leading zeros from
        :return: Stripped CIK
        """
        return cik.lstrip("0")

    def _load_company_tickers(self) -> Dict:
        """
        Helper method to the company tickers (reformatted for faster lookups) from the SEC API
        :return: Dict with company name (lowercase) as key and CIK as value
        """
        if self._company_tickers is None:
            logger.info("Loading company tickers...")
            company_tickers_str = self._get(url=self.company_tickers_url, get_json=False)
            data = json.loads(company_tickers_str)

            self._company_tickers = {}
            for value in data.values():
                # only store CIK, as we don't need anything else for this scope
                self._company_tickers[value['title'].lower()] = str(value['cik_str'])
        return self._company_tickers

    def _get_cik(self, company_name: str) -> str:
        """
        Helper method to get CIK number for the given company with padded leading zeros
        :param company_name: Name of the company to fetch CIK for
        :return: CIK number for the provided company
        """
        company_tickers = self._load_company_tickers()
        company_cik = company_tickers.get(company_name.lower())
        if not company_cik:
            raise ValueError(f"CIK not found for company '{company_name}'")
        return company_cik.zfill(10)

    def _get_company_submissions(self, cik: str) -> Dict:
        """
        Helper method to get submissions from the company using its CIK
        :param cik: CIK for the given company
        :return: Dict containing submissions data from the given company
        """
        submissions_url = self.base_submissions_url.format(cik=cik)
        submissions = self._get(url=submissions_url, get_json=True)
        return submissions

    def _get_latest_10k_metadata(self, submissions: Dict) -> Dict[str, str]:
        """
        Helper method to extract the primary_document and accession_number for latest 10k report from submissions dict
        :param submissions: Dict containing submissions data from the given company
        :return: Dict containing primary_document and accession_number for latest 10k report
        """
        try:
            index_latest_10k_report = -1
            submissions_data = submissions['filings']['recent']
            for i, elem in enumerate(submissions_data['form']):
                if elem == '10-K':
                    # this is the index of the latest 10-K report
                    index_latest_10k_report = i
                    break

            if index_latest_10k_report == -1:
                raise ValueError("No 10-K report found for this company.")

            return {
                'primary_document': submissions_data['primaryDocument'][index_latest_10k_report],
                'accession_number': submissions_data['accessionNumber'][index_latest_10k_report]
            }
        except (KeyError, IndexError) as e:
            raise ValueError(f"Missing key/index error in submissions data: {str(e)}")

    def _build_10k_report_url(self, cik: str, primary_document: str, accession_number: str) -> str:
        """
        Helper method to craft and return the URL to the 10-K report
        :param cik: company CIK
        :param primary_document: primary document
        :param accession_number: accession number
        :return: URL to 10-K report
        """
        cik_stripped = self._strip_leading_zeros_from_cik(cik)
        accession_number_cleaned = accession_number.replace('-', '')

        report_url = self.base_10k_report_url.format(
            cik_stripped=cik_stripped,
            accession_number_clean=accession_number_cleaned,
            primary_document=primary_document
        )
        return report_url

    def _save_10k_report(self, url: str, htm_dir: Path, output_filename: str) -> str:
        """
        Helper method to save report to disk in HTML format
        :param url: URL to 10K report
        :param htm_dir: Path to directory for temporarily storing .htm files
        :param output_filename: Filename for the .htm file
        :return: Path to the saved .htm file
        """
        import os
        report_content = self._get(url=url, get_json=False)
        filepath = os.path.join(htm_dir, output_filename)
        with open(filepath, 'w') as wfile:
            wfile.write(report_content)
        logger.debug("10-K report saved to %s", filepath)
        return filepath

    # --------------- Public methods ---------------

    def get_10k_report(self, company_name: str, htm_dir: Path) -> str:
        """
        Given a company, fetch its latest 10-K report and save it to disk
        :param company_name: Name of the company to fetch 10-K report for
        :param htm_dir: Path to directory for temporarily storing .htm files
        :return: Path to saved .htm file of 10-K report
        """
        company_cik = self._get_cik(company_name)
        company_submissions = self._get_company_submissions(cik=company_cik)
        company_metadata = self._get_latest_10k_metadata(submissions=company_submissions)
        link_to_10k_report = self._build_10k_report_url(
            cik=company_cik,
            primary_document=company_metadata['primary_document'],
            accession_number=company_metadata['accession_number']
        )
        logger.info("Fetching and saving 10-K report temporary path for %s", company_name)
        report_filename = self._save_10k_report(
            url=link_to_10k_report,
            htm_dir=htm_dir,
            output_filename=company_metadata['primary_document']
        )
        return report_filename