import re

def detect_negation_conflict(text1, text2):
    """
    Simple rule: if one sentence contains negation and the other doesn't,
    and they share a subject-verb-object structure, flag as potential contradiction.
    """
    negation_words = ["not", "never", "no", "none", "cannot", "n't"]
    has_negation1 = any(word in text1.lower() for word in negation_words)
    has_negation2 = any(word in text2.lower() for word in negation_words)

    if has_negation1 != has_negation2:
        shared_words = set(text1.lower().split()) & set(text2.lower().split())
        if len(shared_words) > 3:
            return True
    return False
