"""Markdown batch merge and normalization core."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable, Sequence

NUMBERED_MARKDOWN = re.compile(r"^(\d+)\.md$", re.IGNORECASE)
HEADING = re.compile(r"^(#{1,6})([ \t]+)(.*?)[ \t]*$")
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
DEFAULT_MARKERS = ("全局综合分析", "综合分析报告", "研究趋势总结")


class MergeError(ValueError):
    """Raised when selected files cannot be merged safely."""


@dataclass(frozen=True)
class SourceDocument:
    path: Path
    number: int
    label: str


@dataclass(frozen=True)
class ProcessedDocument:
    source: SourceDocument
    content: str
    marker: str | None
    warning: str | None = None


def discover_documents(folder: Path) -> list[SourceDocument]:
    """Return numeric Markdown files in natural numeric order."""
    if not folder.is_dir():
        raise MergeError(f"文件夹不存在：{folder}")

    documents: list[SourceDocument] = []
    for path in folder.iterdir():
        if not path.is_file():
            continue
        match = NUMBERED_MARKDOWN.fullmatch(path.name)
        if match:
            documents.append(
                SourceDocument(path=path, number=int(match.group(1)), label=path.stem)
            )
    return sorted(documents, key=lambda item: (item.number, item.label))


def read_markdown(path: Path) -> str:
    """Read common UTF encodings while keeping user-facing failures clear."""
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            raise MergeError(f"无法读取 {path.name}：{exc}") from exc
    raise MergeError(f"无法识别 {path.name} 的文本编码")


def parse_markers(value: str | Iterable[str]) -> tuple[str, ...]:
    if isinstance(value, str):
        parts = re.split(r"[,，;；\n]+", value)
    else:
        parts = list(value)
    markers = tuple(part.strip() for part in parts if part.strip())
    if not markers:
        raise MergeError("至少需要一个目标章节关键词")
    return markers


def _visible_title(line: str) -> str:
    heading = HEADING.match(line)
    text = heading.group(3) if heading else line.strip()
    text = re.sub(r"^\*\*(.*?)\**$", r"\1", text).strip()
    return text


def _is_section_title(line: str) -> bool:
    stripped = line.strip()
    if HEADING.match(line):
        return True
    return bool(re.fullmatch(r"\*\*[^*\n]{1,80}\*\*", stripped))


def find_section_start(lines: Sequence[str], markers: Sequence[str]) -> tuple[int, str] | None:
    """Find the first section using marker priority, outside fenced code blocks."""
    candidates: dict[str, int] = {}
    in_fence = False
    fence_char = ""

    for index, line in enumerate(lines):
        fence = FENCE.match(line)
        if fence:
            token = fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = token[0]
            elif token[0] == fence_char:
                in_fence = False
                fence_char = ""
            continue
        if in_fence:
            continue

        title = _visible_title(line)
        if not _is_section_title(line):
            continue
        for marker in markers:
            if marker not in candidates and marker in title:
                candidates[marker] = index

    for marker in markers:
        if marker in candidates:
            return candidates[marker], marker
    return None


def _heading_level(line: str) -> int | None:
    match = HEADING.match(line)
    return len(match.group(1)) if match else None


def _normalize_headings(lines: Sequence[str], base_level: int) -> list[str]:
    """Make the retained root level two and shift descendants consistently."""
    normalized: list[str] = []
    in_fence = False
    fence_char = ""

    for line in lines:
        fence = FENCE.match(line)
        if fence:
            token = fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = token[0]
            elif token[0] == fence_char:
                in_fence = False
                fence_char = ""
            normalized.append(line)
            continue

        match = None if in_fence else HEADING.match(line)
        if not match:
            normalized.append(line)
            continue

        old_level = len(match.group(1))
        new_level = min(6, max(2, old_level - base_level + 2))
        normalized.append(f"{'#' * new_level} {match.group(3).strip()}")
    return normalized


def process_document(
    source: SourceDocument,
    markers: Sequence[str] = DEFAULT_MARKERS,
    missing_policy: str = "skip",
) -> ProcessedDocument:
    text = read_markdown(source.path).replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    found = find_section_start(lines, markers)

    if found is None:
        warning = f"{source.path.name}：未找到目标章节"
        if missing_policy == "skip":
            return ProcessedDocument(source, "", None, warning + "，已跳过")
        if missing_policy != "full":
            raise MergeError(f"未知的缺失章节处理方式：{missing_policy}")
        retained = lines
        base_level = min(
            (level for line in lines if (level := _heading_level(line)) is not None),
            default=1,
        )
        warning += "，已保留全文"
        marker = None
    else:
        start, marker = found
        retained = lines[start:]
        base_level = _heading_level(lines[start]) or 1
        warning = None

    while retained and not retained[0].strip():
        retained = retained[1:]
    while retained and not retained[-1].strip():
        retained = retained[:-1]

    if retained and _heading_level(retained[0]) is None:
        retained[0] = f"{'#' * base_level} {_visible_title(retained[0])}"

    body = "\n".join(_normalize_headings(retained, base_level)).strip()
    content = f"# {source.label}\n\n{body}" if body else ""
    return ProcessedDocument(source, content, marker, warning)


def build_output_name(documents: Sequence[SourceDocument]) -> str:
    if not documents:
        raise MergeError("请至少选择一个文件")
    numbers = [document.number for document in documents]
    if len(numbers) == 1:
        range_text = str(numbers[0])
    elif numbers == list(range(numbers[0], numbers[-1] + 1)):
        range_text = f"{numbers[0]}-{numbers[-1]}"
    else:
        range_text = "-".join(str(number) for number in numbers)
    return f"总计{range_text}.md"


def merge_documents(
    documents: Sequence[SourceDocument],
    markers: str | Iterable[str] = DEFAULT_MARKERS,
    missing_policy: str = "skip",
) -> tuple[str, list[str]]:
    if not documents:
        raise MergeError("请至少选择一个文件")

    parsed_markers = parse_markers(markers)
    processed = [
        process_document(document, parsed_markers, missing_policy)
        for document in sorted(documents, key=lambda item: (item.number, item.label))
    ]
    sections = [item.content for item in processed if item.content]
    warnings = [item.warning for item in processed if item.warning]
    if not sections:
        raise MergeError("所选文件均未找到目标章节，没有可输出的内容")

    content = "\n\n---\n\n".join(sections) + "\n"
    return content, warnings


def write_merged_file(
    output_folder: Path,
    documents: Sequence[SourceDocument],
    content: str,
    overwrite: bool = False,
) -> Path:
    output_folder.mkdir(parents=True, exist_ok=True)
    output_path = output_folder / build_output_name(documents)
    if output_path.exists() and not overwrite:
        raise MergeError(f"输出文件已存在：{output_path.name}")
    try:
        output_path.write_text(content, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise MergeError(f"无法写入 {output_path}：{exc}") from exc
    return output_path