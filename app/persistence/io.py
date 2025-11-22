"""JSON serialization helpers with Pydantic validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List, Sequence, TypeVar, Union

from pydantic import TypeAdapter, ValidationError

from app.domain.models import Escenario, Laboratorio, Workflow

PathLike = Union[str, Path]

LAB_ADAPTER = TypeAdapter(Laboratorio)
LAB_LIST_ADAPTER = TypeAdapter(List[Laboratorio])
WORKFLOW_ADAPTER = TypeAdapter(Workflow)
WORKFLOW_LIST_ADAPTER = TypeAdapter(List[Workflow])
ESCENARIO_ADAPTER = TypeAdapter(Escenario)


def _read_json(path: PathLike) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: PathLike, payload: object) -> None:
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)
    path_obj.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def save_lab_json(lab: Laboratorio, path: PathLike) -> None:
    """Persist a single laboratory definition as JSON."""

    _write_json(path, lab.to_dict())


def load_lab_json(path: PathLike) -> Laboratorio:
    """Load and validate a laboratory definition."""

    data = _read_json(path)
    try:
        return LAB_ADAPTER.validate_python(data)
    except ValidationError as exc:  # pragma: no cover - helpful runtime info
        raise ValueError(f"Laboratorio inválido en {path}: {exc}") from exc


def save_labs_json(labs: Sequence[Laboratorio], path: PathLike) -> None:
    """Persist multiple labs into a single JSON document."""

    _write_json(path, [lab.to_dict() for lab in labs])


def load_labs_json(path: PathLike) -> List[Laboratorio]:
    """Load a list of laboratories."""

    data = _read_json(path)
    try:
        return LAB_LIST_ADAPTER.validate_python(data)
    except ValidationError as exc:
        raise ValueError(f"Labs inválidos en {path}: {exc}") from exc


def save_workflow_json(workflow: Workflow, path: PathLike) -> None:
    _write_json(path, workflow.to_dict())


def load_workflow_json(path: PathLike) -> Workflow:
    data = _read_json(path)
    try:
        return WORKFLOW_ADAPTER.validate_python(data)
    except ValidationError as exc:
        raise ValueError(f"Workflow inválido en {path}: {exc}") from exc


def save_workflows_json(workflows: Sequence[Workflow], path: PathLike) -> None:
    _write_json(path, [wf.to_dict() for wf in workflows])


def load_workflows_json(path: PathLike) -> List[Workflow]:
    data = _read_json(path)
    try:
        return WORKFLOW_LIST_ADAPTER.validate_python(data)
    except ValidationError as exc:
        raise ValueError(f"Workflows inválidos en {path}: {exc}") from exc


def save_escenario_json(escenario: Escenario, path: PathLike) -> None:
    _write_json(path, escenario.to_dict())


def load_escenario_json(path: PathLike) -> Escenario:
    data = _read_json(path)
    try:
        return ESCENARIO_ADAPTER.validate_python(data)
    except ValidationError as exc:
        raise ValueError(f"Escenario inválido en {path}: {exc}") from exc


def iter_labs_from_dir(directory: PathLike) -> Iterable[Laboratorio]:
    """Yield all lab JSON files inside a directory."""

    base = Path(directory)
    for json_file in base.glob("*.json"):
        yield load_lab_json(json_file)


__all__ = [
    "save_lab_json",
    "load_lab_json",
    "save_labs_json",
    "load_labs_json",
    "save_workflow_json",
    "load_workflow_json",
    "save_workflows_json",
    "load_workflows_json",
    "save_escenario_json",
    "load_escenario_json",
    "iter_labs_from_dir",
]
