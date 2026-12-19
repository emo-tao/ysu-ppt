# 从提纲生成文稿与讲稿

以下命令在包含 `SKILL.md` 的目录中执行。`python` 应指向 Python 3.10 或更新版本。每次生成请使用新文件名，预览请使用新目录。

## 生成 PPTX

生成器默认查找 Windows 上的 Codex 本地演示运行库。自动查找失败时，可在当前终端设置两个环境变量。

| 变量 | 指向的目录 |
| --- | --- |
| `YSU_RUNTIME` | 本地运行库的 `dependencies` 目录，其下有 `node/bin/node.exe`、`node/node_modules` 和 `python/python.exe` |
| `YSU_HELPERS` | 演示工具的 `container_tools` 目录，应包含 `artifact_tool_utils.mjs`、`native_layout_slots.mjs`、`inspect_presentation_package_integrity.py` 和 `inspect_presentation_layout_geometry.py` |

先运行 `python scripts/make.py --doctor` 检查本地依赖和脚本语法。演示运行库需要包含 `@oai/artifact-tool` 和能导入 `lxml.etree` 的 Python 环境。这些依赖由本机提供。第一条命令同时生成带备注的 PPTX 和独立讲稿，第二条命令使用答辩版式。

```powershell
python scripts/make.py examples/course/outline.json output/course.pptx --script output/course.md --strict
python scripts/make.py examples/defense/outline.json output/defense.pptx --strict
```

实际制作时将整个 `examples` 目录复制到工作目录，在副本中替换内容和素材。图片使用本地相对路径，可放在提纲所在目录、其子目录或相邻的 `../diagrams/` 目录。按[字段说明](layouts.md)检查数组长度和章节号。脚本会对照提纲核对页数、指定的小节号和逐页讲稿。`--strict` 遇到静态检查警告会停止本次生成。

## 重建空白模板

公开包不含预制 POTX。第一张为 `cover` 时，可在生成 PPTX 的同时输出空白模板。

```powershell
python scripts/make.py examples/course/outline.json output/template-source.pptx --template output/blank.potx --strict
```

在 PowerPoint 中基于模板新建文稿，通过“新建幻灯片”选择版式。模板保留空白封面和版式，示例讲稿不会带入。新文稿完成后单独检查。

## 检查与导稿

独立检查器只需 Python 3.10+ 标准库。可直接读取已有 PPTX，不依赖演示运行库或 PowerPoint。

```powershell
python scripts/check_deck.py output/course.pptx --strict
python scripts/check_deck.py output/course.pptx --script output/review.md
```

- 按文稿顺序检查页面和备注关联、章节编号、重复或缺失的讲稿、遗留占位文字和部分对象越界问题。其他模板的章节号可能需要人工辨认。
- 导稿按页序包含隐藏页，取备注正文，把识别出的来源区排除在口播之外。已有讲稿文件会保留。页序变动后请另存一份新讲稿。
- 正常完成返回 `0`。启用 `--strict` 且有警告时返回 `1`。输入、解析或写入失败时查看返回码 `2` 的错误信息。
- 静态检查无法判断计算是否正确，也无法覆盖所有文字溢出、遮挡和图片裁切情况。

## 可选的逐页预览

已安装 Windows 桌面版 PowerPoint 时，可在 PowerShell 中只读打开文稿并导出各页预览。

```powershell
./scripts/preview.ps1 -Deck output/course.pptx -OutputFolder output/course-preview -Strict
```

脚本会检查文本框和表格单元格的文字边界。请逐页查看导出的预览，特别留意长标题、小字号图例、公式上下标和表格换行。无法渲染时，在交付说明中标注尚未做视觉检查。
