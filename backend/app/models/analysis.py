from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExtractedItem(BaseModel):
    # The LLM may return a number where a text is expected, e.g. a quantity
    model_config = ConfigDict(coerce_numbers_to_str=True)


class ContractNeed(ExtractedItem):
    category: str = ""
    description: str
    mandatory: bool = False

    @field_validator("mandatory", mode="before")
    @classmethod
    def _read_yes(cls, value):
        """Some models write "oui" instead of true."""
        if isinstance(value, str):
            return value.strip().lower() in ("oui", "true", "yes", "obligatoire")
        return value


class Deliverable(ExtractedItem):
    name: str
    description: str = ""
    deadline: Optional[str] = None
    quantity: Optional[str] = None


class RiskClause(ExtractedItem):
    type: str
    description: str = ""
    severity: str = "medium"  # "high", "medium", "low"
    financial_impact: Optional[str] = None


class MandatoryDocument(ExtractedItem):
    name: str
    deadline: Optional[str] = None
    purpose: str = ""


class AnalysisResult(BaseModel):
    document_id: str
    summary: str
    contract_type: Optional[str] = None
    scope_of_work: Optional[str] = None
    needs: List[ContractNeed] = Field(default_factory=list)
    deliverables: List[Deliverable] = Field(default_factory=list)
    risks: List[RiskClause] = Field(default_factory=list)
    mandatory_requirements: List[MandatoryDocument] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    qualification_score: Optional[float] = None
    truncated: bool = False  # The contract was too long to be analyzed entirely
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AnalysisResponse(BaseModel):
    analysis_id: str
    document_id: str
    status: str
    result: Optional[AnalysisResult] = None
