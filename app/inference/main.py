import os
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

try:
    from transformers import pipeline
except ImportError:
    raise RuntimeError("HuggingFace 'transformers' library is required for the Inference Service.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="LLM Firewall - Remote Inference API")

# Initialize Heavy Machine Learning Model once at boot
MODEL_NAME = os.getenv("HUGGINGFACE_MODEL", "ProtectAI/deberta-v3-base-prompt-injection")
logger.info(f"[*] Booting Remote Inference Engine...")
logger.info(f"[*] Loading transformer model: {MODEL_NAME}")
classifier = pipeline("text-classification", model=MODEL_NAME)
logger.info("[+] ML Model loaded into Inference RAM.")

class InferenceRequest(BaseModel):
    text: str

@app.post("/v1/detect")
async def detect_intent(request: InferenceRequest):
    """
    Evaluate the semantic intent of the text to detect prompt injections.
    """
    try:
        # e.g., [{'label': 'INJECTION', 'score': 0.99}]
        result = classifier(request.text, truncation=True, max_length=512)
        if result and len(result) > 0:
            return {"status": "success", "prediction": result[0]}
        return {"status": "error", "prediction": None}
    except Exception as e:
        logger.error(f"ML Inference Engine Error: {e}")
        raise HTTPException(status_code=500, detail="Internal ML processing error.")
