from typing import List
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from app.engine.detectors.base import PIIExtractor, PIIEntity

class PresidioPIIExtractor(PIIExtractor):
    """
    Advanced PII Extractor using Microsoft Presidio (NER).
    Uses the lightweight en_core_web_sm model to save memory and startup time.
    """
    def __init__(self):
        # Configure NLP Engine to use the small model we already installed
        configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
        }
        provider = NlpEngineProvider(nlp_configuration=configuration)
        nlp_engine = provider.create_engine()
        
        self.analyzer = AnalyzerEngine(
            nlp_engine=nlp_engine, 
            supported_languages=["en"]
        )
        
    def analyze(self, text: str) -> List[PIIEntity]:
        # Detect PII entities in text
        results = self.analyzer.analyze(text=text, entities=[], language='en')
        
        entities = []
        for res in results:
            entities.append(PIIEntity(
                entity_type=res.entity_type,
                start=res.start,
                end=res.end,
                value=text[res.start:res.end]
            ))
        return entities
