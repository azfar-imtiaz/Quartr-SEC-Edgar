# Quartr Test

This project is a FastAPI application for fetching 10-K reports from SEC API, and converting them to PDF format.

## Information about this project
This project exposes a single POST endpoint through FastAPI that allows the user to specify a list of company names. 
This endpoint will process the company names sequentially. For each company, the following steps take place:
- Retrieve CIK number using the lookup dictionary provided by SEC
- Follow the steps outlined in [here](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) to retrieve the latest 10-K report for this company
- Download the 10-K report to a temporary directory in .htm format
- Use playwright to load the .htm file in a headless browser and convert to PDF format
- Save the PDF file to the specified output directory in the .env file

The endpoint returns a JSON response containing the path to the PDF file for each company, as well as the companies for which a failure was encountered. 

Example response:
```json
{
  "successful_conversions": {
    "NETFLIX INC": "./pdf_10k_reports/nflx-20251231.pdf",
    "GOLDMAN SACHS GROUP INC": "./pdf_10k_reports/gs-20251231.pdf",
    "Alphabet Inc.": "./pdf_10k_reports/goog-20251231.pdf",
    "Apple Inc.": "./pdf_10k_reports/aapl-20250927.pdf",
    "AMAZON COM INC": "./pdf_10k_reports/amzn-20251231.pdf",
    "Meta Platforms, Inc.": "./pdf_10k_reports/meta-20251231.pdf"
  },
  "failed_conversions": {
    "Invalid company": "CIK not found for company 'Invalid company'"
  }
}
```

### Additional information
- A User-Agent header is required to fetch data from SEC API
  - This requires the name of the application and an email address
  - The format is specified in `.env.example`
- The list of company names provided in the POST request are deduplicated to avoid potential re-processing of same companies
- If the output directory specified in .env file does not exist or the path is invalid, an error will be thrown at app startup
- At the first company being processed, companies and their CIK numbers will be loaded into a cached dict
  - This data is retrieved and from [here](https://www.sec.gov/files/company_tickers.json)
  - This data is reformatted to provide O(1) lookups for each company
- A delay of 0.2 seconds is added between each request to SEC API to comfortably stay under their max 10 requests / second limitation
- 10-K reports are download in .htm format to a temporary directory, and they are removed once all companies in the request are processed

## Assumptions
- The company names being provided as input match exactly the company names [here](https://www.sec.gov/files/company_tickers.json)
  - Otherwise, the fetching of 10-K reports will fail
- For each company, it is required to _only_ fetch the latest 10-K report
- There is no cleaning or parsing of the 10-K report required
  - The objective is simply to fetch the 10-K report and save it to PDF format

## What could be improved
There are several improvements that I would have liked to add had there been more time:
- Standardize company names in tickers dict. Apply same standardization to company names in input request
  - This way, the company names in the input request will not have to exactly match the company names [here](https://www.sec.gov/files/company_tickers.json)
- Ability to fetch multiple 10-K reports per company
  - From lines 108-111 in `sec_client.py`, currently the code breaks out of the loop when the first 10-K form is found
  - This is because this is the index of the _latest_ 10-K report
  - However, this can quite easily be modified to store indices of _all_ 10-K report indices, and then fetch all these reports
  - I would have capped this to a maximum of last 5 years
  - Not sure if this was a requirement in the test
- Provide a `docker-compose.yml` file for easier setup
- Add better exception handling
- Add a more extensive way to filter out duplicate company names in the input to the POST endpoint
  - This could include lowercase-ing the companies, stripping out special characters, fuzzy matching etc.
  - I did not spend a lot of time on this as this didn't seem the most important thing to focus on
- Create the `OUTPUT_DIR` specified in .env file if it doesn't exist, instead of exiting prematurely
- Parallel processing of multiple files. The pipeline could be restructured like this:
  - First, fetch the 10-K reports for all companies and save them to .htm format
    - This could be parallelized using something like `ThreadPoolExecutor` or `multiprocessing`
  - Second, convert the .htm files to PDF format
    - This could be parallelized using the async method provided by Playwright
  - However, there are complications to be considered here, such as parallelization hitting the max 10 requests / second limitation.

## Getting Started

### Prerequisites

- Python 3.13 or higher
- [uv](https://docs.astral.sh/uv/) package manager

### Installation

1. **Install uv**   
    Follow the instructions [here](https://docs.astral.sh/uv/getting-started/installation/) to install uv on your computer.

2. Clone the repository

3. **Install dependencies**:
   ```
   uv sync
   ```

4. **Install Playwright browsers**:
   ```
   uv run playwright install chromium
   ```
   This is required for the conversion of the 10-K reports to PDF format.

5. **Set up environment variables**:
   ```bash
   # Copy the example environment file
   cp .env.example.py .env
   ```

   Edit the `.env` file with your configuration:
   ```
   # SEC API
   SEC_USER_AGENT=YourAppName (your-email@example.com)

   # Path to output directory for PDF reports
   OUTPUT_DIR=./pdf_10k_reports
   ```
   **NOTE**: If `OUTPUT_DIR` does not exist or is an invalid path, then an error will be thrown when running the project.

### Running the Application

1. **Start the FastAPI server**:
   ```
   cd quartr-test/
   uv run uvicorn app.main:app
   ```

2. **Access the application**:
   - API documentation: http://localhost:8000/docs
   - API base URL: http://localhost:8000

### Usage

Send a POST request to `/fetch-10k-reports` with a list of company names. Here is a sample request:

```bash
curl -X POST "http://localhost:8000/fetch-10k-reports" \
     -H "Content-Type: application/json" \
     -d '{"company_names": ["Apple Inc.", "Alphabet Inc.", "Meta Platforms, Inc.", "AMAZON COM INC", "NETFLIX INC", "GOLDMAN SACHS GROUP INC"]}'
```

The application will:
1. Fetch the latest 10-K reports for the specified companies in .htm format
2. Convert the HTM reports to PDF format using Playwright
3. Save the PDF files to the configured output directory
4. Return a response with successful and failed conversions

### Project Structure

```
quartr-test/
    app/
        main.py                    # FastAPI application entry point
        config.py                  # Configuration settings
        fetch_convert_pipeline.py  # Main pipeline logic
        sec_client.py              # SEC Edgar API client
        pdf_converter.py           # PDF conversion utilities
    pyproject.toml                 # Project dependencies and metadata
    uv.lock                        # Dependency lock file
    .env                           # Environment variables
    README.md                      # README file
```
