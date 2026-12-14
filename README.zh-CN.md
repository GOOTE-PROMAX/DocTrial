# DocTrial

[English](README.md)

给 Markdown 里的命令和 Python 示例加上自动化测试。命令执行失败或输出与文档不一致时，DocTrial 会报告文件名、行号和差异。

## 安装和试用

适用于 macOS 和 Linux，需要 Python 3.9 或更高版本。运行时只使用标准库。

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

支持 python、sh 和 bash。每段示例在独立临时目录中运行，准备工作需要写在同一个代码块里。默认每段限时 10 秒，可用 `--timeout 30` 调整。输出比较忽略末尾的一个换行符，其他空白需要一致。

**只执行可信文档。** 临时目录无法隔离系统权限，示例仍可读取环境变量、访问网络和修改外部文件。扫描器逐行识别顶层围栏，HTML 注释无法禁止执行。展示示例源码时请使用更长的外围栏。

退出码 0 表示成功，1 表示示例失败，2 表示输入错误或未找到任何示例。开发时运行 `python3 -m unittest discover -v`。
