# ysu-ppt · 工科汇报助手

把课程设计、文献汇报或答辩材料整理成可编辑的中文 PowerPoint。每页配一句能直接讲出口的话，出处另存入备注。调换页序后，可以从最终的 PPTX 重新导出讲稿。

![桌面分层架案例的四张实际导出页面，依次展示主图、双方案对比、装配顺序和偏差分析](examples/preview.png)

## 一个尺寸问题，两种讲法

假设收纳盒宽 280 mm，支板之间净宽 310 mm。盒子居中时，单侧间隙是 **15 mm**。如果两块支板各向内偏 2 mm，盒子再宽 2 mm，单侧间隙就只剩 **12 mm**。这时把盒子向右挪 3 mm，右侧只剩 **9 mm**，低于设定的 10 mm 目标。

| 想讲清的问题 | 看哪个示例 |
| --- | --- |
| 为什么选择这个支板位置？ | [课程设计 · 9 页](examples/course/outline.json)，看两种方案的正视图、尺寸表和计算页 |
| 尺寸偏差会改变结论吗？ | [项目答辩 · 9 页](examples/defense/outline.json)，看结构演进、偏差叠加和验证计划 |

两个案例合计覆盖 [16 种版式](references/layouts.md)。全部尺寸、任务和分工均为虚构教学设定，图示可用 [Python 标准库脚本](examples/generate_diagrams.py) 重新生成。

## 在 Codex 中使用

下载仓库或用 Git 克隆，将包含 `SKILL.md` 的完整文件夹放进个人 Skills 目录，目录名保留为 `ysu-ppt`。如果已经有同名定制版，请将两份分开放置，保留原件。重新打开会话后，可以这样提问。

> 用 $ysu-ppt 把这份报告整理成 5 分钟答辩。先列出各页要回答的问题，再挑图、排版。区分实测、计算和待验证项。每页写一句口语讲稿，保留图表出处，导出可编辑 PPTX 和讲稿。

> 用 $ysu-ppt 检查我调整过页序的 PPTX。找出缺失或重复的讲稿，再按新顺序导出 Markdown。原文件保持不动。

## 在本机试跑

在仓库根目录执行命令。下面以 Windows 和 Python 3.10+ 为例。

**已有 PPTX，只想检查或导讲稿**，这一步只用 Python 标准库。

```powershell
py -3 -X utf8 scripts/check_deck.py talk.pptx --script notes.md
```

**从提纲生成新文稿**，需要兼容的 Codex 本地演示运行库、`@oai/artifact-tool`、`lxml` 和版式检查工具。仓库不包含这些依赖。先检查环境，再生成示例。

```powershell
py -3 -X utf8 scripts/make.py --doctor
py -3 -X utf8 scripts/make.py examples/course/outline.json output/course.pptx --script output/course.md --strict
py -3 -X utf8 scripts/make.py examples/defense/outline.json output/defense.pptx --template output/blank.potx --strict
```

可在 PowerPoint 里修改标题、正文和表格，或基于空白母版添加新页。公式以可编辑文本呈现，数值需要自行复算。若已安装 Windows 桌面版 PowerPoint，还可以批量导出页面预览、检查文字边界。

[运行环境与排错](references/build.md) · [提纲字段与版式](references/layouts.md) · [Skill 工作步骤](SKILL.md)

## 分享前再看一遍

- 生成器读取 JSON 提纲和本地 PNG、JPEG。把自己的提纲与图片放在仓库外的项目目录中，保留原始材料。
- 静态检查能提示缺失备注、重复讲稿、章节和部分越界问题。正式汇报前仍需核对数字和出处，并逐页检查渲染效果。
- 导稿包含隐藏页。公开分享前请复查备注、来源、图片元数据和可恢复的裁剪区域，确认材料可以公开。
