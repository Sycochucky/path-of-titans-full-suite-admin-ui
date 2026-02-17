from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path


MOD_ID_RE = re.compile(r"^UGC_[A-Za-z0-9_-]+$")


@dataclass
class ModCatalogEntry:
    id: str
    name: str
    category: str = "Other"
    tags: list[str] = field(default_factory=list)
    maps: list[str] = field(default_factory=list)
    status: str = "active"
    source: str = "local"
    notes: str = ""


@dataclass
class ModIssueSummary:
    valid_ids: list[str] = field(default_factory=list)
    duplicate_ids: list[str] = field(default_factory=list)
    invalid_format: list[str] = field(default_factory=list)
    unknown_ids: list[str] = field(default_factory=list)
    unavailable_ids: list[str] = field(default_factory=list)


def validate_mod_id(value: str) -> bool:
    return bool(MOD_ID_RE.match((value or "").strip()))


def _normalize_entry(raw: dict) -> ModCatalogEntry:
    entry = ModCatalogEntry(
        id=str(raw.get("id", "")).strip(),
        name=str(raw.get("name", "")).strip(),
        category=str(raw.get("category", "Other")).strip() or "Other",
        tags=[str(x).strip() for x in (raw.get("tags") or []) if str(x).strip()],
        maps=[str(x).strip() for x in (raw.get("maps") or []) if str(x).strip()],
        status=str(raw.get("status", "active")).strip() or "active",
        source=str(raw.get("source", "local")).strip() or "local",
        notes=str(raw.get("notes", "")).strip(),
    )
    if not entry.id or not entry.name:
        raise ValueError("Mod entries require id and name")
    if not validate_mod_id(entry.id):
        raise ValueError(f"Invalid mod id format: {entry.id}")
    return entry


def load_local(path: Path) -> list[ModCatalogEntry]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("mods", [])
    out: list[ModCatalogEntry] = []
    for item in payload:
        try:
            out.append(_normalize_entry(item))
        except Exception:
            continue
    return out


def save_local(path: Path, entries: list[ModCatalogEntry]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sorted_entries = sorted(entries, key=lambda x: (x.category.lower(), x.name.lower()))
    payload = [asdict(x) for x in sorted_entries]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def import_remote(url: str, timeout: float = 12.0) -> list[ModCatalogEntry]:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        text = response.read().decode("utf-8", errors="replace")
    payload = json.loads(text)
    if isinstance(payload, dict):
        payload = payload.get("mods", [])
    if not isinstance(payload, list):
        raise ValueError("Remote mod catalog must be a list or {'mods': [...]} payload")
    out = []
    for item in payload:
        out.append(_normalize_entry(item))
    return out


def catalog_categories(entries: list[ModCatalogEntry]) -> list[str]:
    values = sorted({x.category.strip() for x in entries if x.category.strip()})
    return ["All"] + values


def filter_entries(entries: list[ModCatalogEntry], query: str = "", category: str = "All") -> list[ModCatalogEntry]:
    q = (query or "").strip().lower()
    c = (category or "All").strip()
    out: list[ModCatalogEntry] = []
    for item in entries:
        if c != "All" and item.category != c:
            continue
        haystack = " ".join([item.id, item.name, item.category, " ".join(item.tags), item.notes]).lower()
        if q and q not in haystack:
            continue
        out.append(item)
    return sorted(out, key=lambda x: (x.category.lower(), x.name.lower()))


def resolve_enabled(ids: list[str], catalog: list[ModCatalogEntry] | None = None, strict: bool = False) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    known = {x.id for x in catalog or []}
    for raw in ids:
        value = str(raw).strip()
        if not validate_mod_id(value):
            continue
        if strict and known and value not in known:
            continue
        if value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def summarize_mod_issues(
    ids: list[str],
    catalog: list[ModCatalogEntry] | None = None,
    unavailable_ids: list[str] | None = None,
) -> ModIssueSummary:
    summary = ModIssueSummary()
    seen: set[str] = set()
    duplicates: set[str] = set()
    known = {x.id for x in (catalog or [])}
    unavailable = {str(x).strip() for x in (unavailable_ids or []) if str(x).strip()}
    for raw in ids:
        value = str(raw).strip()
        if not validate_mod_id(value):
            if value:
                summary.invalid_format.append(value)
            continue
        if value in seen:
            duplicates.add(value)
            continue
        seen.add(value)
        summary.valid_ids.append(value)
        if known and value not in known:
            summary.unknown_ids.append(value)
        if value in unavailable:
            summary.unavailable_ids.append(value)
    summary.duplicate_ids = sorted(duplicates)
    return summary
