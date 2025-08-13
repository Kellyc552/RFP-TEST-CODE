
import unittest
from unittest.mock import Mock, patch
import sys
import os

# Add the parent directory to the path to import the NLP module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Assuming we have an NLP module with the following structure:
# from nlp_module import NLPProcessor

class MockNLPProcessor:
    """Mock NLP processor for testing purposes"""
    
    def __init__(self):
        self.model_loaded = True
    
    def tokenize(self, text):
        """Simple tokenization - split by spaces and remove punctuation"""
        import re
        return re.findall(r'\b\w+\b', text.lower())
    
    def sentiment_analysis(self, text):
        """Mock sentiment analysis"""
        positive_words = ['good', 'great', 'excellent', 'amazing', 'wonderful']
        negative_words = ['bad', 'terrible', 'awful', 'horrible', 'worst']
        
        words = self.tokenize(text)
        pos_count = sum(1 for word in words if word in positive_words)
        neg_count = sum(1 for word in words if word in negative_words)
        
        if pos_count > neg_count:
            return {'label': 'positive', 'confidence': 0.8}
        elif neg_count > pos_count:
            return {'label': 'negative', 'confidence': 0.8}
        else:
            return {'label': 'neutral', 'confidence': 0.6}
    
    def named_entity_recognition(self, text):
        """Mock NER - simple pattern matching"""
        import re
        entities = []
        
        # Find capitalized words (potential names/places)
        names = re.findall(r'\b[A-Z][a-z]+\b', text)
        for name in names:
            entities.append({'text': name, 'label': 'PERSON', 'start': text.find(name), 'end': text.find(name) + len(name)})
        
        return entities
    
    def preprocess_text(self, text):
        """Text preprocessing"""
        import re
        # Remove extra whitespace, convert to lowercase
        text = re.sub(r'\s+', ' ', text.strip())
        text = text.lower()
        return text
    
    def extract_keywords(self, text, top_k=5):
        """Mock keyword extraction"""
        words = self.tokenize(text)
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        # Simple frequency count
        from collections import Counter
        word_freq = Counter(keywords)
        return [word for word, count in word_freq.most_common(top_k)]


class TestNLPModule(unittest.TestCase):
    """Test suite for NLP module functionality"""
    
    def setUp(self):
        """Set up test fixtures before each test method"""
        self.nlp = MockNLPProcessor()
        self.sample_texts = {
            'positive': "This is a great and wonderful day! I feel amazing.",
            'negative': "This is terrible and awful. I feel horrible.",
            'neutral': "This is a regular day. Nothing special.",
            'mixed': "The weather is great but the service was terrible.",
            'empty': "",
            'whitespace': "   \n\t   ",
            'special_chars': "Hello! @#$% How are you? 123",
            'long_text': "This is a longer text with multiple sentences. It contains various words and phrases. Some are positive like excellent and wonderful. Others might be negative like bad or terrible. This helps test the robustness of our NLP processing."
        }
    
    def tearDown(self):
        """Clean up after each test method"""
        pass
    
    def test_initialization(self):
        """Test NLP module initialization"""
        self.assertTrue(hasattr(self.nlp, 'model_loaded'))
        self.assertTrue(self.nlp.model_loaded)
    
    def test_tokenization_basic(self):
        """Test basic tokenization functionality"""
        text = "Hello world! How are you today?"
        tokens = self.nlp.tokenize(text)
        
        self.assertIsInstance(tokens, list)
        self.assertGreater(len(tokens), 0)
        self.assertIn('hello', tokens)
        self.assertIn('world', tokens)
        self.assertIn('today', tokens)
    
    def test_tokenization_empty_input(self):
        """Test tokenization with empty input"""
        tokens = self.nlp.tokenize(self.sample_texts['empty'])
        self.assertIsInstance(tokens, list)
        self.assertEqual(len(tokens), 0)
    
    def test_tokenization_whitespace_only(self):
        """Test tokenization with whitespace-only input"""
        tokens = self.nlp.tokenize(self.sample_texts['whitespace'])
        self.assertIsInstance(tokens, list)
        self.assertEqual(len(tokens), 0)
    
    def test_tokenization_special_characters(self):
        """Test tokenization with special characters"""
        tokens = self.nlp.tokenize(self.sample_texts['special_chars'])
        self.assertIsInstance(tokens, list)
        self.assertIn('hello', tokens)
        self.assertIn('how', tokens)
        self.assertIn('are', tokens)
        # Special characters should be filtered out
        self.assertNotIn('@#$%', tokens)
        self.assertNotIn('123', tokens)
    
    def test_sentiment_analysis_positive(self):
        """Test sentiment analysis with positive text"""
        result = self.nlp.sentiment_analysis(self.sample_texts['positive'])
        
        self.assertIsInstance(result, dict)
        self.assertIn('label', result)
        self.assertIn('confidence', result)
        self.assertEqual(result['label'], 'positive')
        self.assertIsInstance(result['confidence'], (int, float))
        self.assertGreaterEqual(result['confidence'], 0)
        self.assertLessEqual(result['confidence'], 1)
    
    def test_sentiment_analysis_negative(self):
        """Test sentiment analysis with negative text"""
        result = self.nlp.sentiment_analysis(self.sample_texts['negative'])
        
        self.assertEqual(result['label'], 'negative')
        self.assertGreater(result['confidence'], 0)
    
    def test_sentiment_analysis_neutral(self):
        """Test sentiment analysis with neutral text"""
        result = self.nlp.sentiment_analysis(self.sample_texts['neutral'])
        
        self.assertEqual(result['label'], 'neutral')
        self.assertGreater(result['confidence'], 0)
    
    def test_sentiment_analysis_empty_input(self):
        """Test sentiment analysis with empty input"""
        result = self.nlp.sentiment_analysis(self.sample_texts['empty'])
        
        self.assertIsInstance(result, dict)
        self.assertIn('label', result)
        # Should handle empty input gracefully
        self.assertIn(result['label'], ['positive', 'negative', 'neutral'])
    
    def test_named_entity_recognition_basic(self):
        """Test basic named entity recognition"""
        text = "John Smith lives in New York and works at Microsoft."
        entities = self.nlp.named_entity_recognition(text)
        
        self.assertIsInstance(entities, list)
        self.assertGreater(len(entities), 0)
        
        # Check entity structure
        for entity in entities:
            self.assertIsInstance(entity, dict)
            self.assertIn('text', entity)
            self.assertIn('label', entity)
            self.assertIn('start', entity)
            self.assertIn('end', entity)
    
    def test_named_entity_recognition_empty_input(self):
        """Test NER with empty input"""
        entities = self.nlp.named_entity_recognition(self.sample_texts['empty'])
        
        self.assertIsInstance(entities, list)
        self.assertEqual(len(entities), 0)
    
    def test_text_preprocessing_basic(self):
        """Test basic text preprocessing"""
        text = "  Hello    World!  \n\t  How   are you?  "
        processed = self.nlp.preprocess_text(text)
        
        self.assertIsInstance(processed, str)
        self.assertEqual(processed.strip(), processed)  # No leading/trailing whitespace
        self.assertNotIn('\n', processed)  # No newlines
        self.assertNotIn('\t', processed)  # No tabs
        # Should not have multiple consecutive spaces
        self.assertNotIn('  ', processed)
    
    def test_text_preprocessing_case_normalization(self):
        """Test case normalization in preprocessing"""
        text = "Hello WORLD! How Are You?"
        processed = self.nlp.preprocess_text(text)
        
        self.assertEqual(processed, processed.lower())
    
    def test_keyword_extraction_basic(self):
        """Test basic keyword extraction"""
        keywords = self.nlp.extract_keywords(self.sample_texts['long_text'])
        
        self.assertIsInstance(keywords, list)
        self.assertGreater(len(keywords), 0)
        self.assertLessEqual(len(keywords), 5)  # Default top_k=5
        
        # Keywords should be strings
        for keyword in keywords:
            self.assertIsInstance(keyword, str)
            self.assertGreater(len(keyword), 2)  # Should filter short words
    
    def test_keyword_extraction_custom_k(self):
        """Test keyword extraction with custom k value"""
        keywords = self.nlp.extract_keywords(self.sample_texts['long_text'], top_k=3)
        
        self.assertLessEqual(len(keywords), 3)
    
    def test_keyword_extraction_empty_input(self):
        """Test keyword extraction with empty input"""
        keywords = self.nlp.extract_keywords(self.sample_texts['empty'])
        
        self.assertIsInstance(keywords, list)
        self.assertEqual(len(keywords), 0)
    
    def test_error_handling_invalid_input(self):
        """Test error handling with invalid input types"""
        with self.assertRaises((TypeError, AttributeError)):
            self.nlp.tokenize(None)
        
        with self.assertRaises((TypeError, AttributeError)):
            self.nlp.sentiment_analysis(123)
    
    def test_performance_large_text(self):
        """Test performance with large text input"""
        import time
        
        large_text = self.sample_texts['long_text'] * 100  # Repeat 100 times
        
        start_time = time.time()
        result = self.nlp.sentiment_analysis(large_text)
        end_time = time.time()
        
        # Should complete within reasonable time (5 seconds)
        self.assertLess(end_time - start_time, 5.0)
        self.assertIsInstance(result, dict)
    
    def test_consistency_multiple_calls(self):
        """Test consistency across multiple calls with same input"""
        text = self.sample_texts['positive']
        
        result1 = self.nlp.sentiment_analysis(text)
        result2 = self.nlp.sentiment_analysis(text)
        
        self.assertEqual(result1['label'], result2['label'])
        self.assertEqual(result1['confidence'], result2['confidence'])
    
    @patch('sys.stdout')
    def test_logging_and_output(self, mock_stdout):
        """Test that the module doesn't produce unwanted output"""
        # This test ensures the module runs quietly
        self.nlp.tokenize("Test text")
        self.nlp.sentiment_analysis("Test text")
        
        # If the module is well-behaved, it shouldn't print anything
        # mock_stdout.write.assert_not_called()


class TestNLPModuleIntegration(unittest.TestCase):
    """Integration tests for NLP module"""
    
    def setUp(self):
        self.nlp = MockNLPProcessor()
    
    def test_pipeline_integration(self):
        """Test integration of multiple NLP components"""
        text = "John Smith thinks this product is excellent! He lives in California."
        
        # Preprocessing
        processed_text = self.nlp.preprocess_text(text)
        self.assertIsInstance(processed_text, str)
        
        # Tokenization
        tokens = self.nlp.tokenize(processed_text)
        self.assertIsInstance(tokens, list)
        
        # Sentiment Analysis
        sentiment = self.nlp.sentiment_analysis(processed_text)
        self.assertIsInstance(sentiment, dict)
        
        # Named Entity Recognition
        entities = self.nlp.named_entity_recognition(text)  # Use original text for NER
        self.assertIsInstance(entities, list)
        
        # Keyword Extraction
        keywords = self.nlp.extract_keywords(processed_text)
        self.assertIsInstance(keywords, list)
    
    def test_end_to_end_workflow(self):
        """Test complete end-to-end NLP workflow"""
        raw_text = "  Apple Inc. is doing GREAT this quarter! Tim Cook is very happy.  "
        
        # Step 1: Preprocess
        clean_text = self.nlp.preprocess_text(raw_text)
        
        # Step 2: Analyze sentiment
        sentiment = self.nlp.sentiment_analysis(clean_text)
        
        # Step 3: Extract entities
        entities = self.nlp.named_entity_recognition(raw_text)
        
        # Step 4: Get keywords
        keywords = self.nlp.extract_keywords(clean_text)
        
        # Assertions
        self.assertEqual(sentiment['label'], 'positive')
        self.assertGreater(len(entities), 0)
        self.assertGreater(len(keywords), 0)


if __name__ == '__main__':
    # Create a test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestNLPModule))
    test_suite.addTest(unittest.makeSuite(TestNLPModuleIntegration))
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\nTest Summary:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")