from typing import List

from pydantic import BaseModel, Field


class MedicalAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Texto clínico do paciente")


class MedicalAnalyzeResponse(BaseModel):
    clinical_summary: str = Field(..., description="Resumo clínico objetivo")
    diagnoses: List[str] = Field(..., description="Possíveis diagnósticos mencionados no texto")
    treatments: List[str] = Field(..., description="Condutas e tratamentos mencionados")
