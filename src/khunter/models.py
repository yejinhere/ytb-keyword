from dataclasses import dataclass, field
from datetime import datetime, UTC


@dataclass
class KeywordRow:
    collected_at: str
    source: str
    age_type: str
    category_id: str
    category_name: str
    rank: int
    title: str
    status: str
    rank_fluctuation: int
    rank_id: str
    sub_category: str
    collector_status: str


@dataclass
class Snapshot:
    cambo_id: str
    age_type: str
    category_id: str
    category_name: str
    status: str  # success | partial | failed
    rows: list[KeywordRow] = field(default_factory=list)
    error: str | None = None
    raw_response: list | dict | None = None
    collected_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"))
