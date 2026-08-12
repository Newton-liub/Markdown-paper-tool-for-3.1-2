from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from markdown_merger.core import (
    SourceDocument,
    build_output_name,
    discover_documents,
    merge_documents,
    process_document,
)


class MarkdownMergerTests(unittest.TestCase):
    def make_source(self, folder: Path, name: str, content: str) -> SourceDocument:
        path = folder / f"{name}.md"
        path.write_text(content, encoding="utf-8")
        return SourceDocument(path=path, number=int(name), label=name)

    def test_discovers_only_numeric_markdown_in_numeric_order(self) -> None:
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("010.md", "002.md", "总计1-2.md", "readme.txt"):
                (folder / name).write_text("test", encoding="utf-8")
            self.assertEqual([item.label for item in discover_documents(folder)], ["002", "010"])

    def test_cuts_intermediate_content_and_shifts_headings(self) -> None:
        with TemporaryDirectory() as temp:
            source = self.make_source(
                Path(temp),
                "001",
                "# 一、中间分析\n不要保留\n# 二、全局综合分析\n## 1. 趋势\n### 1.1 方向\n正文",
            )
            result = process_document(source)
            self.assertNotIn("不要保留", result.content)
            self.assertIn("# 001\n\n## 二、全局综合分析", result.content)
            self.assertIn("### 1. 趋势", result.content)
            self.assertIn("#### 1.1 方向", result.content)

    def test_supports_bold_section_title_without_hash(self) -> None:
        with TemporaryDirectory() as temp:
            source = self.make_source(
                Path(temp), "007", "表格和中间结果\n\n**研究趋势总结**\n\n1. 第一项\n\n**研究空白识别**"
            )
            result = process_document(source)
            self.assertNotIn("中间结果", result.content)
            self.assertIn("## 研究趋势总结", result.content)
            self.assertIn("**研究空白识别**", result.content)

    def test_does_not_match_marker_in_body_or_code_fence(self) -> None:
        with TemporaryDirectory() as temp:
            source = self.make_source(
                Path(temp),
                "003",
                "正文提到研究趋势总结但不是标题\n```md\n# 全局综合分析\n```\n# 综合分析报告\n内容",
            )
            result = process_document(source)
            self.assertNotIn("正文提到", result.content)
            self.assertIn("## 综合分析报告", result.content)

    def test_missing_policy_skip_and_full(self) -> None:
        with TemporaryDirectory() as temp:
            source = self.make_source(Path(temp), "004", "# 其他章节\n正文")
            skipped = process_document(source, missing_policy="skip")
            retained = process_document(source, missing_policy="full")
            self.assertEqual(skipped.content, "")
            self.assertIn("已跳过", skipped.warning)
            self.assertIn("## 其他章节", retained.content)
            self.assertIn("已保留全文", retained.warning)

    def test_merge_title_and_non_contiguous_output_name(self) -> None:
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            sources = [
                self.make_source(folder, "001", "# 综合分析报告\n甲"),
                self.make_source(folder, "003", "# 综合分析报告\n乙"),
            ]
            content, warnings = merge_documents(sources)
            self.assertEqual(build_output_name(sources), "总计1-3.md")
            self.assertTrue(content.startswith("# 001\n\n## 综合分析报告"))
            self.assertIn("\n\n---\n\n# 003", content)
            self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()