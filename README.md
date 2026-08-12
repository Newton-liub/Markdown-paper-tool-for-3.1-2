# Markdown 论文集整理工具

一个面向 Windows 的本地桌面工具，用于整理一批由 AI 生成的 Markdown 论文集文件，例如 `001.md`、`002.md`、`003.md`。

工具会根据用户选择批量合并文件，删除目标综合分析章节之前的分析矩阵等中间产物，并统一不同 AI 输出中的 Markdown 标题层级。

> 当前版本：`1.1.0`
>
> 技术栈：Python 标准库、Tkinter、PyInstaller
>
> 数据处理方式：完全本地处理，不上传原始文档

## 一、最终用户使用方式

### 1. 直接运行 EXE

已打包的程序位于：

```text
dist/Markdown论文集整理工具.exe
```

将这个 EXE 复制到 Windows 电脑后即可直接双击运行，不需要安装 Python，也不需要安装第三方依赖。

如果 Windows Defender 显示“未知发布者”，这是因为程序没有购买代码签名证书。确认文件来源可信后，可以点击“更多信息”→“仍要运行”。

### 2. 使用启动脚本

如果当前电脑已安装 Python 3.10 或更高版本，也可以双击：

```text
启动工具.bat
```

或者在项目根目录执行：

```bash
python main.py
```

## 二、完整操作步骤

1. 将需要整理的 Markdown 文件放入同一个文件夹。
2. 文件名建议使用纯数字编号，例如 `001.md`、`002.md`、`011.md`。
3. 启动工具后，点击“浏览…”选择该文件夹。
4. 工具会自动扫描 `.md` 文件，并按数字编号从小到大排列。
5. 在左侧“文件选择”列表中选择要合并的文件。
   - 使用 `Ctrl` 键可以逐个多选或取消选择。
   - 使用 `Shift` 键可以连续选择一段文件。
   - 可以点击“全选”“取消全选”或“反选”。
6. 检查“目标章节关键词”。默认匹配顺序为：
   - `全局综合分析`
   - `综合分析报告`
   - `研究趋势总结`
7. 选择找不到目标章节时的处理方式：
   - **跳过并提示（推荐）**：跳过无法识别的文件，避免把错误内容写入结果。
   - **保留全文并提示**：保留该文件全部内容，同时统一标题层级。
8. 点击“预览整理结果”，检查右侧预览。
9. 确认无误后点击“生成 Markdown”，选择保存位置。
10. 需要查看详细帮助时，点击窗口顶部的“帮助”菜单，或按 `F1`。

## 三、整理和输出规则

### 文件识别

- 只加载名称为纯数字的 Markdown 文件，例如 `001.md`、`12.md`。
- 文件按数值排序，而不是按字符串排序，因此 `2.md` 会排在 `10.md` 前面。
- `README.md`、`总计1-5.md` 等文件不会自动加载。
- 原始文件只读，不会被修改。

### 章节截取

工具从每个文件中寻找目标综合分析章节，并删除该章节之前的内容。默认优先级为：

```text
全局综合分析 → 综合分析报告 → 研究趋势总结
```

匹配只对 Markdown 标题或独立的加粗标题生效，不会因为正文、表格或代码块中偶然出现关键词而提前截断。

如果 AI 使用了其他章节名称，可以在界面输入框中添加关键词。关键词支持中文逗号、英文逗号、中文分号、英文分号或换行分隔，例如：

```text
全局综合分析，综合分析报告，研究趋势总结，最终综合结论
```

### 标题层级

每个论文集会使用一个一级标题作为边界，例如：

```markdown
# 001

## 二、全局综合分析

### 1. 研究趋势总结

#### 1.1 研究方向
```

具体规则如下：

- 每个源文件增加一级标题，例如 `# 001`。
- 被识别的目标章节统一调整为二级标题。
- 目标章节下面的标题依次向下调整一级。
- 标题等级最多保留到六级。
- 代码围栏中的内容不会被重新处理。
- 不同论文集之间使用 `---` 分隔。

### 输出文件名

- 连续选择 `001` 至 `005`：`总计1-5.md`
- 单独选择 `003`：`总计3.md`
- 非连续选择 `001`、`003`、`005`：`总计1-3-5.md`

## 四、项目结构

```text
.
├─ markdown_merger/
│  ├─ __init__.py       # 核心模块导出
│  ├─ core.py           # 文件发现、章节识别、标题归一化、合并和写入
│  └─ gui.py            # Tkinter 可视化界面
├─ tests/
│  └─ test_core.py      # 核心功能自动化测试
├─ test/                # 示例 Markdown 输入文件
├─ main.py              # 程序入口
├─ 启动工具.bat          # Windows 启动脚本
├─ pyproject.toml       # 项目元数据和 Python 版本要求
├─ .gitignore           # Git 忽略规则
└─ README.md            # 项目说明
```

`build/`、`dist/` 和 PyInstaller 生成的本地构建文件不属于源代码，默认不会提交到 Git。

## 五、开发环境

### 环境要求

- Windows 10 或更高版本
- Python 3.10 或更高版本
- Git（如果需要进行版本管理）

项目只使用 Python 标准库，运行工具不需要执行 `pip install`。

### 运行测试

在项目根目录执行：

```bash
python -m unittest discover -s tests -v
```

### 本地启动界面

```bash
python main.py
```

### 编译检查

```bash
python -m compileall -q main.py markdown_merger tests
```

## 六、打包 EXE

先确认已经安装 PyInstaller：

```bash
python -m pip install pyinstaller
```

然后在项目根目录执行单文件、无控制台窗口打包：

```bash
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "Markdown论文集整理工具" main.py
```

打包完成后，文件位于：

```text
dist/Markdown论文集整理工具.exe
```

打包前建议先运行单元测试。打包后建议手动启动 EXE，检查主窗口、帮助菜单、文件扫描、预览和保存功能。

## 七、Git 使用说明

### 初始化本地仓库

如果项目目录还没有 Git 仓库，可以在项目根目录执行：

```bash
git init
git add .
git status
git commit -m "初始化 Markdown 论文集整理工具"
```

首次提交前务必检查：

```bash
git status --short
git diff --cached --stat
git diff --cached
```

当前目录是否已经连接远程仓库，可以使用：

```bash
git remote -v
```

如果没有输出，说明尚未配置远程仓库。配置远程仓库示例：

```bash
git remote add origin <远程仓库地址>
git branch -M main
git push -u origin main
```

请将 `<远程仓库地址>` 替换为实际地址，不要把带有密码、访问令牌或私有凭据的地址写入脚本或文档。

### 推荐的日常流程

```bash
git status
git pull --ff-only
git checkout -b feat/your-change

# 修改代码后
git diff
python -m unittest discover -s tests -v
git add <需要提交的文件>
git diff --cached
git commit -m "描述本次变更"
git push -u origin feat/your-change
```

提交前应重点检查：

- 没有把 `.env`、密钥、令牌、个人配置等敏感信息加入暂存区。
- 没有把 `build/`、`dist/`、`__pycache__/` 等构建产物加入提交。
- 没有把包含个人信息或未授权内容的 Markdown 文档加入公开仓库。
- 测试通过，且 README 与实际功能一致。

### 提交信息建议

提交信息应简短说明变更目的，例如：

```text
feat: add help menu to desktop app
fix: normalize bold section headings
build: package Windows executable
```

## 八、敏感信息和 `.gitignore`

根目录 `.gitignore` 已默认屏蔽以下内容：

- Python 缓存、虚拟环境和测试缓存。
- PyInstaller 的 `build/`、`dist/` 和日志文件。
- VS Code、PyCharm、Serena 等本地工具配置。
- `.env`、证书、私钥、凭据 JSON、密码、Token 和 API Key 等文件。
- `input/`、`output/`、`private/`、`local-data/` 等本地数据目录。
- `总计*.md` 等本地生成的合并文档。

`.gitignore` 只能阻止尚未被 Git 跟踪的文件进入后续提交，不能清除已经提交过的敏感信息。如果敏感文件已经提交：

1. 立即撤销或更换其中的密码、Token、API Key 和证书。
2. 从当前版本移除文件：

```bash
git rm --cached <敏感文件路径>
git commit -m "chore: remove local sensitive file"
```

3. 如果敏感信息已经存在于历史提交中，应使用经过确认的历史清理方案，并通知所有仓库协作者重新同步。不要只依赖 `.gitignore`。

公开仓库中只应提交脱敏后的示例数据。`test/` 目录中的 Markdown 文件如果包含真实论文、个人信息、内部提示词或未授权资料，请在提交前移除、替换或改为脱敏样例。

## 九、许可证与数据责任

当前项目未指定开源许可证。若要公开发布，请先补充合适的 LICENSE，并确认示例 Markdown、论文内容和生成结果具有公开或再分发权限。工具本身只负责本地文本整理，使用者需要自行对输入文档的版权、隐私和保密责任负责。