from dataclasses import dataclass, field


@dataclass
class Note:
    path: str
    title: str
    body: str
    private: bool
    links: list[str]
    content_hash: str


@dataclass
class Chunk:
    idx: int
    heading: str | None
    text: str


@dataclass
class SearchHit:
    note_path: str
    note_title: str
    heading: str | None
    content: str
    similarity: float
    via_link: bool = False


@dataclass
class SyncReport:
    vault: str
    created: int = 0
    updated: int = 0
    removed: int = 0
    unchanged: int = 0
    skipped: int = 0
    errors: int = 0
    error_details: list[dict[str, str]] = field(default_factory=list)
