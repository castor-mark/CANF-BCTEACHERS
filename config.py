# config.py
# BC Teachers' Pension Plan Data Collection Configuration

import os
from datetime import datetime

# =============================================================================
# DATA SOURCE CONFIGURATION
# =============================================================================

BASE_URL = 'https://tpp.pensionsbc.ca/annual-report'
PROVIDER_NAME = "BC Teachers' Pension Plan"
DATASET_NAME = 'BCTEACHERS'
COUNTRY = 'Canada'
CURRENCY = 'CAD'

# =============================================================================
# TIMESTAMPED FOLDERS CONFIGURATION
# =============================================================================

# Generate timestamp for this run (format: YYYYMMDD_HHMMSS)
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# Use timestamped folders to avoid conflicts between runs
USE_TIMESTAMPED_FOLDERS = True

# =============================================================================
# PROCESSING CONFIGURATION
# =============================================================================

# Target year for data extraction
# Set to None to auto-detect most recent year (latest available)
# Format: 2024, 2023, etc.
TARGET_YEAR = 2022   # Options: None (latest), 2024, 2023, 2022, etc.

# When set to True, process all available years from the page
PROCESS_ALL_YEARS = False

# =============================================================================
# WEB SCRAPING SELECTORS
# =============================================================================

SELECTORS = {
    # Main container for annual reports
    'reports_container': 'div.container-fluid',
    'reports_section_heading': 'h4',  # "Read our most recent annual reports"

    # Report links - direct <p> tags containing links
    'report_paragraphs': 'p',
    'report_link': 'a',
    'report_date_span': 'span[style*="font-size:0.8em"]',

    # PDF link pattern matching
    # 2024: /documents/d/teachers/tpp-2024-annual-report
    # 2023: /documents/1594030/1619608/(PDF)+2023+Annual+report.pdf/...
    'pdf_link_patterns': [
        '/documents/d/teachers/tpp-{year}-annual-report',
        '/documents/.*{year}.*[Aa]nnual.*[Rr]eport.*\\.pdf'
    ]
}

# =============================================================================
# PDF PARSING CONFIGURATION
# =============================================================================

# Keywords to find "INVESTMENT PORTFOLIO" or "INVESTMENTS HELD" table
PDF_TABLE_KEYWORDS = [
    "INVESTMENT PORTFOLIO",
    "INVESTMENTS HELD",
    "Investment Portfolio",
    "as at December 31"
]

# Table column headers to look for
PDF_TABLE_HEADERS = [
    "Market value",
    "($ millions)",
    "Asset mix"
]

# Investment category names in PDF (map to output codes)
# These names appear in the leftmost column of the INVESTMENT PORTFOLIO table
PDF_INVESTMENT_NAMES = {
    'SHORTTERMINVESTMENTS': ['Short-term', 'Short-Term', 'SHORT-TERM'],
    'LEVERAGE': ['Leverage', 'LEVERAGE'],
    'BONDS': ['Bonds', 'BONDS'],
    'CREDIT': ['Credit', 'CREDIT'],
    'MORTGAGES': ['Mortgages', 'MORTGAGES'],
    'DOMESTICEQUITIES': ['Canadian equities', 'Canadian Equities', 'CANADIAN EQUITIES'],
    'DEVELOPEDEQUITIES': ['Global equities', 'Global Equities', 'GLOBAL EQUITIES'],
    'EMEQUITIES': ['Emerging markets equities', 'Emerging Markets', 'EMERGING MARKETS EQUITIES'],
    'REALESTATE': ['Real estate', 'Real Estate', 'REAL ESTATE'],
    'PRIVATEEQUITY': ['Private equity', 'Private Equity', 'PRIVATE EQUITY'],
    'INFRASTRUCTURE': ['Infrastructure and renewable resources', 'Infrastructure', 'INFRASTRUCTURE AND RENEWABLE RESOURCES'],
    'CENTRCURMANAGE': ['Centralized currency management', 'Centralized Currency Management', 'CENTRALIZED CURRENCY MANAGEMENT'],
    'CASH': ['Cash and unsettled trades', 'Cash', 'CASH AND UNSETTLED TRADES'],
    'OTHER': ['Other', 'OTHER'],
    'TOTAL': ['Total investments', 'Total Investments', 'TOTAL INVESTMENTS', 'Total']
}

# =============================================================================
# OUTPUT COLUMN STRUCTURE (EXACT ORDER - DO NOT CHANGE)
# =============================================================================

# Based on CANF_BCTEACHERS_DATA_20240829 - DATA.csv
# Column order is ABSOLUTE and must match exactly
# Row 0: Codes
# Row 1: Descriptions
# Row 2+: Year, then 15 investment values

OUTPUT_COLUMNS = [
    {
        'code': 'BCTEACHERS.SHORTTERMINVESTMENTS.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Short-Term',
        'asset': 'SHORTTERMINVESTMENTS',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',  # From "Market value ($ millions)" column
        'multiplier': 0.0  # Already in millions
    },
    {
        'code': 'BCTEACHERS.LEVERAGE.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Leverage',
        'asset': 'LEVERAGE',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.BONDS.LEVEL.REPORTED.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Bonds',
        'asset': 'BONDS',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.CREDIT.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Credit',
        'asset': 'CREDIT',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.MORTGAGES.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Mortgages',
        'asset': 'MORTGAGES',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.DOMESTICEQUITIES.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Canadian Equities',
        'asset': 'DOMESTICEQUITIES',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.DEVELOPEDEQUITIES.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Global Equities',
        'asset': 'DEVELOPEDEQUITIES',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.EMEQUITIES.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Emerging Markets',
        'asset': 'EMEQUITIES',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.REALESTATE.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Real Estate',
        'asset': 'REALESTATE',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.PRIVATEEQUITY.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Private Equity',
        'asset': 'PRIVATEEQUITY',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.INFRASTRUCTURE.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Infrastructure and Renewable Resources',
        'asset': 'INFRASTRUCTURE',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.CENTRCURMANAGE.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Centralized currency management',
        'asset': 'CENTRCURMANAGE',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.CASH.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Cash and unsettled trades',
        'asset': 'CASH',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.OTHER.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Other',
        'asset': 'OTHER',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    },
    {
        'code': 'BCTEACHERS.TOTAL.LEVEL.NONE.A.1@BCTEACHERS',
        'description': 'BC Teacher Pension Plan: Total',
        'asset': 'TOTAL',
        'metric': 'LEVEL',
        'unit': 'CAD millions',
        'source': 'table',
        'multiplier': 0.0
    }
]

# =============================================================================
# METADATA STANDARD FIELDS
# =============================================================================

METADATA_DEFAULTS = {
    'FREQUENCY': 'A',  # Annual
    'AGGREGATION_TYPE': 'END_OF_PERIOD',
    'UNIT_TYPE': 'LEVEL',
    'DATA_TYPE': 'CURRENCY',
    'DATA_UNIT': CURRENCY,
    'SEASONALLY_ADJUSTED': 'NSA',
    'ANNUALIZED': False,
    'PROVIDER_MEASURE_URL': BASE_URL,
    'PROVIDER': 'AfricaAI',
    'SOURCE': 'BCTEACHERS',
    'SOURCE_DESCRIPTION': PROVIDER_NAME,
    'COUNTRY': COUNTRY,
    'DATASET': DATASET_NAME
}

# Metadata file columns
METADATA_COLUMNS = [
    'CODE',
    'DESCRIPTION',
    'FREQUENCY',
    'MULTIPLIER',
    'AGGREGATION_TYPE',
    'UNIT_TYPE',
    'DATA_TYPE',
    'DATA_UNIT',
    'SEASONALLY_ADJUSTED',
    'ANNUALIZED',
    'PROVIDER_MEASURE_URL',
    'PROVIDER',
    'SOURCE',
    'SOURCE_DESCRIPTION',
    'COUNTRY',
    'DATASET'
]

# =============================================================================
# DATE FORMATS
# =============================================================================

DATE_FORMAT_OUTPUT = '%Y'  # Annual format (YYYY)
DATETIME_FORMAT_META = '%Y-%m-%d %H:%M:%S'
FILENAME_DATE_FORMAT = '%Y%m%d'

# =============================================================================
# BROWSER CONFIGURATION
# =============================================================================

HEADLESS_MODE = False
DEBUG_MODE = True
WAIT_TIMEOUT = 20
PAGE_LOAD_DELAY = 3
DOWNLOAD_WAIT_TIME = 10  # Wait time for PDF download

# =============================================================================
# DOWNLOAD CONFIGURATION
# =============================================================================

# Parallel downloads (faster for multiple years)
# Note: 2024 report uses page-based download, so we use sequential mode
PARALLEL_DOWNLOADS = False
MAX_WORKERS = 3
DOWNLOAD_DELAY = 1.0  # Seconds between requests

# =============================================================================
# OUTPUT CONFIGURATION
# =============================================================================

# Base directories
BASE_DOWNLOAD_DIR = './downloads'
BASE_OUTPUT_DIR = './output'
BASE_LOG_DIR = './logs'

# Apply timestamping if enabled
if USE_TIMESTAMPED_FOLDERS:
    DOWNLOAD_DIR = os.path.join(BASE_DOWNLOAD_DIR, RUN_TIMESTAMP)
    OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, RUN_TIMESTAMP)
    LOG_DIR = os.path.join(BASE_LOG_DIR, RUN_TIMESTAMP)
else:
    DOWNLOAD_DIR = BASE_DOWNLOAD_DIR
    OUTPUT_DIR = BASE_OUTPUT_DIR
    LOG_DIR = BASE_LOG_DIR

# Latest folder (always contains most recent extraction)
LATEST_OUTPUT_DIR = os.path.join(BASE_OUTPUT_DIR, 'latest')

# File naming patterns
DATA_FILE_PATTERN = 'CANF_BCTEACHERS_DATA_{timestamp}.xls'
META_FILE_PATTERN = 'CANF_BCTEACHERS_META_{timestamp}.xls'
ZIP_FILE_PATTERN = 'CANF_BCTEACHERS_{timestamp}.zip'

# META file headers (matching reference structure)
META_HEADERS = [
    'CODE',
    'CODE_MNEMONIC',
    'DESCRIPTION',
    'FREQUENCY',
    'MULTIPLIER',
    'AGGREGATION_TYPE',
    'UNIT_TYPE',
    'DATA_TYPE',
    'DATA_UNIT',
    'SEASONALLY_ADJUSTED',
    'STATE',
    'ANNUALIZED',
    'PROVIDER_MEASURE_URL',
    'PROVIDER',
    'SOURCE',
    'SOURCE_DESCRIPTION',
    'COUNTRY',
    'DATASET'
]

# Log file naming
LOG_FILE_PATTERN = 'bcteachers_{timestamp}.log'

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================

# Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL = 'DEBUG' if DEBUG_MODE else 'INFO'

# Log format
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# Console output
LOG_TO_CONSOLE = True
LOG_TO_FILE = True

# =============================================================================
# PDF PARSING LIBRARIES
# =============================================================================

# Use pdfplumber for robust text and table extraction
USE_PDFPLUMBER = True  # For text, keyword search, and table extraction

# =============================================================================
# VALIDATION SETTINGS
# =============================================================================

# Validate that all required investment categories are found
REQUIRE_ALL_CATEGORIES = True

# Validate total investments value
VALIDATE_TOTAL = True
TOTAL_TOLERANCE = 100.0  # Allow deviation in millions (for rounding)

# =============================================================================
# ERROR HANDLING
# =============================================================================

# Continue processing even if some PDFs fail
CONTINUE_ON_ERROR = True

# Maximum retries for download failures
MAX_DOWNLOAD_RETRIES = 3
RETRY_DELAY = 2.0  # Seconds between retries
