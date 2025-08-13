import unittest
import re
from typing import List, Dict, Tuple
from dataclasses import dataclass
from enum import Enum

class SuggestionType(Enum):
    GRAMMAR = "grammar"
    SPELLING = "spelling"
    STYLE = "style"
    CLARITY = "clarity"
    VOCABULARY = "vocabulary"

@dataclass
class Suggestion:
    type: SuggestionType
    original: str
    suggested: str
    explanation: str
    confidence: float
    position: Tuple[int, int]  # start, end positions

class LanguageEnhancementSuggestions:
    """A module for suggesting language improvements in text."""
    
    def __init__(self):
        # Common spelling corrections
        self.spelling_corrections = {
            'recieve': 'receive',
            'seperate': 'separate',
            'definately': 'definitely',
            'occured': 'occurred',
            'neccessary': 'necessary',
            'accomodate': 'accommodate',
            'existance': 'existence',
            'mispelled': 'misspelled'
        }
        
        # Common grammar patterns
        self.grammar_patterns = [
            (r'\bthere\s+is\s+(\d+)\s+(\w+s)\b', r'there are \1 \2', 
             "Use 'there are' with plural nouns"),
            (r'\b(much)\s+(books|cars|people|items)\b', r'many \2', 
             "Use 'many' with countable nouns"),
            (r'\b(less)\s+(books|cars|people|items)\b', r'fewer \2', 
             "Use 'fewer' with countable nouns"),
        ]
        
        # Style improvements
        self.style_improvements = {
            'very good': 'excellent',
            'very bad': 'terrible',
            'very big': 'enormous',
            'very small': 'tiny',
            'a lot of': 'many',
            'lots of': 'numerous'
        }
        
        # Clarity improvements
        self.clarity_patterns = [
            (r'\bin order to\b', 'to', "Simplify: use 'to' instead of 'in order to'"),
            (r'\bat this point in time\b', 'now', "Simplify: use 'now' instead of 'at this point in time'"),
            (r'\bdue to the fact that\b', 'because', "Simplify: use 'because' instead of 'due to the fact that'"),
        ]
    
    def analyze_text(self, text: str) -> List[Suggestion]:
        """Analyze text and return a list of enhancement suggestions."""
        suggestions = []
        
        # Check spelling
        suggestions.extend(self._check_spelling(text))
        
        # Check grammar
        suggestions.extend(self._check_grammar(text))
        
        # Check style
        suggestions.extend(self._check_style(text))
        
        # Check clarity
        suggestions.extend(self._check_clarity(text))
        
        # Check vocabulary
        suggestions.extend(self._check_vocabulary(text))
        
        return sorted(suggestions, key=lambda x: x.position[0])
    
    def _check_spelling(self, text: str) -> List[Suggestion]:
        """Check for spelling errors."""
        suggestions = []
        words = re.finditer(r'\b\w+\b', text.lower())
        
        for match in words:
            word = match.group()
            if word in self.spelling_corrections:
                start, end = match.span()
                suggestions.append(Suggestion(
                    type=SuggestionType.SPELLING,
                    original=word,
                    suggested=self.spelling_corrections[word],
                    explanation=f"Correct spelling of '{word}'",
                    confidence=0.9,
                    position=(start, end)
                ))
        
        return suggestions
    
    def _check_grammar(self, text: str) -> List[Suggestion]:
        """Check for grammar issues."""
        suggestions = []
        
        for pattern, replacement, explanation in self.grammar_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                corrected = re.sub(pattern, replacement, match.group(), flags=re.IGNORECASE)
                suggestions.append(Suggestion(
                    type=SuggestionType.GRAMMAR,
                    original=match.group(),
                    suggested=corrected,
                    explanation=explanation,
                    confidence=0.85,
                    position=match.span()
                ))
        
        return suggestions
    
    def _check_style(self, text: str) -> List[Suggestion]:
        """Check for style improvements."""
        suggestions = []
        text_lower = text.lower()
        
        for phrase, improvement in self.style_improvements.items():
            pattern = re.escape(phrase)
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                suggestions.append(Suggestion(
                    type=SuggestionType.STYLE,
                    original=text[match.start():match.end()],
                    suggested=improvement,
                    explanation=f"More precise language: '{improvement}' instead of '{phrase}'",
                    confidence=0.7,
                    position=match.span()
                ))
        
        return suggestions
    
    def _check_clarity(self, text: str) -> List[Suggestion]:
        """Check for clarity improvements."""
        suggestions = []
        
        for pattern, replacement, explanation in self.clarity_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                suggestions.append(Suggestion(
                    type=SuggestionType.CLARITY,
                    original=match.group(),
                    suggested=replacement,
                    explanation=explanation,
                    confidence=0.8,
                    position=match.span()
                ))
        
        return suggestions
    
    def _check_vocabulary(self, text: str) -> List[Suggestion]:
        """Check for vocabulary enhancements."""
        suggestions = []
        
        # Check for overused words
        words = re.findall(r'\b\w+\b', text.lower())
        word_count = {}
        for word in words:
            if len(word) > 3:  # Only check longer words
                word_count[word] = word_count.get(word, 0) + 1
        
        # Find overused words (appearing more than 3 times)
        overused = {word: count for word, count in word_count.items() if count > 3}
        
        for word in overused:
            pattern = r'\b' + re.escape(word) + r'\b'
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            
            # Suggest variation for repeated words beyond the second occurrence
            for i, match in enumerate(matches[2:], 3):
                suggestions.append(Suggestion(
                    type=SuggestionType.VOCABULARY,
                    original=match.group(),
                    suggested=f"[synonym for '{word}']",
                    explanation=f"Consider using a synonym to avoid repetition of '{word}' (used {overused[word]} times)",
                    confidence=0.6,
                    position=match.span()
                ))
        
        return suggestions
    
    def get_statistics(self, text: str) -> Dict[str, int]:
        """Get basic text statistics."""
        words = len(re.findall(r'\b\w+\b', text))
        sentences = len(re.findall(r'[.!?]+', text))
        paragraphs = len([p for p in text.split('\n') if p.strip()])
        
        return {
            'words': words,
            'sentences': sentences,
            'paragraphs': paragraphs,
            'avg_words_per_sentence': round(words / max(sentences, 1), 1)
        }


# Test Cases
class TestLanguageEnhancementSuggestions(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures."""
        self.enhancer = LanguageEnhancementSuggestions()
    
    def test_spelling_correction(self):
        """Test spelling error detection and correction."""
        test_text = "I recieve emails but seperate them carefully."
        suggestions = self.enhancer.analyze_text(test_text)
        
        spelling_suggestions = [s for s in suggestions if s.type == SuggestionType.SPELLING]
        self.assertEqual(len(spelling_suggestions), 2)
        
        # Check specific corrections
        corrections = {s.original: s.suggested for s in spelling_suggestions}
        self.assertEqual(corrections['recieve'], 'receive')
        self.assertEqual(corrections['seperate'], 'separate')
    
    def test_grammar_correction(self):
        """Test grammar error detection."""
        test_text = "There is many books on the shelf. I have much friends."
        suggestions = self.enhancer.analyze_text(test_text)
        
        grammar_suggestions = [s for s in suggestions if s.type == SuggestionType.GRAMMAR]
        self.assertGreater(len(grammar_suggestions), 0)
        
        # Check if grammar issues are detected
        found_issues = [s.original for s in grammar_suggestions]
        self.assertTrue(any('much friends' in issue for issue in found_issues))
    
    def test_style_improvement(self):
        """Test style enhancement suggestions."""
        test_text = "This is very good work with a lot of effort."
        suggestions = self.enhancer.analyze_text(test_text)
        
        style_suggestions = [s for s in suggestions if s.type == SuggestionType.STYLE]
        self.assertGreater(len(style_suggestions), 0)
        
        # Check specific style improvements
        improvements = {s.original: s.suggested for s in style_suggestions}
        expected_improvements = {'very good': 'excellent', 'a lot of': 'many'}
        
        for original, expected in expected_improvements.items():
            if original in improvements:
                self.assertEqual(improvements[original], expected)
    
    def test_clarity_improvement(self):
        """Test clarity enhancement suggestions."""
        test_text = "In order to succeed, we need to work due to the fact that success requires effort."
        suggestions = self.enhancer.analyze_text(test_text)
        
        clarity_suggestions = [s for s in suggestions if s.type == SuggestionType.CLARITY]
        self.assertGreater(len(clarity_suggestions), 0)
        
        # Check specific clarity improvements
        found_phrases = [s.original for s in clarity_suggestions]
        self.assertTrue(any('in order to' in phrase.lower() for phrase in found_phrases))
    
    def test_vocabulary_repetition(self):
        """Test detection of overused vocabulary."""
        test_text = "The work is important. This work requires attention. Good work takes time. Quality work matters. Excellent work stands out."
        suggestions = self.enhancer.analyze_text(test_text)
        
        vocab_suggestions = [s for s in suggestions if s.type == SuggestionType.VOCABULARY]
        self.assertGreater(len(vocab_suggestions), 0)
        
        # Should detect repetition of 'work'
        repeated_words = [s.original for s in vocab_suggestions]
        self.assertTrue(any('work' in word.lower() for word in repeated_words))
    
    def test_suggestion_positions(self):
        """Test that suggestions have correct position information."""
        test_text = "This recieve test."
        suggestions = self.enhancer.analyze_text(test_text)
        
        self.assertGreater(len(suggestions), 0)
        
        for suggestion in suggestions:
            start, end = suggestion.position
            self.assertIsInstance(start, int)
            self.assertIsInstance(end, int)
            self.assertGreaterEqual(start, 0)
            self.assertLessEqual(end, len(test_text))
            self.assertLess(start, end)
    
    def test_confidence_scores(self):
        """Test that all suggestions have valid confidence scores."""
        test_text = "This is definately very good work with recieve errors."
        suggestions = self.enhancer.analyze_text(test_text)
        
        for suggestion in suggestions:
            self.assertIsInstance(suggestion.confidence, float)
            self.assertGreaterEqual(suggestion.confidence, 0.0)
            self.assertLessEqual(suggestion.confidence, 1.0)
    
    def test_empty_text(self):
        """Test behavior with empty text."""
        suggestions = self.enhancer.analyze_text("")
        self.assertEqual(len(suggestions), 0)
    
    def test_clean_text(self):
        """Test behavior with text that needs no corrections."""
        test_text = "This is a perfectly written sentence with no errors."
        suggestions = self.enhancer.analyze_text(test_text)
        
        # Should have minimal or no suggestions
        self.assertLessEqual(len(suggestions), 1)  # Allow for potential style suggestions
    
    def test_statistics(self):
        """Test text statistics calculation."""
        test_text = "First sentence. Second sentence!\n\nNew paragraph here."
        stats = self.enhancer.get_statistics(test_text)
        
        self.assertEqual(stats['sentences'], 3)
        self.assertEqual(stats['words'], 7)
        self.assertEqual(stats['paragraphs'], 2)
        self.assertIsInstance(stats['avg_words_per_sentence'], float)
    
    def test_suggestion_types(self):
        """Test that all suggestion types are covered."""
        # Text with various types of issues
        test_text = """
        This recieve test has much books. In order to succeed, we need very good work.
        The work is important work that requires good work practices.
        """
        
        suggestions = self.enhancer.analyze_text(test_text)
        suggestion_types = {s.type for s in suggestions}
        
        # Should find multiple types of suggestions
        self.assertGreater(len(suggestion_types), 1)
        
        # Check that we have expected types
        expected_types = {
            SuggestionType.SPELLING,
            SuggestionType.GRAMMAR,
            SuggestionType.STYLE,
            SuggestionType.CLARITY,
            SuggestionType.VOCABULARY
        }
        
        # Should have at least some of the expected types
        self.assertTrue(suggestion_types.intersection(expected_types))


class TestSuggestionDataClass(unittest.TestCase):
    """Test the Suggestion dataclass."""
    
    def test_suggestion_creation(self):
        """Test creating a Suggestion object."""
        suggestion = Suggestion(
            type=SuggestionType.SPELLING,
            original="recieve",
            suggested="receive",
            explanation="Correct spelling",
            confidence=0.9,
            position=(10, 17)
        )
        
        self.assertEqual(suggestion.type, SuggestionType.SPELLING)
        self.assertEqual(suggestion.original, "recieve")
        self.assertEqual(suggestion.suggested, "receive")
        self.assertEqual(suggestion.confidence, 0.9)
        self.assertEqual(suggestion.position, (10, 17))


if __name__ == '__main__':
    # Run a demo
    print("Language Enhancement Suggestions Demo")
    print("=" * 40)
    
    enhancer = LanguageEnhancementSuggestions()
    
    sample_text = """
    This recieve test has much books and very good quality. In order to succeed, 
    we need to seperate the work carefully. There is many tasks that require attention.
    The work is important work that needs good work practices. This definately 
    requires a lot of effort to make the work excellent.
    """
    
    print(f"Original text:\n{sample_text}\n")
    
    suggestions = enhancer.analyze_text(sample_text)
    
    print(f"Found {len(suggestions)} suggestions:\n")
    
    for i, suggestion in enumerate(suggestions, 1):
        print(f"{i}. [{suggestion.type.value.upper()}] '{suggestion.original}' → '{suggestion.suggested}'")
        print(f"   {suggestion.explanation} (confidence: {suggestion.confidence:.1f})")
        print(f"   Position: {suggestion.position}\n")
    
    # Show statistics
    stats = enhancer.get_statistics(sample_text)
    print("Text Statistics:")
    for key, value in stats.items():
        print(f"  {key.replace('_', ' ').title()}: {value}")
    
    print("\n" + "=" * 40)
    print("Running unit tests...")
    print("=" * 40)
    
    # Run the unit tests
    unittest.main(verbosity=2, exit=False)