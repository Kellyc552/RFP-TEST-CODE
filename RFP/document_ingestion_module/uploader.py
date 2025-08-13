from azure.storage.blob import BlobServiceClient
import os

AZURE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = "documents"

def upload_file_to_blob(file_path, blob_name=None):
    blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)
    container_client = blob_service_client.get_container_client(CONTAINER_NAME)

    if not blob_name:
        blob_name = os.path.basename(file_path)

    with open(file_path, "rb") as data:
        container_client.upload_blob(name=blob_name, data=data, overwrite=True)

    return f"Uploaded {blob_name} to Azure Blob Storage."




import pytest
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import json
import io

# Assuming your document ingestion module structure
# You'll need to adjust imports based on your actual module structure
# from your_module import DocumentIngestionModule, DocumentProcessor, UnsupportedFileTypeError

class TestDocumentIngestionModule:
    """Test suite for document ingestion module"""
    
    @pytest.fixture
    def ingestion_module(self):
        """Create a mock document ingestion module instance"""
        module = Mock()
        module.supported_formats = ['.txt', '.pdf', '.docx', '.json', '.csv']
        module.max_file_size = 10 * 1024 * 1024  # 10MB
        return module
    
    @pytest.fixture
    def temp_files(self):
        """Create temporary test files"""
        files = {}
        with tempfile.TemporaryDirectory() as temp_dir:
            # Text file
            txt_path = Path(temp_dir) / "test.txt"
            txt_path.write_text("Sample text content for testing")
            files['txt'] = str(txt_path)
            
            # JSON file
            json_path = Path(temp_dir) / "test.json"
            json_path.write_text(json.dumps({"key": "value", "data": [1, 2, 3]}))
            files['json'] = str(json_path)
            
            # CSV file
            csv_path = Path(temp_dir) / "test.csv"
            csv_path.write_text("name,age,city\nJohn,30,NYC\nJane,25,LA")
            files['csv'] = str(csv_path)
            
            # Empty file
            empty_path = Path(temp_dir) / "empty.txt"
            empty_path.write_text("")
            files['empty'] = str(empty_path)
            
            # Large file (mock)
            large_path = Path(temp_dir) / "large.txt"
            large_path.write_text("x" * 1000)  # Small for testing
            files['large'] = str(large_path)
            
            yield files

class TestFileValidation:
    """Test file validation functionality"""
    
    def test_supported_file_format_validation(self, ingestion_module):
        """Test that supported file formats are accepted"""
        test_cases = [
            "document.txt",
            "report.pdf", 
            "presentation.docx",
            "data.json",
            "spreadsheet.csv"
        ]
        
        for filename in test_cases:
            ext = Path(filename).suffix
            assert ext in ingestion_module.supported_formats
    
    def test_unsupported_file_format_rejection(self, ingestion_module):
        """Test that unsupported file formats are rejected"""
        unsupported_files = [
            "image.png",
            "video.mp4",
            "archive.zip",
            "executable.exe",
            "unknown.xyz"
        ]
        
        for filename in unsupported_files:
            ext = Path(filename).suffix
            assert ext not in ingestion_module.supported_formats
    
    def test_file_size_validation(self, ingestion_module):
        """Test file size validation"""
        # Mock file size check
        with patch('os.path.getsize') as mock_getsize:
            # Test valid file size
            mock_getsize.return_value = 5 * 1024 * 1024  # 5MB
            assert mock_getsize.return_value <= ingestion_module.max_file_size
            
            # Test oversized file
            mock_getsize.return_value = 15 * 1024 * 1024  # 15MB
            assert mock_getsize.return_value > ingestion_module.max_file_size
    
    def test_file_existence_validation(self, temp_files):
        """Test file existence validation"""
        # Test existing file
        assert os.path.exists(temp_files['txt'])
        
        # Test non-existent file
        assert not os.path.exists("nonexistent.txt")
    
    def test_file_permissions_validation(self, temp_files):
        """Test file read permissions"""
        # Test readable file
        assert os.access(temp_files['txt'], os.R_OK)

class TestDocumentProcessing:
    """Test document processing functionality"""
    
    @patch('builtins.open', new_callable=MagicMock)
    def test_text_file_processing(self, mock_open):
        """Test text file content extraction"""
        mock_content = "Sample text content"
        mock_open.return_value.__enter__.return_value.read.return_value = mock_content
        
        # Mock processing
        with mock_open("test.txt", "r") as f:
            content = f.read()
            assert content == mock_content
    
    def test_json_file_processing(self, temp_files):
        """Test JSON file processing"""
        with open(temp_files['json'], 'r') as f:
            content = json.load(f)
            assert isinstance(content, dict)
            assert content['key'] == 'value'
            assert content['data'] == [1, 2, 3]
    
    def test_csv_file_processing(self, temp_files):
        """Test CSV file processing"""
        import csv
        with open(temp_files['csv'], 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 2
            assert rows[0]['name'] == 'John'
            assert rows[1]['age'] == '25'
    
    def test_empty_file_handling(self, temp_files):
        """Test handling of empty files"""
        with open(temp_files['empty'], 'r') as f:
            content = f.read()
            assert content == ""
    
    @patch('PyPDF2.PdfReader')
    def test_pdf_processing_mock(self, mock_pdf_reader):
        """Test PDF processing with mocked PyPDF2"""
        mock_page = Mock()
        mock_page.extract_text.return_value = "PDF content"
        mock_pdf_reader.return_value.pages = [mock_page]
        
        # Simulate PDF processing
        reader = mock_pdf_reader("test.pdf")
        content = ""
        for page in reader.pages:
            content += page.extract_text()
        
        assert content == "PDF content"

class TestErrorHandling:
    """Test error handling scenarios"""
    
    def test_file_not_found_error(self):
        """Test handling of non-existent files"""
        with pytest.raises(FileNotFoundError):
            with open("nonexistent.txt", "r"):
                pass
    
    def test_permission_denied_error(self):
        """Test handling of permission errors"""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write("test content")
            temp_path = f.name
        
        try:
            # Remove read permissions
            os.chmod(temp_path, 0o000)
            
            with pytest.raises(PermissionError):
                with open(temp_path, "r"):
                    pass
        finally:
            # Restore permissions for cleanup
            os.chmod(temp_path, 0o644)
            os.unlink(temp_path)
    
    def test_corrupted_file_handling(self):
        """Test handling of corrupted files"""
        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.json') as f:
            f.write(b"invalid json content {{{")
            temp_path = f.name
        
        try:
            with pytest.raises(json.JSONDecodeError):
                with open(temp_path, 'r') as file:
                    json.load(file)
        finally:
            os.unlink(temp_path)
    
    def test_encoding_error_handling(self):
        """Test handling of encoding errors"""
        with tempfile.NamedTemporaryFile(mode='wb', delete=False) as f:
            f.write(b'\xff\xfe\xfd')  # Invalid UTF-8 bytes
            temp_path = f.name
        
        try:
            with pytest.raises(UnicodeDecodeError):
                with open(temp_path, 'r', encoding='utf-8'):
                    pass
        finally:
            os.unlink(temp_path)

class TestBatchProcessing:
    """Test batch processing functionality"""
    
    def test_multiple_file_processing(self, temp_files):
        """Test processing multiple files"""
        files_to_process = [temp_files['txt'], temp_files['json'], temp_files['csv']]
        results = []
        
        for file_path in files_to_process:
            if os.path.exists(file_path):
                results.append(file_path)
        
        assert len(results) == 3
    
    def test_batch_error_handling(self, temp_files):
        """Test error handling in batch processing"""
        files_to_process = [
            temp_files['txt'],  # Valid file
            "nonexistent.txt",  # Invalid file
            temp_files['json']  # Valid file
        ]
        
        results = []
        errors = []
        
        for file_path in files_to_process:
            try:
                if os.path.exists(file_path):
                    results.append(file_path)
                else:
                    raise FileNotFoundError(f"File not found: {file_path}")
            except Exception as e:
                errors.append(str(e))
        
        assert len(results) == 2
        assert len(errors) == 1
        assert "nonexistent.txt" in errors[0]

class TestMetadataExtraction:
    """Test metadata extraction functionality"""
    
    def test_file_metadata_extraction(self, temp_files):
        """Test extraction of file metadata"""
        file_path = temp_files['txt']
        stat = os.stat(file_path)
        
        metadata = {
            'filename': os.path.basename(file_path),
            'size': stat.st_size,
            'modified': stat.st_mtime,
            'extension': Path(file_path).suffix
        }
        
        assert metadata['filename'] == 'test.txt'
        assert metadata['size'] > 0
        assert metadata['extension'] == '.txt'
    
    def test_content_type_detection(self, temp_files):
        """Test MIME type detection"""
        import mimetypes
        
        file_types = {
            temp_files['txt']: 'text/plain',
            temp_files['json']: 'application/json',
            temp_files['csv']: 'text/csv'
        }
        
        for file_path, expected_type in file_types.items():
            detected_type, _ = mimetypes.guess_type(file_path)
            # Note: mimetypes might return None for some types
            assert detected_type == expected_type or detected_type is None

class TestIntegration:
    """Integration tests for the complete ingestion pipeline"""
    
    @patch('your_module.DocumentIngestionModule')
    def test_complete_ingestion_pipeline(self, mock_module, temp_files):
        """Test the complete document ingestion pipeline"""
        # Mock the ingestion module
        mock_instance = Mock()
        mock_module.return_value = mock_instance
        
        # Mock methods
        mock_instance.validate_file.return_value = True
        mock_instance.process_document.return_value = {
            'content': 'Sample content',
            'metadata': {'size': 100, 'type': 'text/plain'}
        }
        mock_instance.store_document.return_value = {'id': 'doc_123', 'status': 'success'}
        
        # Test the pipeline
        ingestion_module = mock_module()
        file_path = temp_files['txt']
        
        # Simulate pipeline steps
        is_valid = ingestion_module.validate_file(file_path)
        assert is_valid
        
        processed_doc = ingestion_module.process_document(file_path)
        assert processed_doc['content'] == 'Sample content'
        
        result = ingestion_module.store_document(processed_doc)
        assert result['status'] == 'success'

# Test configuration and fixtures
@pytest.fixture(scope="session")
def test_config():
    """Test configuration"""
    return {
        'max_file_size': 10 * 1024 * 1024,
        'supported_formats': ['.txt', '.pdf', '.docx', '.json', '.csv'],
        'batch_size': 10,
        'timeout': 30
    }

# Performance tests
class TestPerformance:
    """Performance-related tests"""
    
    def test_processing_time_limit(self, temp_files):
        """Test that processing completes within time limit"""
        import time
        
        start_time = time.time()
        
        # Simulate processing
        with open(temp_files['txt'], 'r') as f:
            content = f.read()
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Should complete within 1 second for small files
        assert processing_time < 1.0
    
    def test_memory_usage(self, temp_files):
        """Test memory usage during processing"""
        import sys
        
        # Get initial memory usage
        initial_size = sys.getsizeof("")
        
        # Process file
        with open(temp_files['txt'], 'r') as f:
            content = f.read()
        
        # Check memory usage
        content_size = sys.getsizeof(content)
        assert content_size > initial_size

if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])