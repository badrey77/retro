"""Personal bests, kept between sessions."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


def format_time(seconds: float | None) -> str:
    if seconds is None:
        return "-:--.--"
    hundredths = int(seconds * 100)
    return f"{hundredths // 6000}:{hundredths // 100 % 60:02d}.{hundredths % 100:02d}"


def describe_record(key: str, value: float) -> tuple[str, str]:
    """Turn a stored record into a title and a result."""
    kind, *details = key.split("/")
    if kind == "time-trial":
        return f"Time trial, track {details[0]}", format_time(value)
    if kind == "checkpoint-rush":
        return f"Rush {details[0].lower()}, track {details[1]}", f"{value:.0f} checkpoints"
    if kind == "fastest-lap":
        return f"{details[0]} lap, track {details[1]}", format_time(value)
    return key, f"{value:g}"


@dataclass(frozen=True)
class Record:
    value: float
    trace: list[list[float]] = field(default_factory=list)    # [x, y, heading] samples of a ghost car


class RecordBook:
    """Stores the best result per key. Without a path it only lives in memory."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._records = self._load()

    def _load(self) -> dict[str, Record]:
        if self._path is None:
            return {}
        try:
            return self._parse(json.loads(self._path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}    # missing or damaged: start afresh rather than refuse to run

    @staticmethod
    def _parse(raw: dict) -> dict[str, Record]:
        return {key: Record(float(item["value"]), item["trace"]) for key, item in raw.items()}

    @classmethod
    def from_json(cls, raw: dict) -> "RecordBook":
        book = cls()
        book._records = cls._parse(raw)
        return book

    def to_json(self) -> dict:
        return {key: {"value": record.value, "trace": record.trace} for key, record in self._records.items()}

    @property
    def summaries(self) -> list[tuple[str, str]]:
        """Title and result of every record, newest first."""
        return [describe_record(key, record.value) for key, record in reversed(self._records.items())]

    def best(self, key: str) -> Record | None:
        return self._records.get(key)

    def save(self, key: str, record: Record) -> None:
        self._records.pop(key, None)    # so that the newest is last
        self._records[key] = record
        if self._path is None:
            return
        temporary = self._path.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(self.to_json()), encoding="utf-8")
            os.replace(temporary, self._path)
        except OSError:
            pass    # a read-only folder costs the record, not the race
