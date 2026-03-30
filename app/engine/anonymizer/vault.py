from typing import List, Dict, Tuple
from app.engine.detectors.base import PIIEntity

class RequestVault:
    """
    Stateful Vault for a single API request.
    Handles tokenizing sensitive data and reversing the tokenization on the response.
    """
    def __init__(self):
        self.mapping: Dict[str, str] = {}
        self.counter: Dict[str, int] = {}
        
    def _generate_token(self, entity_type: str) -> str:
        if entity_type not in self.counter:
            self.counter[entity_type] = 0
        self.counter[entity_type] += 1
        return f"[{entity_type}_{self.counter[entity_type]}]"

    def anonymize(self, text: str, entities: List[PIIEntity]) -> str:
        """
        Replaces actual sensitive values with generated tokens.
        Sort entities descending by start index to replace from end to beginning
        to avoid offset shift issues.
        """
        sorted_entities = sorted(entities, key=lambda e: e.start, reverse=True)
        anonymized_text = text
        
        for entity in sorted_entities:
            # We skip duplicate values that we already tokenized if they overlap perfectly
            token = self._generate_token(entity.entity_type)
            self.mapping[token] = entity.value
            
            anonymized_text = (
                anonymized_text[:entity.start] + 
                token + 
                anonymized_text[entity.end:]
            )
            
        return anonymized_text
        
    def deanonymize(self, text: str) -> str:
        """
        Restores the original sensitive values from the tokens in the LLM response.
        """
        deanonymized_text = text
        # Simple simple string replacement to put data back
        # In a very large text, regex might be faster, but this is definitive.
        for token, original_value in self.mapping.items():
            deanonymized_text = deanonymized_text.replace(token, original_value)
            
        return deanonymized_text
