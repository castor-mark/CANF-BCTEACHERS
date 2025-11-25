# orchestrator.py
# Main workflow coordinator for BC Teachers' Pension Plan data collection

import os
import sys
import logging
from datetime import datetime

# Import project modules
import config
import logger_setup
from scraper import BCTeachersDownloader
from parser import BCTeachersPDFParser
from file_generator import BCTeachersFileGenerator

# Setup logging
logger = logging.getLogger(__name__)


class BCTeachersOrchestrator:
    """Coordinates the complete data collection workflow"""

    def __init__(self):
        self.logger = logger
        self.downloader = None
        self.parser = None
        self.generator = None

    def run_complete_workflow(self):
        """
        Execute complete workflow:
        1. Download PDFs
        2. Parse investment data
        3. Generate output files (DATA, META, ZIP)
        """

        self.logger.info("")
        self.logger.info("="*80)
        self.logger.info("BC TEACHERS' PENSION PLAN - DATA COLLECTION WORKFLOW")
        self.logger.info("="*80)
        self.logger.info(f"Run timestamp: {config.RUN_TIMESTAMP}")
        self.logger.info(f"Target year: {config.TARGET_YEAR if config.TARGET_YEAR else 'Latest'}")
        self.logger.info(f"Process all years: {config.PROCESS_ALL_YEARS}")
        self.logger.info("="*80)
        self.logger.info("")

        try:
            # =================================================================
            # STEP 1: Download PDFs
            # =================================================================
            self.logger.info("")
            self.logger.info("STEP 1: DOWNLOADING ANNUAL REPORTS")
            self.logger.info("-"*80)

            self.downloader = BCTeachersDownloader()
            downloaded_files = self.downloader.download_reports()

            if not downloaded_files:
                self.logger.error("No PDF files downloaded. Aborting workflow.")
                return {
                    'status': 'failed',
                    'step': 'download',
                    'error': 'No PDF files downloaded'
                }

            self.logger.info(f"✓ Downloaded {len(downloaded_files)} report(s)")
            self.logger.info("")

            # =================================================================
            # STEP 2: Parse Investment Data
            # =================================================================
            self.logger.info("")
            self.logger.info("STEP 2: PARSING INVESTMENT TABLES")
            self.logger.info("-"*80)

            self.parser = BCTeachersPDFParser()
            parsed_results = []

            for file_info in downloaded_files:
                year = file_info['year']
                pdf_path = file_info['file_path']

                self.logger.info(f"Parsing {year} report...")

                result = self.parser.parse_pdf(pdf_path)

                if result['status'] in ['success', 'partial']:
                    parsed_results.append(result)
                    investment_count = len(result['investments']) if result['investments'] else 0
                    self.logger.info(f"  ✓ {year}: Extracted {investment_count} categories")
                else:
                    self.logger.error(f"  ✗ {year}: Failed to parse")

            if not parsed_results:
                self.logger.error("No data successfully parsed. Aborting workflow.")
                return {
                    'status': 'failed',
                    'step': 'parsing',
                    'error': 'No data successfully parsed'
                }

            self.logger.info(f"✓ Parsed {len(parsed_results)} report(s)")
            self.logger.info("")

            # =================================================================
            # STEP 3: Generate Output Files
            # =================================================================
            self.logger.info("")
            self.logger.info("STEP 3: GENERATING OUTPUT FILES")
            self.logger.info("-"*80)

            self.generator = BCTeachersFileGenerator()
            output_files = self.generator.generate_output_files(parsed_results)

            self.logger.info(f"✓ Generated output files in: {output_files['output_dir']}")
            self.logger.info("")

            # =================================================================
            # WORKFLOW SUMMARY
            # =================================================================
            self.logger.info("")
            self.logger.info("="*80)
            self.logger.info("WORKFLOW COMPLETED SUCCESSFULLY")
            self.logger.info("="*80)
            self.logger.info(f"Downloaded:       {len(downloaded_files)} PDF(s)")
            self.logger.info(f"Parsed:           {len(parsed_results)} report(s)")
            self.logger.info(f"Output directory: {output_files['output_dir']}")
            self.logger.info("")
            self.logger.info("Generated files:")
            self.logger.info(f"  - DATA: {os.path.basename(output_files['data_file'])}")
            self.logger.info(f"  - META: {os.path.basename(output_files['meta_file'])}")
            self.logger.info(f"  - ZIP:  {os.path.basename(output_files['zip_file'])}")
            self.logger.info("="*80)

            # Print summary to console
            print("\n" + "="*80)
            print("BC TEACHERS' PENSION PLAN - DATA COLLECTION COMPLETE")
            print("="*80)
            print(f"Reports processed: {len(parsed_results)}")
            print(f"Output directory:  {output_files['output_dir']}")
            print("\nGenerated files:")
            print(f"  - {os.path.basename(output_files['data_file'])}")
            print(f"  - {os.path.basename(output_files['meta_file'])}")
            print(f"  - {os.path.basename(output_files['zip_file'])}")
            print("="*80 + "\n")

            return {
                'status': 'success',
                'downloaded_files': downloaded_files,
                'parsed_results': parsed_results,
                'output_files': output_files
            }

        except Exception as e:
            self.logger.error(f"Workflow failed with error: {e}", exc_info=True)
            print(f"\n[ERROR] Workflow failed: {e}\n")
            return {
                'status': 'failed',
                'error': str(e)
            }


def main():
    """Main entry point"""

    # Setup logging
    logger_setup.setup_logging()

    # Display startup banner
    print("\n" + "="*80)
    print("BC TEACHERS' PENSION PLAN - AUTOMATED DATA COLLECTION")
    print("="*80)
    print(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Config: Target year = {config.TARGET_YEAR if config.TARGET_YEAR else 'Latest'}")
    print(f"        Process all = {config.PROCESS_ALL_YEARS}")
    print("="*80 + "\n")

    # Run workflow
    orchestrator = BCTeachersOrchestrator()
    result = orchestrator.run_complete_workflow()

    # Exit code
    if result['status'] == 'success':
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()
