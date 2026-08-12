"""Markdown organizer package."""

from .core import (
    DEFAULT_MARKERS,
    MergeError,
    SourceDocument,
    build_output_name,
    discover_documents,
    merge_documents,
    process_document,
    write_merged_file,
)

__all__ = [
    "DEFAULT_MARKERS",
    "MergeError",
    "SourceDocument",
    "build_output_name",
    "discover_documents",
    "merge_documents",
    "process_document",
    "write_merged_file",
]