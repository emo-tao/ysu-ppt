# 版式与提纲字段

提纲为 UTF-8 JSON 对象。`slides` 是按放映顺序排列的非空数组。`title` 是文稿标题，`chapters` 是按章节顺序排列的章名数组。可选的 `course`、`subtitle`、`byline`、`team`、`date` 用于封面等页面。文字字段使用非空字符串，可选字段不用时直接省略。

## 每页都要写什么

- `kind` 指定下表中的版式，`note` 是写入原生备注的一句口语讲稿。可选的 `sources` 是备注中的来源字符串数组，一项对应一条出处。
- 04 至 08、10 至 16 为正文页，均需 `title` 和字符串 `section`。编号可写成 `"1"`、`"1.2"` 或 `"1.2.3"`，每段一至两位数字，首段从 1 起对应 `chapters` 中的章名。可用 `source` 在页脚写简短出处或适用条件。
- 04 至 08 另需 `takeaway`，写一句图表或计算所支持的结论。10 至 16 把判断放入对应的正文、图注或指标中。

表中数量均为固定项数，除非另列范围。一个“文字对”写成 `["名称","说明"]`，一张“配图”写成含 `image` 和 `caption` 的对象。

| 编号 | 版式 | 内容与字段 |
| --- | --- | --- |
| 01 | `cover` 封面 | 默认沿用顶层标题和封面字段，可逐项覆盖 |
| 02 | `agenda` 目录 | 从 `chapters` 读取 1 至 6 个章名，`title`、`lead` 可选 |
| 03 | `section` 章节过渡 | `chapter` 为从 1 起的章序号，`items` 为小节文字数组，`focus` 可选 |
| 04 | `figure` 主图 | `image` 和 `points` 两个文字对，可加 `caption` |
| 05 | `compare` 双图比较 | `sides` 含两个对象，各有 `heading`、`image`、`text` |
| 06 | `table` 参数表 | `caption` 和 `rows`，含表头共 2 至 8 行、2 至 7 列 |
| 07 | `calculation` 计算校核 | `formula`、`result`、`explain` 和 `points` 两个文字对，结果注明单位 |
| 08 | `steps` 步骤或总结 | `points` 三个文字对，依次写操作与依据 |
| 09 | `closing` 结束页 | 建议单独写 `title`，省略时沿用文稿标题 |
| 10 | `profile` 概况 | `image`、`alt`、`insight`，`facts` 四个文字对，`metrics` 三个文字对，`rows` 含表头共 2 至 6 行、2 至 4 列 |
| 11 | `record` 分类记录 | `groups` 三个文字对，`figures` 两张配图 |
| 12 | `project` 概览 | `summary` 三条短句，`figures` 三张配图，可用 `labels` 自定三个栏目名 |
| 13 | `sequence` 过程演进 | `figures` 六张配图，每张另需 `heading`，`insight` 说明前后变化 |
| 14 | `results` 结果 | 在 12 的字段上增加 `metrics`，含两个对象，每个写 `label`、`value` 和交代比较基准的 `detail` |
| 15 | `showcase` 三栏展示 | `experiences` 含三个对象，各有 `heading`、`image`、`role`、`action`、`outcome` |
| 16 | `roadmap` 阶段计划 | `basis` 说明现有基础，`basisTitle` 可选，`stages` 含三个对象，各有 `heading`、`goal`、`output` |

## 图、表和强调

- 图片用本地 PNG 或 JPEG，路径相对提纲文件填写。`figure` 可用 `trim` 的 `top`、`bottom` 指定上下裁切比例，两者非负且合计小于 1。保留能解释结果的坐标和标注。
- `rows` 是每行等长的二维数组。可选的 `widths` 为逐列宽度权重，均为正数。`numeric` 为右对齐的列号数组，首列为 0。计算页按文本显示公式，需独立复算后再填入结果。
- 正文可用 `emphasis` 标出 1 至 3 个不重复的单行短语。短语需逐字匹配支持强调的正文，如 `takeaway`、`insight`、`summary` 或 `points` 中的说明。标题、表格和讲稿不参与匹配。

## 仅含两页的示范提纲

以下数值为演示而设。基准为 40 秒，减少 10 秒，相对降幅为 25%。示范只说明计算口径。

```json
{
  "title": "怎样读懂相对降幅",
  "chapters": ["比较基准"],
  "slides": [
    {
      "kind": "cover",
      "note": "我们用两次假设的计时结果来说明分母为什么重要。"
    },
    {
      "kind": "calculation",
      "section": "1.1",
      "title": "从 40 秒到 30 秒，降幅如何计算",
      "formula": "(40 − 30) ÷ 40",
      "result": "25%",
      "explain": "分母取原始用时 40 秒。",
      "points": [["绝对变化", "用时减少 10 秒。"], ["适用条件", "两次计时的起点和终点定义一致。"]],
      "takeaway": "以原始用时为基准，相对降幅为 25%。",
      "source": "假设数据，仅供演示",
      "note": "把节省的十秒除以原来的四十秒，就得到百分之二十五的降幅。"
    }
  ]
}
```
