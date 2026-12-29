# src/destin/errors.py

from enum import IntEnum


class ExitCode(IntEnum):
    OK = 0
    ERROR = 1
    CONFIG = 2
    INTERRUPTED = 130


class DestinError(Exception):
    """Base class for all expected errors in destin."""

    exit_code: int = ExitCode.ERROR


class ConfigError(DestinError):
    """Invalid, missing, or unreadable configuration."""

    exit_code: int = ExitCode.CONFIG


class PlannerError(DestinError):
    """Errors while building or validating an execution plan."""


class ExecutionError(DestinError):
    """Runtime/IO failures (filesystem, permissions, external commands)."""
