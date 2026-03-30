import re
from typing import List
from app.engine.detectors.base import PIIExtractor, PIIEntity

class RegexPIIExtractor(PIIExtractor):
    """
    A simple fallback PII Extractor using Regular Expressions.
    """
    
    PATTERNS = {
        "EMAIL": r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
        "PHONE_NUMBER": r'\+?\d{1,4}[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
        "CREDIT_CARD": r'\b(?:\d[ -]*?){13,16}\b'
    }

    def analyze(self, text: str) -> List[PIIEntity]:
        entities = []
        for entity_type, pattern in self.PATTERNS.items():
            for match in re.finditer(pattern, text):
                entities.append(PIIEntity(
                    entity_type=entity_type,
                    start=match.start(),
                    end=match.end(),
                    value=match.group()
                ))
        return entities
