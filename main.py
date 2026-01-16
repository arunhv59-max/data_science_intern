from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from typing import Optional, List, Dict, Any
import os
from dotenv import load_dotenv
import uvicorn

load_dotenv()

from data_layer import DataLayer
from llm_handler import LLMHandler

app = FastAPI(
    title="Clinical Summary Generator API",
    description="Generate clinical summaries from EHR data using LLM",
    version="1.0.0"
)

cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if cors_origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

data_dir = os.getenv("DATA_DIR", "data")
data_layer = DataLayer(data_dir=data_dir)
llm_handler = LLMHandler()


class SummaryRequest(BaseModel):
    patient_id: int


class Citation(BaseModel):
    text: str
    source: str
    source_file: str
    date: Optional[str] = None


class SummaryResponse(BaseModel):
    patient_id: int
    summary: str
    citations: List[Citation] = []
    raw_data: Optional[Dict[str, Any]] = None


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.get("/patients")
async def get_patients():
    patients = data_layer.get_available_patients()
    return {"patients": patients, "count": len(patients)}


@app.post("/generate_summary", response_model=SummaryResponse)
async def generate_summary(request: SummaryRequest) -> SummaryResponse:
    patient_id = request.patient_id
    
    try:
        patient_data = data_layer.get_patient_data(patient_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found: {str(e)}")
    
    has_data = any([
        patient_data["diagnoses"],
        patient_data["medications"],
        patient_data["vitals"],
        patient_data["notes"],
        patient_data["wounds"],
        patient_data["oasis"]
    ])
    
    if not has_data:
        raise HTTPException(status_code=404, detail=f"No clinical data found for patient {patient_id}")
    
    try:
        result = llm_handler.generate_summary_with_citations(patient_data)
        summary_text = result.get("summary", "")
        citations = result.get("citations", [])
        
        citation_objects = [
            Citation(
                text=c.get("text", ""),
                source=c.get("source", ""),
                source_file=c.get("source_file", ""),
                date=c.get("date")
            )
            for c in citations
        ]
        
        return SummaryResponse(
            patient_id=patient_id,
            summary=summary_text,
            citations=citation_objects,
            raw_data=patient_data
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")


@app.get("/patient/{patient_id}/data")
async def get_patient_data(patient_id: int) -> Dict[str, Any]:
    try:
        patient_data = data_layer.get_patient_data(patient_id)
        return patient_data
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found: {str(e)}")


if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    log_level = os.getenv("LOG_LEVEL", "info")
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level=log_level
    )
