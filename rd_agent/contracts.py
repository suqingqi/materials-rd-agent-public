"""Conservative data contract. Missing is None, never zero by inference."""
from dataclasses import dataclass, field
from enum import Enum
import math

class Origin(str, Enum):
    LITERATURE = 'literature_reported'
    EXPERIMENT = 'experimental_measured'
    SYNTHETIC = 'synthetic'
    LEGACY = 'mixed_unknown'
    PREDICTION = 'model_prediction'
    PROPOSAL = 'untested_proposal'

@dataclass(frozen=True)
class Evidence:
    source_id: str
    locator: str
    review_status: str
    pdf_page: int | None = None
    pdf_sha256: str | None = None
    def __post_init__(self):
        if not all(isinstance(x,str) and x.strip() for x in (self.source_id,self.locator,self.review_status)):
            raise ValueError('evidence requires source, locator and review status')
        if self.pdf_page is not None and (type(self.pdf_page) is not int or self.pdf_page < 1):
            raise ValueError('PDF page must be physical 1-based integer')
        if self.pdf_sha256 is not None and (len(self.pdf_sha256)!=64 or any(c not in '0123456789abcdef' for c in self.pdf_sha256.lower())):
            raise ValueError('invalid PDF SHA256')

@dataclass(frozen=True)
class Measurement:
    name: str
    value: float | str | None
    unit: str | None
    origin: Origin
    evidence: Evidence | None = None
    conditions: dict = field(default_factory=dict)
    def __post_init__(self):
        if not isinstance(self.origin,Origin): raise ValueError('explicit origin required')
        if self.value is not None and self.origin in (Origin.LITERATURE, Origin.EXPERIMENT) and self.evidence is None:
            raise ValueError('measured/reported values require evidence')
        if self.origin is Origin.PROPOSAL and self.value is not None:
            raise ValueError('untested proposal cannot contain measured performance')
        if self.value is not None:
            if self.name=='burning_rating':
                if not isinstance(self.value,str) or not self.value.strip(): raise ValueError('rating must be original nonempty text')
            elif type(self.value) not in (float,int) or not math.isfinite(self.value): raise ValueError('numeric property must be finite')
            elif self.unit=='%' and not 0<=self.value<=100: raise ValueError('percent out of range')
        if self.conditions.get('thickness_mm') is not None:
            t=self.conditions['thickness_mm']
            if type(t) not in (float,int) or not math.isfinite(t) or t<=0: raise ValueError('invalid specimen thickness')

@dataclass(frozen=True)
class Sample:
    record_id: str
    sample_id: str
    origin: Origin
    matrix: str
    basis: str | None
    components: dict[str,float]
    composition_complete: bool
    composition_evidence: Evidence | None
    properties: tuple[Measurement,...]
    raw: dict = field(default_factory=dict)
    def __post_init__(self):
        if not self.record_id or not self.sample_id or not isinstance(self.origin,Origin): raise ValueError('record/sample identity and origin required')
        for v in self.components.values():
            if type(v) not in (float,int) or not math.isfinite(v) or v<0: raise ValueError('invalid composition')
        if self.composition_complete and not self.components: raise ValueError('complete composition cannot be empty')
        if self.composition_complete and self.basis=='wt%' and not math.isclose(sum(self.components.values()),100,abs_tol=0.5): raise ValueError('wt% mass balance failed')
        if self.composition_complete and self.basis is None: raise ValueError('complete composition needs known basis')
        if self.components and self.origin in (Origin.LITERATURE,Origin.EXPERIMENT) and self.composition_evidence is None: raise ValueError('composition evidence required')
        if any(p.origin != self.origin for p in self.properties): raise ValueError('mixed property origins must be separate records in v0.1')
        if len({p.name for p in self.properties})!=len(self.properties): raise ValueError('duplicate property')

    def training_blockers(self, target: str) -> list[str]:
        """Conservative pre-screen, not authorization to train. No automatic cross-study pooling."""
        issues=[]
        if self.origin not in (Origin.LITERATURE,Origin.EXPERIMENT): issues.append('origin_not_verified_measurement')
        if not self.composition_complete or self.basis!='wt%': issues.append('composition_or_basis_incomplete')
        p=next((p for p in self.properties if p.name==target),None)
        if p is None or p.value is None: issues.append('target_missing')
        else:
            if p.evidence is None or p.evidence.review_status!='HUMAN_VERIFIED': issues.append('target_review_pending')
            if not p.conditions.get('standard'): issues.append('test_standard_missing')
            if target in ('loi','burning_rating','transmittance','haze') and p.conditions.get('thickness_mm') is None: issues.append('specimen_thickness_missing')
            if target=='burning_rating' and (p.conditions.get('orientation')!='vertical' or p.value not in ('V-0','V-1','V-2')): issues.append('vertical_class_scope_unresolved')
        if not self.composition_evidence or self.composition_evidence.review_status!='HUMAN_VERIFIED': issues.append('composition_review_pending')
        return issues

@dataclass(frozen=True)
class ResearchTask:
    task_id: str
    material_system: str
    target: str
    constraints: dict = field(default_factory=dict)
    def __post_init__(self):
        if not all(isinstance(x,str) and x.strip() for x in (self.task_id,self.material_system,self.target)): raise ValueError('task identity, scope and target required')

@dataclass(frozen=True)
class ToolResult:
    tool: str
    status: str
    data: dict = field(default_factory=dict)
    warnings: tuple[str,...] = ()
    def __post_init__(self):
        if self.status not in ('OK','INSUFFICIENT_EVIDENCE','INVALID_INPUT','ERROR'): raise ValueError('invalid tool status')
