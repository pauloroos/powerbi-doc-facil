"""Descoberta unificada de fontes PBIX e PBIP."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, List, Optional, Set

SourceType = Literal["pbix", "pbip"]


class NoProjectSourcesError(Exception):
    """Nenhuma fonte válida (.pbix ou PBIP) encontrada na pasta."""


@dataclass(frozen=True)
class ProjectSource:
    display_name: str
    source_type: SourceType
    root_path: str
    semantic_model_dir: Optional[str]
    report_dir: Optional[str]


def _read_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _is_report_dir(path: Path) -> bool:
    return path.is_dir() and path.name.lower().endswith(".report") and (path / "definition.pbir").is_file()


def _has_tmdl_definition(path: Path) -> bool:
    definition = path / "definition"
    if not definition.is_dir():
        return False
    if (definition / "model.tmdl").is_file():
        return True
    tables_dir = definition / "tables"
    if tables_dir.is_dir() and any(tables_dir.glob("*.tmdl")):
        return True
    return any(definition.glob("*.tmdl"))


def _is_semantic_model_dir(path: Path) -> bool:
    if not path.is_dir() or not path.name.lower().endswith(".semanticmodel"):
        return False
    return (
        (path / "definition.pbism").is_file()
        or (path / "definition" / "model.bim").is_file()
        or (path / "model.bim").is_file()
        or _has_tmdl_definition(path)
    )


def _report_name_from_dir(report_dir: Path) -> str:
    name = report_dir.name
    if name.lower().endswith(".report"):
        return name[: -len(".Report")] if name.endswith(".Report") else name[:-7]
    return name


def _resolve_pbip_artifacts(pbip_path: Path) -> tuple[Optional[Path], Optional[Path]]:
    root = pbip_path.parent
    try:
        payload = _read_json(pbip_path)
    except Exception:
        return None, None

    report_dir: Optional[Path] = None
    semantic_dir: Optional[Path] = None
    for artifact in payload.get("artifacts") or []:
        if isinstance(artifact, dict):
            if "report" in artifact:
                rel = (artifact["report"] or {}).get("path")
                if rel:
                    candidate = (root / rel).resolve()
                    if _is_report_dir(candidate):
                        report_dir = candidate
            if "dataset" in artifact:
                rel = (artifact["dataset"] or {}).get("path")
                if rel:
                    candidate = (root / rel).resolve()
                    if _is_semantic_model_dir(candidate):
                        semantic_dir = candidate

    if report_dir is None:
        stem = pbip_path.stem
        fallback = root / f"{stem}.Report"
        if _is_report_dir(fallback):
            report_dir = fallback
    if semantic_dir is None:
        stem = pbip_path.stem
        fallback = root / f"{stem}.SemanticModel"
        if _is_semantic_model_dir(fallback):
            semantic_dir = fallback
    return report_dir, semantic_dir


def _source_from_pbip(pbip_path: Path) -> ProjectSource:
    report_dir, semantic_dir = _resolve_pbip_artifacts(pbip_path)
    display_name = _report_name_from_dir(report_dir) if report_dir else pbip_path.stem
    return ProjectSource(
        display_name=display_name,
        source_type="pbip",
        root_path=str(pbip_path.resolve()),
        semantic_model_dir=str(semantic_dir.resolve()) if semantic_dir else None,
        report_dir=str(report_dir.resolve()) if report_dir else None,
    )


def _source_from_report_only(report_dir: Path) -> ProjectSource:
    return ProjectSource(
        display_name=_report_name_from_dir(report_dir),
        source_type="pbip",
        root_path=str(report_dir.resolve()),
        semantic_model_dir=None,
        report_dir=str(report_dir.resolve()),
    )


def _is_pbip_project_root(folder: Path) -> bool:
    if any(p.suffix.lower() == ".pbip" for p in folder.iterdir() if p.is_file()):
        return True
    report_dirs = [p for p in folder.iterdir() if _is_report_dir(p)]
    semantic_dirs = [p for p in folder.iterdir() if _is_semantic_model_dir(p)]
    return bool(report_dirs and (semantic_dirs or any(p.suffix.lower() == ".pbip" for p in folder.iterdir() if p.is_file())))


def _discover_root_mode(folder: Path) -> List[ProjectSource]:
    pbip_files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pbip")
    if pbip_files:
        return [_source_from_pbip(pbip_files[0])]

    report_dirs = sorted((p for p in folder.iterdir() if _is_report_dir(p)), key=lambda p: p.name.lower())
    semantic_dirs = {p.resolve() for p in folder.iterdir() if _is_semantic_model_dir(p)}
    sources: List[ProjectSource] = []
    for report_dir in report_dirs:
        semantic_dir: Optional[Path] = None
        for candidate in semantic_dirs:
            if candidate.name.replace(".SemanticModel", "") == report_dir.name.replace(".Report", ""):
                semantic_dir = candidate
                break
        if semantic_dir is None and len(semantic_dirs) == 1:
            semantic_dir = next(iter(semantic_dirs))
        sources.append(
            ProjectSource(
                display_name=_report_name_from_dir(report_dir),
                source_type="pbip",
                root_path=str(folder.resolve()),
                semantic_model_dir=str(semantic_dir.resolve()) if semantic_dir else None,
                report_dir=str(report_dir.resolve()),
            )
        )
    return sources


def _discover_batch_mode(folder: Path) -> List[ProjectSource]:
    sources: List[ProjectSource] = []
    claimed_reports: Set[str] = set()
    claimed_semantic: Set[str] = set()

    pbip_files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pbip")
    for pbip_path in pbip_files:
        source = _source_from_pbip(pbip_path)
        sources.append(source)
        if source.report_dir:
            claimed_reports.add(str(Path(source.report_dir).resolve()))
        if source.semantic_model_dir:
            claimed_semantic.add(str(Path(source.semantic_model_dir).resolve()))

    for pbix_path in sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pbix"):
        sources.append(
            ProjectSource(
                display_name=pbix_path.stem,
                source_type="pbix",
                root_path=str(pbix_path.resolve()),
                semantic_model_dir=None,
                report_dir=None,
            )
        )

    for report_dir in sorted((p for p in folder.iterdir() if _is_report_dir(p)), key=lambda p: p.name.lower()):
        resolved = str(report_dir.resolve())
        if resolved in claimed_reports:
            continue
        sources.append(_source_from_report_only(report_dir))

    for semantic_dir in sorted((p for p in folder.iterdir() if _is_semantic_model_dir(p)), key=lambda p: p.name.lower()):
        resolved = str(semantic_dir.resolve())
        if resolved in claimed_semantic:
            continue
        stem = semantic_dir.name.replace(".SemanticModel", "").replace(".semanticmodel", "")
        matching_report = folder / f"{stem}.Report"
        if _is_report_dir(matching_report) and str(matching_report.resolve()) not in claimed_reports:
            sources.append(
                ProjectSource(
                    display_name=stem,
                    source_type="pbip",
                    root_path=str(folder.resolve()),
                    semantic_model_dir=resolved,
                    report_dir=str(matching_report.resolve()),
                )
            )
    return sources


def _discover_one_level_nested(root: Path) -> List[ProjectSource]:
    """Projetos PBIP/PBIX dentro de subpastas imediatas (ex.: pasta de clientes)."""
    nested: List[ProjectSource] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not child.is_dir():
            continue
        if _is_pbip_project_root(child):
            nested.extend(_discover_root_mode(child))
            continue
        nested.extend(_discover_batch_mode(child))
    return nested


def discover_project_sources(folder: str | os.PathLike[str]) -> List[ProjectSource]:
    """Retorna fontes normalizadas na pasta (modo lote ou raiz de projeto PBIP)."""
    root = Path(folder).resolve()
    if not root.is_dir():
        raise FileNotFoundError(str(root))

    if _is_pbip_project_root(root) and not any(
        p.is_file() and p.suffix.lower() == ".pbix" for p in root.iterdir()
    ):
        sources = _discover_root_mode(root)
    else:
        sources = _discover_batch_mode(root)

    if not sources:
        sources = _discover_one_level_nested(root)

    deduped: List[ProjectSource] = []
    seen: Set[tuple[str, str]] = set()
    for source in sources:
        key = (source.source_type, source.display_name.lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(source)
    return deduped


def discover_project_sources_or_raise(folder: str | os.PathLike[str]) -> List[ProjectSource]:
    sources = discover_project_sources(folder)
    if not sources:
        raise NoProjectSourcesError(str(folder))
    return sources
