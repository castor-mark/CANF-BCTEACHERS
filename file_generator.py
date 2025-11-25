# file_generator.py
# Generates Excel files (DATA and META) and ZIP archive from parsed investment data

import os
import logging
import xlwt
from datetime import datetime
import zipfile
import config

# Setup logging
logger = logging.getLogger(__name__)


class BCTeachersFileGenerator:
    """Generates Excel output files from parsed investment data"""

    def __init__(self):
        self.logger = logger
        self.output_dir = None

    def setup_output_directory(self):
        """Create timestamped output directory"""

        if config.USE_TIMESTAMPED_FOLDERS:
            timestamp = config.RUN_TIMESTAMP
            self.output_dir = os.path.join(config.OUTPUT_DIR, timestamp)
        else:
            self.output_dir = config.OUTPUT_DIR

        os.makedirs(self.output_dir, exist_ok=True)
        self.logger.info(f"Output directory: {self.output_dir}")

        return self.output_dir

    def generate_data_file(self, parsed_results):
        """
        Generate DATA Excel file with investment values.

        Format:
        Row 1: Empty cell + CODE columns
        Row 2: Empty cell + DESCRIPTION columns
        Row 3+: Year + Values

        Args:
            parsed_results: List of dicts from parser with 'year' and 'investments' keys

        Returns:
            Path to generated DATA file
        """

        self.logger.info("Generating DATA Excel file...")

        # Sort results by year (oldest to newest)
        sorted_results = sorted(parsed_results, key=lambda x: x['year'])

        # Create workbook
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('DATA')

        # Get column definitions from config
        columns = config.OUTPUT_COLUMNS

        # Row 1: Empty cell + CODE
        worksheet.write(0, 0, '')
        for col_idx, col_def in enumerate(columns, start=1):
            worksheet.write(0, col_idx, col_def['code'])

        # Row 2: Empty cell + DESCRIPTION
        worksheet.write(1, 0, '')
        for col_idx, col_def in enumerate(columns, start=1):
            worksheet.write(1, col_idx, col_def['description'])

        # Row 3+: Year + Values
        for row_idx, result in enumerate(sorted_results, start=2):
            year = result['year']
            investments = result['investments']

            # Write year in first column
            worksheet.write(row_idx, 0, year)

            # Write investment values
            for col_idx, col_def in enumerate(columns, start=1):
                asset_key = col_def['asset']

                # Get value from investments dict, or empty string if not found
                value = investments.get(asset_key, '')

                # Apply multiplier if value exists
                if value != '' and value is not None:
                    multiplier = col_def.get('multiplier', 0.0)
                    if multiplier != 0.0:
                        value = value * multiplier

                # Write value (empty string if not found)
                worksheet.write(row_idx, col_idx, value)

        # Generate filename
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"CANF_BCTEACHERS_DATA_{date_str}.xls"
        filepath = os.path.join(self.output_dir, filename)

        # Save workbook
        workbook.save(filepath)

        self.logger.info(f"DATA file generated: {filename}")
        self.logger.info(f"  Rows: {len(sorted_results) + 2} (2 header + {len(sorted_results)} data)")
        self.logger.info(f"  Columns: {len(columns) + 1} (1 year + {len(columns)} metrics)")

        return filepath

    def generate_meta_file(self):
        """
        Generate META Excel file with metric metadata.

        Format:
        Row 1: Header row (CODE, CODE_MNEMONIC, DESCRIPTION, ...)
        Row 2+: Metadata for each metric

        Returns:
            Path to generated META file
        """

        self.logger.info("Generating META Excel file...")

        # Create workbook
        workbook = xlwt.Workbook(encoding='utf-8')
        worksheet = workbook.add_sheet('META')

        # META headers
        meta_headers = config.META_HEADERS

        # Write header row
        for col_idx, header in enumerate(meta_headers):
            worksheet.write(0, col_idx, header)

        # Get column definitions
        columns = config.OUTPUT_COLUMNS

        # Write metadata rows
        for row_idx, col_def in enumerate(columns, start=1):
            # Extract metadata from column definition
            code = col_def['code']

            # Generate CODE_MNEMONIC (remove @BCTEACHERS suffix)
            code_mnemonic = code.split('@')[0]

            description = col_def['description']
            frequency = 'A'  # Annual
            multiplier = col_def.get('multiplier', 0.0)

            # Convert multiplier to integer for META file
            if multiplier == 0.0:
                multiplier_value = 6  # Default: millions
            else:
                multiplier_value = int(multiplier)

            aggregation_type = 'END_OF_PERIOD'
            unit_type = 'LEVEL'
            data_type = 'CURRENCY'
            data_unit = 'CAD'
            seasonally_adjusted = 'NSA'
            state = 'ACTIVE'
            annualized = 'FALSE'
            provider_url = config.BASE_URL
            provider = 'AfricaAI'
            source = 'BCTEACHERS'
            source_description = "BC Teacher Pension Plan"
            country = 'CAN'
            dataset = 'CANF'

            # Write row
            row_data = [
                code,
                code_mnemonic,
                description,
                frequency,
                multiplier_value,
                aggregation_type,
                unit_type,
                data_type,
                data_unit,
                seasonally_adjusted,
                state,
                annualized,
                provider_url,
                provider,
                source,
                source_description,
                country,
                dataset
            ]

            for col_idx, value in enumerate(row_data):
                worksheet.write(row_idx, col_idx, value)

        # Generate filename
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"CANF_BCTEACHERS_META_{date_str}.xls"
        filepath = os.path.join(self.output_dir, filename)

        # Save workbook
        workbook.save(filepath)

        self.logger.info(f"META file generated: {filename}")
        self.logger.info(f"  Rows: {len(columns) + 1} (1 header + {len(columns)} metrics)")

        return filepath

    def generate_zip_archive(self, data_file, meta_file):
        """
        Create ZIP archive containing DATA and META files.

        Args:
            data_file: Path to DATA Excel file
            meta_file: Path to META Excel file

        Returns:
            Path to generated ZIP file
        """

        self.logger.info("Creating ZIP archive...")

        # Generate ZIP filename
        date_str = datetime.now().strftime('%Y%m%d')
        zip_filename = f"CANF_BCTEACHERS_{date_str}.zip"
        zip_filepath = os.path.join(self.output_dir, zip_filename)

        # Create ZIP archive
        with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add DATA file
            zipf.write(data_file, os.path.basename(data_file))
            self.logger.info(f"  Added: {os.path.basename(data_file)}")

            # Add META file
            zipf.write(meta_file, os.path.basename(meta_file))
            self.logger.info(f"  Added: {os.path.basename(meta_file)}")

        # Get ZIP file size
        zip_size = os.path.getsize(zip_filepath)
        self.logger.info(f"ZIP archive created: {zip_filename} ({zip_size:,} bytes)")

        return zip_filepath

    def generate_output_files(self, parsed_results):
        """
        Main method to generate all output files (DATA, META, ZIP).

        Args:
            parsed_results: List of dicts from parser with 'year' and 'investments' keys

        Returns:
            Dict with paths to generated files
        """

        self.logger.info("="*60)
        self.logger.info("Generating output files...")
        self.logger.info("="*60)

        # Setup output directory
        output_dir = self.setup_output_directory()

        # Generate DATA file
        data_file = self.generate_data_file(parsed_results)

        # Generate META file
        meta_file = self.generate_meta_file()

        # Generate ZIP archive
        zip_file = self.generate_zip_archive(data_file, meta_file)

        self.logger.info("="*60)
        self.logger.info("All output files generated successfully")
        self.logger.info("="*60)

        return {
            'output_dir': output_dir,
            'data_file': data_file,
            'meta_file': meta_file,
            'zip_file': zip_file
        }


def main():
    """Test the file generator"""
    import logger_setup
    logger_setup.setup_logging()

    # Mock parsed results for testing
    mock_results = [
        {
            'year': '2024',
            'investments': {
                'SHORTTERMINVESTMENTS': 623,
                'LEVERAGE': -4142,
                'BONDS': 10621,
                'CREDIT': 6584,
                'MORTGAGES': 1854,
                'DOMESTICEQUITIES': 1214,
                'DEVELOPEDEQUITIES': 4376,
                'EMEQUITIES': 1144,
                'REALESTATE': 6481,
                'PRIVATEEQUITY': 6663,
                'INFRASTRUCTURE': 5651,
                'CENTRCURMANAGE': 256,
                'CASH': 8,
                'TOTAL': 41333
            }
        },
        {
            'year': '2023',
            'investments': {
                'SHORTTERMINVESTMENTS': 770,
                'LEVERAGE': -3740,
                'BONDS': 9746,
                'CREDIT': 5435,
                'MORTGAGES': 1643,
                'DOMESTICEQUITIES': 1391,
                'DEVELOPEDEQUITIES': 4515,
                'EMEQUITIES': 1266,
                'REALESTATE': 6109,
                'PRIVATEEQUITY': 5959,
                'INFRASTRUCTURE': 4849,
                'CENTRCURMANAGE': -84,
                'TOTAL': 37906
            }
        }
    ]

    # Generate files
    generator = BCTeachersFileGenerator()
    result = generator.generate_output_files(mock_results)

    print("\n" + "="*60)
    print("FILE GENERATION TEST COMPLETE")
    print("="*60)
    print(f"Output directory: {result['output_dir']}")
    print(f"DATA file:        {os.path.basename(result['data_file'])}")
    print(f"META file:        {os.path.basename(result['meta_file'])}")
    print(f"ZIP file:         {os.path.basename(result['zip_file'])}")
    print("="*60)


if __name__ == '__main__':
    main()
