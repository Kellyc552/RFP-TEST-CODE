
import unittest
import tempfile
import os
import difflib
import hashlib
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass
from enum import Enum
from collections import Counter
import re
import json

class ComparisonType(Enum):
    TEXT_DIFF = "text_diff"
    WORD_DIFF = "word_diff"
    SEMANTIC = "semantic"
    STRUCTURAL = "structural"
    METADATA = "metadata"

class ChangeType(Enum):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"

@dataclass
class DocumentMetadata:
    """Metadata information for a document."""
    filename: str
    size: int
    line_count: int
    word_count: int
    char_count: int
    hash_md5: str
    created_time: Optional[float] = None
    modified_time: Optional[float] = None

@dataclass
class ComparisonResult:
    """Result of a document comparison."""
    doc1_metadata: DocumentMetadata
    doc2_metadata: DocumentMetadata
    comparison_type: ComparisonType
    similarity_score: float
    differences: List[Dict]
    summary: Dict[str, int]
    timestamp: float

@dataclass
class TextDifference:
    """Represents a single text difference."""
    change_type: ChangeType
    line_number: int
    original_text: str
    modified_text: str
    context_before: str = ""
    context_after: str = ""

class Document:
    """Represents a document for comparison."""
    
    def __init__(self, content: str, filename: str = "untitled"):
        self.content = content
        self.filename = filename
        self.lines = content.splitlines()
        self.words = self._extract_words(content)
        self.metadata = self._generate_metadata()
    
    def _extract_words(self, content: str) -> List[str]:
        """Extract words from content, preserving structure."""
        return re.findall(r'\b\w+\b', content.lower())
    
    def _generate_metadata(self) -> DocumentMetadata:
        """Generate metadata for the document."""
        content_hash = hashlib.md5(self.content.encode('utf-8')).hexdigest()
        
        return DocumentMetadata(
            filename=self.filename,
            size=len(self.content.encode('utf-8')),
            line_count=len(self.lines),
            word_count=len(self.words),
            char_count=len(self.content),
            hash_md5=content_hash
        )
    
    @classmethod
    def from_file(cls, filepath: str):
        """Create a Document from a file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        doc = cls(content, os.path.basename(filepath))
        
        # Add file metadata
        stat = os.stat(filepath)
        doc.metadata.created_time = stat.st_ctime
        doc.metadata.modified_time = stat.st_mtime
        
        return doc

class CrossDocumentComparison:
    """A tool for comparing documents across multiple dimensions."""
    
    def __init__(self):
        self.comparison_cache = {}
    
    def compare_documents(self, doc1: Document, doc2: Document, 
                         comparison_type: ComparisonType = ComparisonType.TEXT_DIFF) -> ComparisonResult:
        """Compare two documents and return detailed results."""
        
        # Check cache first
        cache_key = self._get_cache_key(doc1, doc2, comparison_type)
        if cache_key in self.comparison_cache:
            return self.comparison_cache[cache_key]
        
        if comparison_type == ComparisonType.TEXT_DIFF:
            result = self._text_diff_comparison(doc1, doc2)
        elif comparison_type == ComparisonType.WORD_DIFF:
            result = self._word_diff_comparison(doc1, doc2)
        elif comparison_type == ComparisonType.SEMANTIC:
            result = self._semantic_comparison(doc1, doc2)
        elif comparison_type == ComparisonType.STRUCTURAL:
            result = self._structural_comparison(doc1, doc2)
        elif comparison_type == ComparisonType.METADATA:
            result = self._metadata_comparison(doc1, doc2)
        else:
            raise ValueError(f"Unsupported comparison type: {comparison_type}")
        
        # Cache the result
        self.comparison_cache[cache_key] = result
        return result
    
    def _get_cache_key(self, doc1: Document, doc2: Document, comparison_type: ComparisonType) -> str:
        """Generate a cache key for the comparison."""
        key_data = f"{doc1.metadata.hash_md5}-{doc2.metadata.hash_md5}-{comparison_type.value}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _text_diff_comparison(self, doc1: Document, doc2: Document) -> ComparisonResult:
        """Perform line-by-line text comparison."""
        import time
        
        differ = difflib.unified_diff(
            doc1.lines, doc2.lines,
            fromfile=doc1.filename, tofile=doc2.filename,
            lineterm=''
        )
        
        differences = []
        summary = {
            'added_lines': 0,
            'removed_lines': 0,
            'modified_lines': 0,
            'unchanged_lines': 0
        }
        
        diff_lines = list(differ)
        
        # Parse diff output
        for i, line in enumerate(diff_lines):
            if line.startswith('@@'):
                continue
            elif line.startswith('+') and not line.startswith('+++'):
                differences.append({
                    'type': ChangeType.ADDED.value,
                    'line': line[1:],
                    'line_number': i
                })
                summary['added_lines'] += 1
            elif line.startswith('-') and not line.startswith('---'):
                differences.append({
                    'type': ChangeType.REMOVED.value,
                    'line': line[1:],
                    'line_number': i
                })
                summary['removed_lines'] += 1
        
        # Calculate similarity score using SequenceMatcher
        matcher = difflib.SequenceMatcher(None, doc1.content, doc2.content)
        similarity_score = matcher.ratio()
        
        return ComparisonResult(
            doc1_metadata=doc1.metadata,
            doc2_metadata=doc2.metadata,
            comparison_type=ComparisonType.TEXT_DIFF,
            similarity_score=similarity_score,
            differences=differences,
            summary=summary,
            timestamp=time.time()
        )
    
    def _word_diff_comparison(self, doc1: Document, doc2: Document) -> ComparisonResult:
        """Perform word-level comparison."""
        import time
        
        words1 = set(doc1.words)
        words2 = set(doc2.words)
        
        common_words = words1.intersection(words2)
        added_words = words2 - words1
        removed_words = words1 - words2
        
        differences = []
        
        for word in added_words:
            differences.append({
                'type': ChangeType.ADDED.value,
                'word': word,
                'category': 'word'
            })
        
        for word in removed_words:
            differences.append({
                'type': ChangeType.REMOVED.value,
                'word': word,
                'category': 'word'
            })
        
        # Calculate Jaccard similarity
        union_size = len(words1.union(words2))
        similarity_score = len(common_words) / union_size if union_size > 0 else 1.0
        
        summary = {
            'common_words': len(common_words),
            'added_words': len(added_words),
            'removed_words': len(removed_words),
            'total_unique_words': union_size
        }
        
        return ComparisonResult(
            doc1_metadata=doc1.metadata,
            doc2_metadata=doc2.metadata,
            comparison_type=ComparisonType.WORD_DIFF,
            similarity_score=similarity_score,
            differences=differences,
            summary=summary,
            timestamp=time.time()
        )
    
    def _semantic_comparison(self, doc1: Document, doc2: Document) -> ComparisonResult:
        """Perform semantic comparison based on word frequency and context."""
        import time
        
        # Simple semantic analysis using word frequency
        counter1 = Counter(doc1.words)
        counter2 = Counter(doc2.words)
        
        all_words = set(counter1.keys()).union(set(counter2.keys()))
        
        # Calculate cosine similarity
        dot_product = sum(counter1[word] * counter2[word] for word in all_words)
        magnitude1 = sum(count ** 2 for count in counter1.values()) ** 0.5
        magnitude2 = sum(count ** 2 for count in counter2.values()) ** 0.5
        
        if magnitude1 * magnitude2 == 0:
            similarity_score = 0.0
        else:
            similarity_score = dot_product / (magnitude1 * magnitude2)
        
        # Find semantic differences
        differences = []
        for word in all_words:
            freq1 = counter1.get(word, 0)
            freq2 = counter2.get(word, 0)
            
            if freq1 != freq2:
                differences.append({
                    'type': ChangeType.MODIFIED.value,
                    'word': word,
                    'frequency_doc1': freq1,
                    'frequency_doc2': freq2,
                    'frequency_diff': freq2 - freq1
                })
        
        summary = {
            'semantic_similarity': similarity_score,
            'vocabulary_overlap': len(set(counter1.keys()).intersection(set(counter2.keys()))),
            'frequency_changes': len(differences)
        }
        
        return ComparisonResult(
            doc1_metadata=doc1.metadata,
            doc2_metadata=doc2.metadata,
            comparison_type=ComparisonType.SEMANTIC,
            similarity_score=similarity_score,
            differences=differences,
            summary=summary,
            timestamp=time.time()
        )
    
    def _structural_comparison(self, doc1: Document, doc2: Document) -> ComparisonResult:
        """Compare document structure (paragraphs, sections, etc.)."""
        import time
        
        # Analyze structure
        def analyze_structure(content):
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            sentences = re.split(r'[.!?]+', content)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            return {
                'paragraphs': len(paragraphs),
                'sentences': len(sentences),
                'avg_paragraph_length': sum(len(p.split()) for p in paragraphs) / max(len(paragraphs), 1),
                'avg_sentence_length': sum(len(s.split()) for s in sentences) / max(len(sentences), 1)
            }
        
        struct1 = analyze_structure(doc1.content)
        struct2 = analyze_structure(doc2.content)
        
        differences = []
        for key in struct1:
            if struct1[key] != struct2[key]:
                differences.append({
                    'type': ChangeType.MODIFIED.value,
                    'attribute': key,
                    'value_doc1': struct1[key],
                    'value_doc2': struct2[key],
                    'difference': struct2[key] - struct1[key]
                })
        
        # Calculate structural similarity
        total_diff = sum(abs(struct1[key] - struct2[key]) for key in struct1)
        max_values = sum(max(struct1[key], struct2[key]) for key in struct1)
        similarity_score = 1 - (total_diff / max_values) if max_values > 0 else 1.0
        
        return ComparisonResult(
            doc1_metadata=doc1.metadata,
            doc2_metadata=doc2.metadata,
            comparison_type=ComparisonType.STRUCTURAL,
            similarity_score=similarity_score,
            differences=differences,
            summary={**struct1, **{f"{k}_doc2": v for k, v in struct2.items()}},
            timestamp=time.time()
        )
    
    def _metadata_comparison(self, doc1: Document, doc2: Document) -> ComparisonResult:
        """Compare document metadata."""
        import time
        
        meta1 = doc1.metadata
        meta2 = doc2.metadata
        
        differences = []
        
        # Compare numerical metadata
        numerical_attrs = ['size', 'line_count', 'word_count', 'char_count']
        for attr in numerical_attrs:
            val1 = getattr(meta1, attr)
            val2 = getattr(meta2, attr)
            if val1 != val2:
                differences.append({
                    'type': ChangeType.MODIFIED.value,
                    'attribute': attr,
                    'value_doc1': val1,
                    'value_doc2': val2,
                    'difference': val2 - val1,
                    'percent_change': ((val2 - val1) / val1 * 100) if val1 != 0 else float('inf')
                })
        
        # Compare hash
        if meta1.hash_md5 != meta2.hash_md5:
            differences.append({
                'type': ChangeType.MODIFIED.value,
                'attribute': 'content_hash',
                'value_doc1': meta1.hash_md5,
                'value_doc2': meta2.hash_md5,
                'content_identical': False
            })
        
        # Calculate metadata similarity (based on numerical attributes)
        total_attrs = len(numerical_attrs)
        similar_attrs = sum(1 for attr in numerical_attrs 
                          if getattr(meta1, attr) == getattr(meta2, attr))
        similarity_score = similar_attrs / total_attrs
        
        summary = {
            'identical_content': meta1.hash_md5 == meta2.hash_md5,
            'size_difference': meta2.size - meta1.size,
            'line_difference': meta2.line_count - meta1.line_count,
            'word_difference': meta2.word_count - meta1.word_count
        }
        
        return ComparisonResult(
            doc1_metadata=meta1,
            doc2_metadata=meta2,
            comparison_type=ComparisonType.METADATA,
            similarity_score=similarity_score,
            differences=differences,
            summary=summary,
            timestamp=time.time()
        )
    
    def batch_compare(self, documents: List[Document], 
                     comparison_type: ComparisonType = ComparisonType.TEXT_DIFF) -> Dict[str, List[ComparisonResult]]:
        """Compare multiple documents against each other."""
        results = {}
        
        for i, doc1 in enumerate(documents):
            doc1_results = []
            for j, doc2 in enumerate(documents):
                if i != j:  # Don't compare document with itself
                    result = self.compare_documents(doc1, doc2, comparison_type)
                    doc1_results.append(result)
            results[doc1.filename] = doc1_results
        
        return results
    
    def find_similar_documents(self, documents: List[Document], 
                              threshold: float = 0.8,
                              comparison_type: ComparisonType = ComparisonType.TEXT_DIFF) -> List[Tuple[Document, Document, float]]:
        """Find pairs of similar documents above a threshold."""
        similar_pairs = []
        
        for i, doc1 in enumerate(documents):
            for j, doc2 in enumerate(documents[i+1:], i+1):
                result = self.compare_documents(doc1, doc2, comparison_type)
                if result.similarity_score >= threshold:
                    similar_pairs.append((doc1, doc2, result.similarity_score))
        
        return sorted(similar_pairs, key=lambda x: x[2], reverse=True)
    
    def export_results(self, result: ComparisonResult, format: str = 'json') -> str:
        """Export comparison results in specified format."""
        if format.lower() == 'json':
            return json.dumps({
                'doc1_metadata': {
                    'filename': result.doc1_metadata.filename,
                    'size': result.doc1_metadata.size,
                    'line_count': result.doc1_metadata.line_count,
                    'word_count': result.doc1_metadata.word_count,
                    'hash': result.doc1_metadata.hash_md5
                },
                'doc2_metadata': {
                    'filename': result.doc2_metadata.filename,
                    'size': result.doc2_metadata.size,
                    'line_count': result.doc2_metadata.line_count,
                    'word_count': result.doc2_metadata.word_count,
                    'hash': result.doc2_metadata.hash_md5
                },
                'comparison_type': result.comparison_type.value,
                'similarity_score': result.similarity_score,
                'differences_count': len(result.differences),
                'summary': result.summary,
                'timestamp': result.timestamp
            }, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")


# Comprehensive Test Suite
class TestCrossDocumentComparison(unittest.TestCase):
    """Test suite for the CrossDocumentComparison tool."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.comparison_tool = CrossDocumentComparison()
        
        # Sample documents for testing
        self.doc1_content = """This is the first document.
It contains multiple lines.
Some content here for testing."""
        
        self.doc2_content = """This is the second document.
It contains multiple lines.
Different content here for testing."""
        
        self.doc3_content = """This is the first document.
It contains multiple lines.
Some content here for testing."""  # Identical to doc1
        
        self.doc1 = Document(self.doc1_content, "doc1.txt")
        self.doc2 = Document(self.doc2_content, "doc2.txt")
        self.doc3 = Document(self.doc3_content, "doc3.txt")
        
        # Create temporary files for file-based tests
        self.temp_files = []
    
    def tearDown(self):
        """Clean up test fixtures."""
        for temp_file in self.temp_files:
            if os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def _create_temp_file(self, content: str, suffix: str = '.txt') -> str:
        """Helper method to create temporary files."""
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False)
        temp_file.write(content)
        temp_file.close()
        self.temp_files.append(temp_file.name)
        return temp_file.name
    
    def test_document_creation(self):
        """Test Document class initialization."""
        doc = Document("Test content", "test.txt")
        
        self.assertEqual(doc.filename, "test.txt")
        self.assertEqual(doc.content, "Test content")
        self.assertEqual(len(doc.lines), 1)
        self.assertIsInstance(doc.metadata, DocumentMetadata)
        self.assertEqual(doc.metadata.filename, "test.txt")
    
    def test_document_from_file(self):
        """Test creating Document from file."""
        temp_file = self._create_temp_file("File content test")
        doc = Document.from_file(temp_file)
        
        self.assertEqual(doc.content, "File content test")
        self.assertIsNotNone(doc.metadata.created_time)
        self.assertIsNotNone(doc.metadata.modified_time)
    
    def test_document_metadata_generation(self):
        """Test document metadata generation."""
        doc = Document("Test content for metadata", "meta_test.txt")
        meta = doc.metadata
        
        self.assertEqual(meta.filename, "meta_test.txt")
        self.assertEqual(meta.char_count, len("Test content for metadata"))
        self.assertEqual(meta.line_count, 1)
        self.assertGreater(meta.word_count, 0)
        self.assertIsNotNone(meta.hash_md5)
        self.assertEqual(len(meta.hash_md5), 32)  # MD5 hash length
    
    def test_text_diff_comparison(self):
        """Test text difference comparison."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.TEXT_DIFF
        )
        
        self.assertIsInstance(result, ComparisonResult)
        self.assertEqual(result.comparison_type, ComparisonType.TEXT_DIFF)
        self.assertGreater(result.similarity_score, 0.0)
        self.assertLess(result.similarity_score, 1.0)
        self.assertGreater(len(result.differences), 0)
        self.assertIn('added_lines', result.summary)
        self.assertIn('removed_lines', result.summary)
    
    def test_identical_documents_comparison(self):
        """Test comparison of identical documents."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc3, ComparisonType.TEXT_DIFF
        )
        
        self.assertEqual(result.similarity_score, 1.0)
        self.assertEqual(len(result.differences), 0)
        self.assertEqual(result.doc1_metadata.hash_md5, result.doc2_metadata.hash_md5)
    
    def test_word_diff_comparison(self):
        """Test word-level comparison."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.WORD_DIFF
        )
        
        self.assertEqual(result.comparison_type, ComparisonType.WORD_DIFF)
        self.assertGreater(result.similarity_score, 0.0)
        self.assertIn('common_words', result.summary)
        self.assertIn('added_words', result.summary)
        self.assertIn('removed_words', result.summary)
    
    def test_semantic_comparison(self):
        """Test semantic comparison."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.SEMANTIC
        )
        
        self.assertEqual(result.comparison_type, ComparisonType.SEMANTIC)
        self.assertIsInstance(result.similarity_score, float)
        self.assertGreaterEqual(result.similarity_score, 0.0)
        self.assertLessEqual(result.similarity_score, 1.0)
        self.assertIn('semantic_similarity', result.summary)
        self.assertIn('vocabulary_overlap', result.summary)
    
    def test_structural_comparison(self):
        """Test structural comparison."""
        # Create documents with different structures
        doc_a = Document("Para 1.\n\nPara 2. Sentence 1. Sentence 2.", "struct_a.txt")
        doc_b = Document("Single paragraph with multiple sentences. Sentence 2. Sentence 3.", "struct_b.txt")
        
        result = self.comparison_tool.compare_documents(
            doc_a, doc_b, ComparisonType.STRUCTURAL
        )
        
        self.assertEqual(result.comparison_type, ComparisonType.STRUCTURAL)
        self.assertIsInstance(result.similarity_score, float)
        self.assertIn('paragraphs', result.summary)
        self.assertIn('sentences', result.summary)
    
    def test_metadata_comparison(self):
        """Test metadata comparison."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.METADATA
        )
        
        self.assertEqual(result.comparison_type, ComparisonType.METADATA)
        self.assertIn('identical_content', result.summary)
        self.assertIn('size_difference', result.summary)
        self.assertFalse(result.summary['identical_content'])  # Different content
    
    def test_comparison_caching(self):
        """Test that comparison results are cached."""
        # First comparison
        result1 = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.TEXT_DIFF
        )
        
        # Second comparison (should use cache)
        result2 = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.TEXT_DIFF
        )
        
        # Results should be identical (same object due to caching)
        self.assertEqual(result1.timestamp, result2.timestamp)
        self.assertEqual(result1.similarity_score, result2.similarity_score)
    
    def test_batch_comparison(self):
        """Test batch comparison of multiple documents."""
        documents = [self.doc1, self.doc2, self.doc3]
        results = self.comparison_tool.batch_compare(documents, ComparisonType.TEXT_DIFF)
        
        self.assertEqual(len(results), 3)  # One result set per document
        
        for doc_name, doc_results in results.items():
            self.assertEqual(len(doc_results), 2)  # Each doc compared to 2 others
            for result in doc_results:
                self.assertIsInstance(result, ComparisonResult)
    
    def test_find_similar_documents(self):
        """Test finding similar documents above threshold."""
        documents = [self.doc1, self.doc2, self.doc3]
        similar_pairs = self.comparison_tool.find_similar_documents(
            documents, threshold=0.9, comparison_type=ComparisonType.TEXT_DIFF
        )
        
        # Should find doc1 and doc3 as similar (identical)
        self.assertGreater(len(similar_pairs), 0)
        
        # Check that the most similar pair is doc1 and doc3
        most_similar = similar_pairs[0]
        self.assertEqual(most_similar[2], 1.0)  # Perfect similarity
    
    def test_export_results_json(self):
        """Test exporting results to JSON format."""
        result = self.comparison_tool.compare_documents(
            self.doc1, self.doc2, ComparisonType.TEXT_DIFF
        )
        
        json_output = self.comparison_tool.export_results(result, 'json')
        
        # Should be valid JSON
        parsed = json.loads(json_output)
        self.assertIn('doc1_metadata', parsed)
        self.assertIn('doc2_metadata', parsed)
        self.assertIn('comparison_type', parsed)
        self.assertIn('similarity_score', parsed)
    
    def test_invalid_comparison_type(self):
        """Test handling of invalid comparison types."""
        with self.assertRaises(ValueError):
            # This should fail since we're passing an invalid enum value
            class InvalidType(Enum):
                INVALID = "invalid"
            
            # We need to monkey patch to test this
            original_method = self.comparison_tool.compare_documents
            def mock_compare(*args, **kwargs):
                return original_method(self.doc1, self.doc2, InvalidType.INVALID)
            
            mock_compare()
    
    def test_empty_documents(self):
        """Test comparison of empty documents."""
        empty_doc1 = Document("", "empty1.txt")
        empty_doc2 = Document("", "empty2.txt")
        
        result = self.comparison_tool.compare_documents(
            empty_doc1, empty_doc2, ComparisonType.TEXT_DIFF
        )
        
        self.assertEqual(result.similarity_score, 1.0)  # Identical (both empty)
        self.assertEqual(len(result.differences), 0)
    
    def test_single_character_documents(self):
        """Test comparison of very small documents."""
        tiny_doc1 = Document("a", "tiny1.txt")
        tiny_doc2 = Document("b", "tiny2.txt")
        
        result = self.comparison_tool.compare_documents(
            tiny_doc1, tiny_doc2, ComparisonType.WORD_DIFF
        )
        
        self.assertIsInstance(result.similarity_score, float)
        self.assertGreaterEqual(result.similarity_score, 0.0)
        self.assertLessEqual(result.similarity_score, 1.0)
    
    def test_large_documents(self):
        """Test comparison of larger documents."""
        # Create larger test documents
        large_content1 = "\n".join([f"This is line {i} of the first document." for i in range(100)])
        large_content2 = "\n".join([f"This is line {i} of the second document." for i in range(100)])
        
        large_doc1 = Document(large_content1, "large1.txt")
        large_doc2 = Document(large_content2, "large2.txt")
        
        result = self.comparison_tool.compare_documents(
            large_doc1, large_doc2, ComparisonType.TEXT_DIFF
        )
        
        self.assertIsInstance(result, ComparisonResult)
        self.assertGreater(len(result.differences), 0)
    
    def test_unicode_documents(self):
        """Test comparison of documents with Unicode characters."""
        unicode_doc1 = Document("Café résumé naïve 中文", "unicode1.txt")
        unicode_doc2 = Document("Cafe resume naive 中文", "unicode2.txt")
        
        result = self.comparison_tool.compare_documents(
            unicode_doc1, unicode_doc2, ComparisonType.TEXT_DIFF
        )
        
        self.assertIsInstance(result, ComparisonResult)
        self.assertIsInstance(result.similarity_score, float)


class TestDocumentMetadata(unittest.TestCase):
    """Test the DocumentMetadata dataclass."""
    
    def test_metadata_creation(self):
        """Test creating DocumentMetadata."""
        metadata = DocumentMetadata(
            filename="test.txt",
            size=1024,
            line_count=50,
            word_count=200,
            char_count=800,
            hash_md5="abc123def456"
        )
        
        self.assertEqual(metadata.filename, "test.txt")
        self.assertEqual(metadata.size, 1024)
        self.assertEqual(metadata.line_count, 50)
        self.assertEqual(metadata.word_count, 200)
        self.assertEqual(metadata.char_count, 800)
        self.assertEqual(metadata.hash_md5, "abc123def456")


if __name__ == '__main__':
    # Run a comprehensive demo
    print("Cross-Document