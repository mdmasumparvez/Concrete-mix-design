"""Data containers shared by the calculation modules, CLI and report."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


class InputError(Exception):
    def __init__(self, messages):
        self.messages = list(messages)
        super().__init__("; ".join(self.messages))


class DesignError(InputError):
    """Raised when ACI PRC-211.1-22 cannot give a valid design for the inputs."""


@dataclass
class Step:
    number: int
    title: str
    equation: str
    substitution: str
    result: str
    reference: str


class StepLog:
    def __init__(self):
        self.steps: List[Step] = []
        self.warnings: List[str] = []
        self.notes: List[str] = []

    def add(self, title, equation, substitution, result, reference=""):
        self.steps.append(Step(len(self.steps) + 1, title, equation, substitution, result, reference))

    def warn(self, msg):
        if msg not in self.warnings:
            self.warnings.append(msg)

    def note(self, msg):
        if msg not in self.notes:
            self.notes.append(msg)


@dataclass
class ExposureSelection:
    freeze: str = "F0"
    f3_plain: bool = False
    sulfate: str = "S0"
    s3_option: int = 1
    water: str = "W0"
    corrosion: str = "C0"
    prestressed: bool = False
    reduce_air_high_strength: bool = False


@dataclass
class Scm:
    pct: float = 0.0                      # % of total cementitious material by mass
    sg: Optional[float] = None
    fly_ash_class: Optional[str] = None   # "F" or "C"


@dataclass
class FineAggregate:
    sg_ssd: float
    absorption_pct: float
    moisture_pct: float                   # total moisture, % of oven-dry mass
    fineness_modulus: float
    manufactured: bool = False


@dataclass
class CoarseAggregate:
    sg_ssd: float
    absorption_pct: float
    moisture_pct: float
    dry_rodded_kg_m3: float
    nmas_mm: float
    rounded: bool = False


@dataclass
class ProjectInfo:
    project: str = ""
    engineer: str = ""


@dataclass
class Admixture:
    name: str = ""
    sg: float = 1.0
    dosage_pct: float = 0.0               # % of cementitious mass
    water_content_pct: float = 0.0        # water in a liquid admixture, % of admixture mass
    water_basis: str = "none"             # none | table_wra | table_hrwra | user
    water_reduction_pct: float = 0.0


@dataclass
class MixInputs:                          # all dimensional values in SI (MPa, mm, kg/m3, m3)
    fc_mpa: float
    strength_method: str                  # user | std_dev | no_data
    slump_mm: float
    air_entrained: bool
    exposure: ExposureSelection
    volume_m3: float
    cement_type: str
    cement_sg: float
    fa: FineAggregate
    ca: CoarseAggregate
    fcr_user_mpa: Optional[float] = None
    std_dev_mpa: Optional[float] = None
    n_tests: Optional[int] = None
    target_air_pct: Optional[float] = None
    min_cm_kg_m3: float = 0.0
    fly_ash: Scm = field(default_factory=Scm)
    slag: Scm = field(default_factory=Scm)
    silica_fume: Scm = field(default_factory=Scm)
    admixture: Admixture = field(default_factory=Admixture)
    concrete_temp_c: Optional[float] = None
    less_workable: bool = False                 # e.g. pavement: +10 % coarse aggregate (Table 5.3.6 note)
    required_dry_density_kg_m3: Optional[float] = None   # high-density concrete check (Appendix B)
    lab_curve: Optional[list] = None            # [[w/cm, strength MPa], ...] laboratory trial results
    project: ProjectInfo = field(default_factory=ProjectInfo)


@dataclass
class MixResult:
    inputs: MixInputs
    log: StepLog
    fcr_mpa: float
    fcr_basis: str
    exposure: object
    air_pct: float
    slump_in: float
    water: float
    wcm_strength: float
    wcm_selected: float
    wcm_source: str
    cm: float
    wcm_actual: float
    masses: Dict[str, float]
    volumes: Dict[str, float]
    moisture: dict
    batch: Dict[str, float]
    density: dict
    paste_volume: float = 0.0              # (water + cementitious) volume / concrete volume
    adm_water: float = 0.0                 # kg per unit volume, counted as mixing water
    adm_water_counted: bool = False
    curve: Optional[dict] = None           # fitted laboratory w/cm-strength curve
    density_check: Optional[dict] = None
