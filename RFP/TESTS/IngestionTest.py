
import unittest
import pandas as pd
import json
import tempfile
import os
import zipfile
import xml.etree.ElementTree as ET
from unittest.mock import patch, mock_open, MagicMock
from io import StringIO, BytesIO
import pytest
import base64


class DataIngestionModule:
    """Enhanced ingestion module supporting multiple file formats"""
    
    def __init__(self, config=None):
        self.config = config or {}
        self.supported_formats = [
            'csv', 'json', 'parquet', 'excel', 'xlsx', 'xls', 
            'pdf', 'docx', 'txt', 'xml', 'html', 'yaml', 'yml',
            'tsv', 'orc', 'avro', 'hdf5', 'h5', 'feather'
        ]
    
    def ingest_csv(self, file_path, **kwargs):
        """Ingest CSV file"""
        try:
            df = pd.read_csv(file_path, **kwargs)
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"CSV ingestion failed: {str(e)}")
    
    def ingest_tsv(self, file_path, **kwargs):
        """Ingest TSV file"""
        try:
            kwargs.setdefault('sep', '\t')
            df = pd.read_csv(file_path, **kwargs)
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"TSV ingestion failed: {str(e)}")
    
    def ingest_json(self, file_path, **kwargs):
        """Ingest JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                df = pd.json_normalize(data)
            elif isinstance(data, dict):
                df = pd.json_normalize([data])
            else:
                raise ValueError("JSON must contain list or dict")
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"JSON ingestion failed: {str(e)}")
    
    def ingest_excel(self, file_path, **kwargs):
        """Ingest Excel file (xlsx, xls)"""
        try:
            # Handle multiple sheets
            sheet_name = kwargs.pop('sheet_name', 0)
            df = pd.read_excel(file_path, sheet_name=sheet_name, **kwargs)
            
            if isinstance(df, dict):  # Multiple sheets
                # Combine all sheets or return first one
                if self.config.get('combine_sheets', False):
                    combined_df = pd.concat(df.values(), ignore_index=True)
                    return self._validate_data(combined_df)
                else:
                    # Return first sheet
                    first_sheet = next(iter(df.values()))
                    return self._validate_data(first_sheet)
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"Excel ingestion failed: {str(e)}")
    
    def ingest_pdf(self, file_path, **kwargs):
        """Ingest PDF file (extract text or tables)"""
        try:
            # This would typically use libraries like PyPDF2, pdfplumber, or tabula-py
            # For testing, we'll simulate the functionality
            extraction_method = kwargs.get('method', 'text')
            
            if extraction_method == 'text':
                # Simulate text extraction
                text_content = self._extract_pdf_text(file_path)
                df = pd.DataFrame({'content': [text_content]})
            elif extraction_method == 'tables':
                # Simulate table extraction
                df = self._extract_pdf_tables(file_path)
            else:
                raise ValueError(f"Unsupported PDF extraction method: {extraction_method}")
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"PDF ingestion failed: {str(e)}")
    
    def ingest_docx(self, file_path, **kwargs):
        """Ingest DOCX file"""
        try:
            # This would typically use python-docx library
            content = self._extract_docx_content(file_path)
            
            extraction_type = kwargs.get('type', 'text')
            if extraction_type == 'text':
                df = pd.DataFrame({'content': [content['text']]})
            elif extraction_type == 'tables':
                df = content['tables']
            else:
                df = pd.DataFrame({'content': [content['text']], 'tables': [str(content['tables'])]})
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"DOCX ingestion failed: {str(e)}")
    
    def ingest_txt(self, file_path, **kwargs):
        """Ingest TXT file"""
        try:
            encoding = kwargs.get('encoding', 'utf-8')
            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            # Option to split by lines or keep as single content
            if kwargs.get('split_lines', False):
                lines = content.strip().split('\n')
                df = pd.DataFrame({'line_number': range(1, len(lines)+1), 'content': lines})
            else:
                df = pd.DataFrame({'content': [content]})
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"TXT ingestion failed: {str(e)}")
    
    def ingest_xml(self, file_path, **kwargs):
        """Ingest XML file"""
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Convert XML to flat structure
            data = self._xml_to_dict(root)
            df = pd.json_normalize(data)
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"XML ingestion failed: {str(e)}")
    
    def ingest_html(self, file_path, **kwargs):
        """Ingest HTML file (extract tables)"""
        try:
            tables = pd.read_html(file_path, **kwargs)
            if not tables:
                raise ValueError("No tables found in HTML")
            
            # Return first table or combine all tables
            if len(tables) == 1:
                df = tables[0]
            else:
                if self.config.get('combine_tables', False):
                    df = pd.concat(tables, ignore_index=True)
                else:
                    df = tables[0]  # Return first table
            
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"HTML ingestion failed: {str(e)}")
    
    def ingest_yaml(self, file_path, **kwargs):
        """Ingest YAML file"""
        try:
            import yaml
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            df = pd.json_normalize(data if isinstance(data, list) else [data])
            return self._validate_data(df)
        except ImportError:
            raise ValueError("PyYAML library not installed")
        except Exception as e:
            raise ValueError(f"YAML ingestion failed: {str(e)}")
    
    def ingest_parquet(self, file_path, **kwargs):
        """Ingest Parquet file"""
        try:
            df = pd.read_parquet(file_path, **kwargs)
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"Parquet ingestion failed: {str(e)}")
    
    def ingest_feather(self, file_path, **kwargs):
        """Ingest Feather file"""
        try:
            df = pd.read_feather(file_path, **kwargs)
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"Feather ingestion failed: {str(e)}")
    
    def ingest_hdf5(self, file_path, **kwargs):
        """Ingest HDF5 file"""
        try:
            key = kwargs.get('key', 'data')
            df = pd.read_hdf(file_path, key=key, **{k:v for k,v in kwargs.items() if k != 'key'})
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"HDF5 ingestion failed: {str(e)}")
    
    def ingest_orc(self, file_path, **kwargs):
        """Ingest ORC file"""
        try:
            df = pd.read_orc(file_path, **kwargs)
            return self._validate_data(df)
        except Exception as e:
            raise ValueError(f"ORC ingestion failed: {str(e)}")
    
    def auto_detect_format(self, file_path):
        """Auto-detect file format based on extension"""
        _, ext = os.path.splitext(file_path.lower())
        ext = ext.lstrip('.')
        
        format_mapping = {
            'csv': 'csv',
            'tsv': 'tsv',
            'txt': 'txt',
            'json': 'json',
            'xlsx': 'excel',
            'xls': 'excel',
            'pdf': 'pdf',
            'docx': 'docx',
            'xml': 'xml',
            'html': 'html',
            'htm': 'html',
            'yaml': 'yaml',
            'yml': 'yaml',
            'parquet': 'parquet',
            'feather': 'feather',
            'h5': 'hdf5',
            'hdf5': 'hdf5',
            'orc': 'orc'
        }
        
        return format_mapping.get(ext, 'unknown')
    
    def ingest_file(self, file_path, file_format=None, **kwargs):
        """Generic file ingestion with auto-detection"""
        if file_format is None:
            file_format = self.auto_detect_format(file_path)
        
        if file_format not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_format}")
        
        method_name = f"ingest_{file_format}"
        if hasattr(self, method_name):
            return getattr(self, method_name)(file_path, **kwargs)
        else:
            raise ValueError(f"No ingestion method for format: {file_format}")
    
    def _validate_data(self, df):
        """Validate ingested data"""
        if df.empty:
            raise ValueError("Data is empty")
        
        # Check for required columns if specified in config
        if 'required_columns' in self.config:
            missing_cols = set(self.config['required_columns']) - set(df.columns)
            if missing_cols:
                raise ValueError(f"Missing required columns: {missing_cols}")
        
        # Check minimum rows if specified
        if 'min_rows' in self.config and len(df) < self.config['min_rows']:
            raise ValueError(f"Data has {len(df)} rows, minimum required: {self.config['min_rows']}")
        
        return df
    
    def _extract_pdf_text(self, file_path):
        """Mock PDF text extraction"""
        return f"Extracted text from {os.path.basename(file_path)}"
    
    def _extract_pdf_tables(self, file_path):
        """Mock PDF table extraction"""
        return pd.DataFrame({'column1': ['value1', 'value2'], 'column2': ['value3', 'value4']})
    
    def _extract_docx_content(self, file_path):
        """Mock DOCX content extraction"""
        return {
            'text': f"Document content from {os.path.basename(file_path)}",
            'tables': pd.DataFrame({'col1': ['data1'], 'col2': ['data2']})
        }
    
    def _xml_to_dict(self, element):
        """Convert XML element to dictionary"""
        result = {}
        
        # Add attributes
        if element.attrib:
            result.update(element.attrib)
        
        # Add text content
        if element.text and element.text.strip():
            if len(element) == 0:  # No children
                return element.text.strip()
            else:
                result['text'] = element.text.strip()
        
        # Add children
        for child in element:
            child_data = self._xml_to_dict(child)
            if child.tag in result:
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        
        return result if result else None
    
    def batch_ingest(self, file_paths, file_format=None, **kwargs):
        """Ingest multiple files"""
        results = []
        errors = []
        
        for file_path in file_paths:
            try:
                data = self.ingest_file(file_path, file_format, **kwargs)
                results.append({
                    'file': file_path, 
                    'data': data, 
                    'status': 'success',
                    'format': file_format or self.auto_detect_format(file_path)
                })
            except Exception as e:
                errors.append({
                    'file': file_path, 
                    'error': str(e), 
                    'status': 'failed',
                    'format': file_format or self.auto_detect_format(file_path)
                })
        
        return results, errors


class TestDataIngestionModule(unittest.TestCase):
    """Comprehensive test suite for data ingestion module"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.ingestion_module = DataIngestionModule()
        
        # Test data samples
        self.test_csv_data = "id,name,age\n1,John,25\n2,Jane,30\n3,Bob,35"
        self.test_tsv_data = "id\tname\tage\n1\tJohn\t25\n2\tJane\t30\n3\tBob\t35"
        self.test_json_data = [
            {"id": 1, "name": "John", "age": 25},
            {"id": 2, "name": "Jane", "age": 30},
            {"id": 3, "name": "Bob", "age": 35}
        ]
        self.test_xml_data = """<?xml version="1.0"?>
        <data>
            <record id="1">
                <name>John</name>
                <age>25</age>
            </record>
            <record id="2">
                <name>Jane</name>
                <age>30</age>
            </record>
        </data>"""
        self.test_html_data = """
        <html>
            <body>
                <table>
                    <tr><th>Name</th><th>Age</th></tr>
                    <tr><td>John</td><td>25</td></tr>
                    <tr><td>Jane</td><td>30</td></tr>
                </table>
            </body>
        </html>"""
    
    def test_csv_ingestion(self):
        """Test CSV file ingestion"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(self.test_csv_data)
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_csv(temp_file)
            self.assertIsInstance(result, pd.DataFrame)
            self.assertEqual(len(result), 3)
            self.assertEqual(list(result.columns), ['id', 'name', 'age'])
        finally:
            os.unlink(temp_file)
    
    def test_tsv_ingestion(self):
        """Test TSV file ingestion"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tsv', delete=False) as f:
            f.write(self.test_tsv_data)
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_tsv(temp_file)
            self.assertIsInstance(result, pd.DataFrame)
            self.assertEqual(len(result), 3)
            self.assertEqual(list(result.columns), ['id', 'name', 'age'])
        finally:
            os.unlink(temp_file)
    
    def test_json_ingestion(self):
        """Test JSON file ingestion"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(self.test_json_data, f)
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_json(temp_file)
            self.assertIsInstance(result, pd.DataFrame)
            self.assertEqual(len(result), 3)
            self.assertIn('id', result.columns)
        finally:
            os.unlink(temp_file)
    
    def test_txt_ingestion(self):
        """Test TXT file ingestion"""
        test_content = "This is a test file.\nWith multiple lines.\nFor testing purposes."
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(test_content)
            temp_file = f.name
        
        try:
            # Test single content mode
            result = self.ingestion_module.ingest_txt(temp_file)
            self.assertEqual(len(result), 1)
            self.assertIn('content', result.columns)
            
            # Test split lines mode
            result_lines = self.ingestion_module.ingest_txt(temp_file, split_lines=True)
            self.assertEqual(len(result_lines), 3)
            self.assertIn('line_number', result_lines.columns)
        finally:
            os.unlink(temp_file)
    
    def test_xml_ingestion(self):
        """Test XML file ingestion"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as f:
            f.write(self.test_xml_data)
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_xml(temp_file)
            self.assertIsInstance(result, pd.DataFrame)
            self.assertGreater(len(result), 0)
        finally:
            os.unlink(temp_file)
    
    @patch('pandas.read_html')
    def test_html_ingestion(self, mock_read_html):
        """Test HTML file ingestion"""
        mock_df = pd.DataFrame({'Name': ['John', 'Jane'], 'Age': [25, 30]})
        mock_read_html.return_value = [mock_df]
        
        result = self.ingestion_module.ingest_html('test.html')
        
        mock_read_html.assert_called_once()
        self.assertEqual(len(result), 2)
        self.assertIn('Name', result.columns)
    
    @patch('pandas.read_excel')
    def test_excel_ingestion(self, mock_read_excel):
        """Test Excel file ingestion"""
        mock_df = pd.DataFrame({'id': [1, 2], 'name': ['John', 'Jane'], 'age': [25, 30]})
        mock_read_excel.return_value = mock_df
        
        result = self.ingestion_module.ingest_excel('test.xlsx')
        
        mock_read_excel.assert_called_once()
        self.assertEqual(len(result), 2)
        self.assertIn('name', result.columns)
    
    def test_pdf_ingestion_text_mode(self):
        """Test PDF file ingestion in text mode"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_pdf(temp_file, method='text')
            self.assertIsInstance(result, pd.DataFrame)
            self.assertIn('content', result.columns)
        finally:
            os.unlink(temp_file)
    
    def test_pdf_ingestion_tables_mode(self):
        """Test PDF file ingestion in tables mode"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_pdf(temp_file, method='tables')
            self.assertIsInstance(result, pd.DataFrame)
            self.assertGreater(len(result.columns), 0)
        finally:
            os.unlink(temp_file)
    
    def test_docx_ingestion(self):
        """Test DOCX file ingestion"""
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_docx(temp_file, type='text')
            self.assertIsInstance(result, pd.DataFrame)
            self.assertIn('content', result.columns)
        finally:
            os.unlink(temp_file)
    
    def test_auto_format_detection(self):
        """Test automatic format detection"""
        test_cases = [
            ('file.csv', 'csv'),
            ('file.xlsx', 'excel'),
            ('file.json', 'json'),
            ('file.pdf', 'pdf'),
            ('file.docx', 'docx'),
            ('file.txt', 'txt'),
            ('file.xml', 'xml'),
            ('file.html', 'html'),
            ('file.unknown', 'unknown')
        ]
        
        for filename, expected_format in test_cases:
            detected_format = self.ingestion_module.auto_detect_format(filename)
            self.assertEqual(detected_format, expected_format)
    
    def test_unsupported_format_error(self):
        """Test error handling for unsupported formats"""
        with self.assertRaises(ValueError) as context:
            self.ingestion_module.ingest_file('test.unknown_format')
        self.assertIn("Unsupported file format", str(context.exception))
    
    def test_batch_ingestion_mixed_formats(self):
        """Test batch ingestion with mixed file formats"""
        # Create temporary files of different formats
        temp_files = []
        
        # CSV file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(self.test_csv_data)
            temp_files.append(f.name)
        
        # JSON file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(self.test_json_data, f)
            temp_files.append(f.name)
        
        # TXT file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("Sample text content")
            temp_files.append(f.name)
        
        try:
            results, errors = self.ingestion_module.batch_ingest(temp_files)
            
            self.assertEqual(len(results), 3)
            self.assertEqual(len(errors), 0)
            
            # Verify different formats were processed
            formats = [result['format'] for result in results]
            self.assertIn('csv', formats)
            self.assertIn('json', formats)
            self.assertIn('txt', formats)
            
        finally:
            for temp_file in temp_files:
                os.unlink(temp_file)
    
    def test_data_validation_min_rows(self):
        """Test data validation with minimum rows requirement"""
        config = {'min_rows': 5}
        ingestion_module = DataIngestionModule(config)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("id,name\n1,John\n2,Jane")  # Only 2 rows
            temp_file = f.name
        
        try:
            with self.assertRaises(ValueError) as context:
                ingestion_module.ingest_csv(temp_file)
            self.assertIn("minimum required: 5", str(context.exception))
        finally:
            os.unlink(temp_file)
    
    @patch('yaml.safe_load')
    def test_yaml_ingestion(self, mock_yaml_load):
        """Test YAML file ingestion"""
        mock_yaml_load.return_value = [{'name': 'John', 'age': 25}, {'name': 'Jane', 'age': 30}]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("- name: John\n  age: 25\n- name: Jane\n  age: 30")
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_yaml(temp_file)
            self.assertIsInstance(result, pd.DataFrame)
            self.assertEqual(len(result), 2)
        finally:
            os.unlink(temp_file)
    
    def test_file_encoding_handling(self):
        """Test handling of different file encodings"""
        # Test UTF-8 with special characters
        special_content = "Café, naïve, résumé"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(special_content)
            temp_file = f.name
        
        try:
            result = self.ingestion_module.ingest_txt(temp_file, encoding='utf-8')
            self.assertIn(special_content, result.iloc[0]['content'])
        finally:
            os.unlink(temp_file)
    
    def test_error_aggregation_in_batch(self):
        """Test error aggregation in batch processing"""
        file_list = ['valid.csv', 'nonexistent1.csv', 'nonexistent2.csv']
        
        # Create one valid file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(self.test_csv_data)
            file_list[0] = f.name
        
        try:
            results, errors = self.ingestion_module.batch_ingest(file_list)
            
            self.assertEqual(len(results), 1)
            self.assertEqual(len(errors), 2)
            
            # Check error details
            for error in errors:
                self.assertEqual(error['status'], 'failed')
                self.assertIn('nonexistent', error['file'])
        finally:
            os.unlink(file_list[0])


class TestAdvancedFileFormats(unittest.TestCase):
    """Test advanced file format handling"""
    
    def setUp(self):
        self.ingestion_module = DataIngestionModule()
    
    @patch('pandas.read_parquet')
    def test_parquet_ingestion(self, mock_read_parquet):
        """Test Parquet file ingestion"""
        mock_df = pd.DataFrame({'id': [1, 2], 'value': [10, 20]})
        mock_read_parquet.return_value = mock_df
        
        result = self.ingestion_module.ingest_parquet('test.parquet')
        self.assertEqual(len(result), 2)
    
    @patch('pandas.read_feather')
    def test_feather_ingestion(self, mock_read_feather):
        """Test Feather file ingestion"""
        mock_df = pd.DataFrame({'col1': ['a', 'b'], 'col2': [1, 2]})
        mock_read_feather.return_value = mock_df
        
        result = self.ingestion_module.ingest_feather('test.feather')
        self.assertEqual(len(result), 2)
    
    @patch('pandas.read_hdf')
    def test_hdf5_ingestion(self, mock_read_hdf):
        """Test HDF5 file ingestion"""
        mock_df = pd.DataFrame({'data': [1, 2, 3]})
        mock_read_hdf.return_value = mock_df
        
        result = self.ingestion_module.ingest_hdf5('test.h5', key='dataset')
        self.assertEqual(len(result), 3)
    
    @patch('pandas.read_orc')
    def test_orc_ingestion(self, mock_read_orc):
        """Test ORC file ingestion"""
        mock_df = pd.DataFrame({'timestamp': ['2023-01-01'], 'value': [100]})
        mock_read_orc.return_value = mock_df
        
        result = self.ingestion_module.ingest_orc('test.orc')
        self.assertEqual(len(result), 1)


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)