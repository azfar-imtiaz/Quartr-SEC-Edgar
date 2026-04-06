import logging
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict

from app.fetch_convert_pipeline import fetch_10k_reports

app = FastAPI()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


class ReportsRequest(BaseModel):
    company_names: List[str]


@app.post("/fetch-10k-reports")
def fetch_convert_reports(request: ReportsRequest) -> Dict:
    output = fetch_10k_reports(company_names=request.company_names)
    return output
