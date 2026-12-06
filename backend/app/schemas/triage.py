from typing import List, Optional
from pydantic import BaseModel, Field

class TriageRequest(BaseModel):
    title: str = Field(..., min_length=3, examples=['kubelet panic on arm64: kubeadm init failed'])
    body: Optional[str] = Field(default='', examples=['Running kubeadm init on an arm64 machine fails...'])
    threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0,
                                       description='Duplicate cut-off, default 0.65 from the notebook')
    top_k: int = Field(default=5, ge=1, le=20)
    model: Optional[str] = Field(default=None,
                                 description='One of: Random Forest (default), SVM (Linear), Logistic Regression, Naive Bayes')

class DuplicateHit(BaseModel):
    number: Optional[int] = None
    title: str
    kind: Optional[str] = None
    score: float

class TriageResponse(BaseModel):
    predicted_kind: str
    model_used: str = 'Random Forest'
    available_models: List[str] = []
    confidence: float
    probabilities: dict
    top_terms: List[str]
    duplicates: List[DuplicateHit]
    similar: List[dict]
    threshold: float
    history_id: Optional[int] = None

class BatchRowResult(BaseModel):
    title: str
    predicted_kind: str
    confidence: float
    duplicate_count: int
