from abc import ABC, abstractmethod
from typing import List
from pydantic import BaseModel

class PIIEntity(BaseModel):
    entity_type: str
    start: int
    end: int
    value: str

class PIIExtractor(ABC):
    """
    Abstract Base Class representing the Strategy pattern for PII Extraction.
    Any engine (Regex, Presidio, ML) must implement this interface.
    """
    
    @abstractmethod
    def analyze(self, text: str) -> List[PIIEntity]:
        """
        Analyze the text and return a list of PII Entities found.
        """
        pass
