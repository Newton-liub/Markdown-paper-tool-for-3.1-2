"""Tkinter desktop interface for the Markdown organizer."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import (
    DEFAULT_MARKERS,
    MergeError,
    SourceDocument,
    build_output_name,
    discover_documents,
    merge_documents,
    write_merged_file,
)


HELP_TEXT = """Markdown 论文集整理工具使用说明

一、工具作用

本工具用于批量整理名称为 001.md、002.md、003.md 等纯数字编号的 Markdown 文件。它可以从每个文件的正式综合分析章节开始保留内容，删除该章节上方的分析矩阵、过程说明等中间产物，再统一标题层级并合并为一个 Markdown 文件。

二、使用前准备

1. 将需要整理的 Markdown 文件放在同一个文件夹中。
2. 文件名应为纯数字，例如 001.md、002.md、011.md。
3. “总计1-5.md”等非纯数字文件不会被加载，因此不会误合并以前生成的结果。

三、具体操作步骤

1. 点击“浏览…”选择存放 Markdown 文件的文件夹。
2. 工具会自动读取并按编号从小到大排列文件。
3. 在左侧文件列表中选择需要合并的文件：
   · 按住 Ctrl 可以逐个多选或取消某个文件；
   · 按住 Shift 可以连续选择多个文件；
   · 也可以使用“全选”“取消全选”“反选”按钮。
4. 一般无需修改“目标章节关键词”。默认按以下优先级寻找：
   全局综合分析 → 综合分析报告 → 研究趋势总结。
5. 选择找不到目标章节时的处理方式：
   · 跳过并提示（推荐）：不把异常文件写入结果；
   · 保留全文并提示：完整保留该文件，并统一其标题层级。
6. 点击“预览整理结果”，检查右侧内容是否符合预期。
7. 点击“生成 Markdown”，选择保存位置并确认文件名。

四、生成结果规则

1. 每个论文集使用一级标题，例如“# 001”。
2. 原来的“全局综合分析”等目标章节统一变为二级标题。
3. 目标章节下的其他标题依次降低一级，最多到六级标题。
4. 不修改代码块中的井号和内容。
5. 不同论文集之间使用分隔线隔开。
6. 连续选择 001 至 005 时，默认生成“总计1-5.md”。
7. 非连续选择 001、003、005 时，默认生成“总计1-3-5.md”。

五、目标章节关键词说明

关键词按从左到右的优先级匹配，可使用中文逗号、英文逗号、分号或换行分隔。如果 AI 生成的正式章节名称不同，可以把对应标题关键词添加到输入框中。

例如文件使用“最终综合结论”作为正式章节，可以改为：
全局综合分析，综合分析报告，研究趋势总结，最终综合结论

六、常见问题

1. 文件没有显示
请确认文件扩展名为 .md，且文件名只有数字。README.md、总计1-5.md 等文件不会显示。

2. 某个文件被跳过
该文件没有找到目标章节。可以检查标题文字、增加关键词，或选择“保留全文并提示”。

3. 合并范围不正确
请先使用“预览整理结果”。如果截取位置过早或过晚，应调整目标章节关键词及其优先级。

4. 输出文件可以再次放回源文件夹吗
可以。因为输出名以“总计”开头，不是纯数字，下次刷新时不会被再次加载。

5. 原始文件会被修改吗
不会。本工具只读取原始文件，并另存为新的合并文件。
"""

ABOUT_TEXT = """Markdown 论文集整理工具

版本：1.1.0

用途：批量截取、规范化并合并 AI 生成的 Markdown 论文集。

本工具只在本地读取和处理文件，不会上传文档，也不会修改原始文件。
"""


class MarkdownMergerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Markdown 论文集整理工具")
        self.root.geometry("980x680")
        self.root.minsize(820, 560)

        self.folder = tk.StringVar(value=str(Path.cwd() / "test"))
        self.markers = tk.StringVar(value="，".join(DEFAULT_MARKERS))
        self.missing_policy = tk.StringVar(value="skip")
        self.status = tk.StringVar(value="请选择包含 001.md、002.md 等文件的文件夹")
        self.documents: list[SourceDocument] = []
        self.preview_content = ""

        self._configure_style()
        self._build_menu()
        self._build_ui()
        self.refresh_files(silent=True)

    def _configure_style(self) -> None:
        style = ttk.Style()
        available = style.theme_names()
        if "vista" in available:
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"))
        style.configure("Hint.TLabel", foreground="#5f6b7a")
        style.configure("Accent.TButton", font=("Microsoft YaHei UI", 10, "bold"))

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(self.root)
        help_menu = tk.Menu(menu_bar, tearoff=False)
        help_menu.add_command(label="使用说明", accelerator="F1", command=self.show_help)
        help_menu.add_separator()
        help_menu.add_command(label="关于本工具", command=self.show_about)
        menu_bar.add_cascade(label="帮助", menu=help_menu)
        self.root.configure(menu=menu_bar)
        self.root.bind("<F1>", lambda _event: self.show_help())

    def _build_ui(self) -> None:
        shell = ttk.Frame(self.root, padding=20)
        shell.pack(fill=tk.BOTH, expand=True)

        ttk.Label(shell, text="Markdown 论文集整理工具", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            shell,
            text="选择编号文件，自动移除分析中间产物、统一标题层级并生成合并文档。",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(4, 18))

        folder_row = ttk.Frame(shell)
        folder_row.pack(fill=tk.X)
        ttk.Label(folder_row, text="源文件夹", width=10).pack(side=tk.LEFT)
        ttk.Entry(folder_row, textvariable=self.folder).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(folder_row, text="浏览…", command=self.choose_folder).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(folder_row, text="刷新", command=self.refresh_files).pack(side=tk.LEFT, padx=(8, 0))

        options = ttk.LabelFrame(shell, text="整理规则", padding=12)
        options.pack(fill=tk.X, pady=14)
        marker_row = ttk.Frame(options)
        marker_row.pack(fill=tk.X)
        ttk.Label(marker_row, text="目标章节关键词", width=14).pack(side=tk.LEFT)
        ttk.Entry(marker_row, textvariable=self.markers).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(marker_row, text="按优先级，用逗号分隔", style="Hint.TLabel").pack(side=tk.LEFT, padx=(8, 0))

        policy_row = ttk.Frame(options)
        policy_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(policy_row, text="未找到目标章节", width=14).pack(side=tk.LEFT)
        ttk.Radiobutton(policy_row, text="跳过并提示（推荐）", variable=self.missing_policy, value="skip").pack(side=tk.LEFT)
        ttk.Radiobutton(policy_row, text="保留全文并提示", variable=self.missing_policy, value="full").pack(side=tk.LEFT, padx=(18, 0))

        main = ttk.Panedwindow(shell, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True)

        selection = ttk.LabelFrame(main, text="文件选择", padding=10)
        preview = ttk.LabelFrame(main, text="结果预览", padding=10)
        main.add(selection, weight=2)
        main.add(preview, weight=3)

        actions = ttk.Frame(selection)
        actions.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(actions, text="全选", command=self.select_all).pack(side=tk.LEFT)
        ttk.Button(actions, text="取消全选", command=self.clear_selection).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(actions, text="反选", command=self.invert_selection).pack(side=tk.LEFT, padx=(8, 0))

        list_frame = ttk.Frame(selection)
        list_frame.pack(fill=tk.BOTH, expand=True)
        self.file_list = tk.Listbox(
            list_frame,
            selectmode=tk.EXTENDED,
            exportselection=False,
            activestyle="dotbox",
            font=("Consolas", 11),
        )
        file_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=file_scroll.set)
        self.file_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        file_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_list.bind("<<ListboxSelect>>", lambda _event: self.update_status())

        preview_frame = ttk.Frame(preview)
        preview_frame.pack(fill=tk.BOTH, expand=True)
        self.preview = tk.Text(
            preview_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            undo=False,
            state=tk.DISABLED,
        )
        preview_y = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.preview.yview)
        preview_x = ttk.Scrollbar(preview_frame, orient=tk.HORIZONTAL, command=self.preview.xview)
        self.preview.configure(yscrollcommand=preview_y.set, xscrollcommand=preview_x.set)
        self.preview.grid(row=0, column=0, sticky="nsew")
        preview_y.grid(row=0, column=1, sticky="ns")
        preview_x.grid(row=1, column=0, sticky="ew")
        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        footer = ttk.Frame(shell)
        footer.pack(fill=tk.X, pady=(14, 0))
        ttk.Label(footer, textvariable=self.status, style="Hint.TLabel").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(footer, text="预览整理结果", command=self.generate_preview).pack(side=tk.RIGHT)
        ttk.Button(footer, text="生成 Markdown", command=self.save_result, style="Accent.TButton").pack(side=tk.RIGHT, padx=(0, 8))

    def show_help(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("使用说明 - Markdown 论文集整理工具")
        window.geometry("760x640")
        window.minsize(600, 460)
        window.transient(self.root)

        shell = ttk.Frame(window, padding=16)
        shell.pack(fill=tk.BOTH, expand=True)
        ttk.Label(shell, text="使用说明", style="Title.TLabel").pack(anchor=tk.W, pady=(0, 10))

        content = ttk.Frame(shell)
        content.pack(fill=tk.BOTH, expand=True)
        text = tk.Text(
            content,
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 10),
            padx=14,
            pady=12,
            spacing1=2,
            spacing3=4,
            state=tk.NORMAL,
        )
        scrollbar = ttk.Scrollbar(content, orient=tk.VERTICAL, command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text.insert("1.0", HELP_TEXT)
        text.configure(state=tk.DISABLED)

        buttons = ttk.Frame(shell)
        buttons.pack(fill=tk.X, pady=(12, 0))
        ttk.Label(buttons, text="提示：在主窗口按 F1 可随时打开本说明。", style="Hint.TLabel").pack(side=tk.LEFT)
        ttk.Button(buttons, text="关闭", command=window.destroy).pack(side=tk.RIGHT)

        window.bind("<Escape>", lambda _event: window.destroy())
        window.after_idle(lambda: text.yview_moveto(0.0))

    def show_about(self) -> None:
        messagebox.showinfo("关于本工具", ABOUT_TEXT, parent=self.root)

    def choose_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.folder.get() or str(Path.cwd()))
        if chosen:
            self.folder.set(chosen)
            self.refresh_files()

    def refresh_files(self, silent: bool = False) -> None:
        try:
            self.documents = discover_documents(Path(self.folder.get()).expanduser())
        except MergeError as exc:
            self.documents = []
            if not silent:
                messagebox.showerror("无法读取文件夹", str(exc))

        self.file_list.delete(0, tk.END)
        for document in self.documents:
            size_kb = document.path.stat().st_size / 1024
            self.file_list.insert(tk.END, f"{document.path.name:<12} {size_kb:>8.1f} KB")
        if self.documents:
            self.select_all()
        else:
            self.status.set("未发现名称为纯数字的 Markdown 文件")

    def selected_documents(self) -> list[SourceDocument]:
        return [self.documents[index] for index in self.file_list.curselection()]

    def select_all(self) -> None:
        self.file_list.selection_set(0, tk.END)
        self.update_status()

    def clear_selection(self) -> None:
        self.file_list.selection_clear(0, tk.END)
        self.update_status()

    def invert_selection(self) -> None:
        selected = set(self.file_list.curselection())
        self.file_list.selection_clear(0, tk.END)
        for index in range(len(self.documents)):
            if index not in selected:
                self.file_list.selection_set(index)
        self.update_status()

    def update_status(self) -> None:
        selected = self.selected_documents()
        if not selected:
            self.status.set(f"共发现 {len(self.documents)} 个文件，当前未选择")
            return
        self.status.set(f"已选择 {len(selected)}/{len(self.documents)} 个文件，将生成 {build_output_name(selected)}")

    def _build_result(self) -> tuple[str, list[str]]:
        selected = self.selected_documents()
        return merge_documents(selected, self.markers.get(), self.missing_policy.get())

    def generate_preview(self) -> None:
        try:
            content, warnings = self._build_result()
        except MergeError as exc:
            messagebox.showwarning("无法生成预览", str(exc))
            return
        self.preview_content = content
        self.preview.configure(state=tk.NORMAL)
        self.preview.delete("1.0", tk.END)
        self.preview.insert("1.0", content)
        self.preview.configure(state=tk.DISABLED)
        self.status.set(f"预览已生成，共 {len(content.splitlines())} 行" + (f"；{len(warnings)} 个提示" if warnings else ""))
        if warnings:
            messagebox.showwarning("整理提示", "\n".join(warnings))

    def save_result(self) -> None:
        try:
            content, warnings = self._build_result()
            selected = self.selected_documents()
            output_name = build_output_name(selected)
        except MergeError as exc:
            messagebox.showwarning("无法生成文件", str(exc))
            return

        destination = filedialog.asksaveasfilename(
            title="保存整理后的 Markdown",
            initialdir=self.folder.get(),
            initialfile=output_name,
            defaultextension=".md",
            filetypes=[("Markdown 文件", "*.md"), ("所有文件", "*.*")],
        )
        if not destination:
            return

        output_path = Path(destination)
        try:
            if output_path.name == output_name:
                write_merged_file(output_path.parent, selected, content, overwrite=True)
            else:
                output_path.write_text(content, encoding="utf-8", newline="\n")
        except (MergeError, OSError) as exc:
            messagebox.showerror("保存失败", str(exc))
            return

        self.preview_content = content
        details = f"已生成：\n{output_path}"
        if warnings:
            details += "\n\n提示：\n" + "\n".join(warnings)
        if messagebox.askyesno("生成完成", details + "\n\n是否打开输出文件夹？"):
            self.open_folder(output_path.parent)
        self.status.set(f"生成完成：{output_path.name}")

    @staticmethod
    def open_folder(folder: Path) -> None:
        if sys.platform == "win32":
            subprocess.Popen(["explorer", str(folder)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(folder)])
        else:
            subprocess.Popen(["xdg-open", str(folder)])


def main() -> None:
    root = tk.Tk()
    MarkdownMergerApp(root)
    root.mainloop()