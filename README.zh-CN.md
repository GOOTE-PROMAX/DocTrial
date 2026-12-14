# DocTrial

[English](README.md)

给 Markdown 里的命令和 Python 示例加上自动化测试。命令执行失败或输出与文档不一致时，DocTrial 会报告文件名、行号和差异。

## 安装和试用

适用于 macOS 和 Linux，需要 Python 3.9 或更高版本。Python 3.9 和 3.10 安装时会自动引入 tomli 解析配置。

```sh
git clone https://github.com/GOOTE-PROMAX/DocTrial.git
cd DocTrial
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
doctrial check README.md README.zh-CN.md
doctrial check README.md README.zh-CN.md --run
```

第一条检查命令只列出示例。确认内容可信后，再加上 `--run` 执行。想看输出差异，可以运行 `doctrial check examples/stale.md --run`，把示例里的预期值从 3 改成 2 后再试一次。

## 编写示例

在代码块的语言名后加上 `doctrial`，紧接着用可选的 `text expect` 代码块写出预期标准输出。[查看原始 Markdown](https://github.com/GOOTE-PROMAX/DocTrial/blob/main/README.zh-CN.md?plain=1)。

```python doctrial
print("你好，DocTrial")
```

```text expect
你好，DocTrial
```

支持 python、sh 和 bash。默认每段示例在独立临时目录中运行，准备工作需要写在同一个代码块里。默认每段限时 10 秒，可用 `--timeout 30` 调整。输出比较忽略末尾的一个换行符，其他空白需要一致。

**只执行可信文档。** 临时目录无法隔离系统权限，示例仍可读取环境变量、访问网络和修改外部文件。扫描器逐行识别顶层围栏，HTML 注释无法禁止执行。展示示例源码时请使用更长的外围栏。

退出码 0 表示成功，1 表示示例失败，2 表示输入错误或未找到任何示例。开发时运行 `python3 -m unittest discover -v`。

## 批量检查与修复

在项目根目录运行以下命令。省略路径时默认递归扫描当前目录的 .md 和 .markdown 文件。

```sh
doctrial scan .
doctrial check . --run --report results.html
doctrial fix docs/ --preview
doctrial fix docs/ --apply
doctrial check docs/ --run
```

- 扫描结果中的 CANDIDATE 表示未标记的候选示例。只有 LIST 标出的示例会参与执行。
- HTML 报告可以离线查看耗时、筛选失败项和对比输出。请选择新文件名。
- 两种修复模式都会运行命令，请只用于可信文档。预览发现差异时退出码为 1。应用时重新执行命令，只改已有的预期输出块。命令失败或超时时取消写入。提交前请复查差异，防止把错误结果或隐私信息写进文档。
- 在同一文档的多个代码块开头写上 `sh doctrial session=demo` 或 `python doctrial session=demo`，就能跨语言共享临时文件。每段都从会话根目录开始，变量和 cd 状态不会保留。可参考[英文示例](README.md#share-files-across-blocks)。

当前目录可选配 `doctrial.toml`，命令行超时参数优先。

```toml
timeout = 15
exclude = ["vendor", "docs/archive/*"]
```

也可在当前目录的 .doctrialignore 中每行写一个通配模式，用 # 开头写注释。带斜杠的模式匹配相对路径，其余匹配名称。递归扫描会跳过符号链接、.git、.venv、node_modules 和 __pycache__。直接指定文件时不套用排除规则。
