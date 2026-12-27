"""Request and response models."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True, strict=True)
    repository_id: int
    package: str = Field(pattern=r"^[A-Za-z0-9]([A-Za-z0-9._-]{0,98}[A-Za-z0-9])?$")
    current_version: str = Field(min_length=1, max_length=100)
    target_version: str = Field(min_length=1, max_length=100)


class QueuedResponse(BaseModel):
    success: bool = True
    report_id: str
    status: str = "queued"


class EvidenceItem(BaseModel):
    id: str
    type: str
    url: str
    version: str
    excerpt: str


class Occurrence(BaseModel):
    file: str
    line: int
    end_line: int
    column: int
    original_code: str
    replacement_code: Optional[str] = None
    required_imports: list[str] = []
    confidence: Literal["high", "medium", "low"]
    resolution: Literal["exact", "inferred", "ambiguous"]
    manual_review: bool
    notes: str = ""


class Rule(BaseModel):
    rule_id: str
    symbol: str
    status: Literal["supported", "deprecated", "removed", "renamed_or_relocated",
                    "signature_changed", "behavior_changed", "unverified"]
    explanation: str
    evidence_ids: list[str]
    occurrences: list[Occurrence]


class Summary(BaseModel):
    total_usages: int = 0
    supported: int = 0
    deprecated: int = 0
    removed: int = 0
    renamed_or_relocated: int = 0
    signature_changed: int = 0
    behavior_changed: int = 0
    unverified: int = 0
    incompatible: int = 0
    affected_files: int = 0
    files_scanned: int = 0


class ReportResponse(BaseModel):
    success: bool = True
    report_id: str
    status: Literal["queued", "running", "completed", "failed"]
    stage: Optional[str] = None
    error: Optional[str] = None
    package: str
    current_version: str
    target_version: str
    summary: Summary = Summary()
    rules: list[Rule] = []
    evidence: list[EvidenceItem] = []
    skipped_files: list[str] = []
    warnings: list[str] = []
    markdown: str = ""
