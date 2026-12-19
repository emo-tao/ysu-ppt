#!/usr/bin/env python3
"""静态检查工科汇报模板，按文稿页序导出讲稿（含隐藏页）。Python 3.10+，无需 Office。"""
import argparse
import posixpath as posix
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

PLACEHOLDER = re.compile(
    r"单击此处(?:添加|编辑)|点击此处(?:添加|编辑)|Click to (?:add|edit)|"
    r"\{\{.+?\}\}|\$\{.+?\}|(?:\[|【|<)(?:待|请填|姓名|标题|课题|汇报人|日期|示例|插入|图题).*?(?:\]|】|>)|"
    r"待补充|待填写|待替换|待核实|待确认|在此输入|\b(?:TODO|TBD|FIXME|Lorem ipsum)\b", re.I)
SECTION = re.compile(r"\d{1,3}(?:\.\d{1,3}){0,2}")
CHAPTER = re.compile(r"^第\s*([一二三四五六七八九十零〇两\d]+)\s*章|^PART\s*(\d+)\b", re.I)


def strings(element):
    """按段落切分，保留同一行中不同格式的文字。"""
    for paragraph in element.findall(".//{*}p"):
        text = "".join("\n" if e.tag.endswith("}br") else e.text or ""
                       for e in paragraph.iter() if e.tag.endswith(("}t", "}br")))
        for line in text.splitlines():
            if line.strip():
                yield line.strip()


def speaker_cue(notes):
    lines = []
    for shape in notes.findall(".//{*}sp"):
        ph = shape.find(".//{*}ph")
        if ph is None or ph.get("type") != "body":
            continue
        for line in strings(shape):
            line = re.sub(r"^(?:[•●#*]+\s*|-\s+)+", "", line).rstrip("*")
            if re.match(r"^(?:sources?|references?|资料来源|来源|参考资料|参考文献|出处)\s*(?:$|[：:])", line, re.I):
                return " ".join(lines)
            line = re.sub(r"^(?:speaker notes?|notes?|备注|讲稿|讲解|口播)(?:$|[：:]\s*)", "", line, flags=re.I)
            if line:
                lines.append(line)
    return " ".join(lines)


def number(text):
    if text.isdigit():
        return int(text)
    digits = "零一二三四五六七八九"
    text = text.replace("两", "二").replace("〇", "零")
    a, ten, b = text.partition("十")
    if ten:
        return digits.find(a or "一") * 10 + digits.find(b or "零")
    return digits.find(text)


def box(shape):
    xf = shape.find("./{*}spPr/{*}xfrm")
    if xf is None:
        xf = shape.find("./{*}xfrm")
    if xf is not None and xf.get("rot", "0") == "0":
        off, ext = xf.find("{*}off"), xf.find("{*}ext")
        if off is not None and ext is not None:
            return tuple(int(x) for x in (off.get("x"), off.get("y"), ext.get("cx"), ext.get("cy")))


def role(shape):
    meta = shape.find(".//{*}cNvPr")
    return meta.get("name", "").strip().lower() if meta is not None else ""


def check_shapes(slide, layout, width, height, warn):
    """仅检查顶层轴对齐对象的边界，组内对象使用局部坐标。"""
    inherited = {}
    if layout is not None:
        for shape in layout.findall("./{*}cSld/{*}spTree/{*}sp"):
            ph = shape.find(".//{*}ph")
            if ph is not None:
                inherited[ph.get("idx", "0")] = shape
    expected = any(role(s) == "sectionid" for s in inherited.values())
    seen, full_pic, content = False, False, False
    section = title = fallback = ""
    chapter, max_size = None, -1
    for el in slide.findall("./{*}cSld/{*}spTree/*"):
        tag = el.tag.split("}")[-1]
        if tag not in ("sp", "graphicFrame", "pic", "grpSp"):
            continue
        ph = el.find(".//{*}ph")
        parent = inherited.get(ph.get("idx", "0")) if ph is not None else None
        names = {role(el), role(parent) if parent is not None else ""}
        typ = ph.get("type", "") if ph is not None else ""
        text = " ".join(strings(el))
        rect = box(el) or (box(parent) if parent is not None else None)
        corner = header = False
        if rect:
            x, y, w, h = rect
            # 约 2 pt 的出血容差，避免把旧版母版的边线舍入误差算作越界。
            if min(x, y, width-x-w, height-y-h) < -25400:
                warn(f"对象越界，请复核 {role(el)} {text[:20]}")
            corner = x < width * .15 and y < height * .16 and w < width * .18
            header = y < height * .2
            if tag == "pic" and w >= .95 * width and h >= .95 * height:
                full_pic = True
        is_title = "title" in names or typ in ("title", "ctrTitle") or re.fullmatch(r"(?:title|标题) ?\d+", role(el))
        if is_title:
            if not text:
                warn("标题为空")
            title = title or text
        if PLACEHOLDER.search(text):
            warn(f"疑似遗留占位文字 {text[:45]}")
        if tag == "graphicFrame" or (len(text) >= 5 and typ not in ("sldNum", "dt", "ftr")):
            content = True
        if len(text) >= 2 and not SECTION.fullmatch(text) and typ not in ("sldNum", "dt", "ftr"):
            size = max((int(r.get("sz", 0)) for r in el.findall(".//{*}rPr")), default=0)
            if size > max_size and not text.endswith(("课汇报", "课程汇报")):
                fallback, max_size = text[:45], size
        match = CHAPTER.match(text)
        if match and (header or text.upper().startswith("PART") or any("chapter" in name for name in names)):
            chapter = number(match[1] or match[2])
        field = typ == "sldNum" or el.find(".//{*}fld[@type='slidenum']") is not None
        if "sectionid" in names or (corner and (field or SECTION.fullmatch(text))):
            seen = True
            if field:
                warn("左上角出现自动页码，请改为章节号")
            elif not SECTION.fullmatch(text):
                warn(f"左上角章节号为空或格式异常 {text[:15]}")
            elif "sectionid" in names or not section:
                section = text
    if expected and not seen:
        warn("正文缺少版式中的 SectionID 章节号")
    if full_pic and not content:
        warn("整页为图片，缺少可编辑的正文，请核实是否用了截图")
    return title or fallback, section, chapter


def audit(path):
    warnings, pages = [], []
    used_notes, used_cues, integer_headers = {}, {}, []
    previous = ()
    with zipfile.ZipFile(path) as z:
        members = set(z.namelist())

        def xml(part):
            return ET.fromstring(z.read(part))

        def links(part):
            folder, name = posix.split(part)
            rel = posix.join(folder, "_rels", name + ".rels")
            result = {}
            if rel in members:
                for link in xml(rel):
                    if link.get("TargetMode") == "External":
                        result[link.attrib["Id"]] = ("external", "")
                        continue
                    target = unquote(link.attrib["Target"].split("#")[0])
                    dst = posix.normpath(posix.join(folder, target)).lstrip("/")
                    if dst not in members:
                        raise ValueError(f"{part} 的内部关系指向缺失文件 {dst}")
                    result[link.attrib["Id"]] = (link.attrib["Type"].rsplit("/", 1)[-1], dst)
            return result

        manifest = "ppt/presentation.xml"
        presentation, ids = xml(manifest), links(manifest)
        size = presentation.find("{*}sldSz")
        if size is None:
            raise ValueError("缺少幻灯片尺寸")
        width, height = int(size.get("cx")), int(size.get("cy"))
        order = presentation.findall("./{*}sldIdLst/{*}sldId")
        if not order:
            raise ValueError("没有找到幻灯片")
        for i, item in enumerate(order, 1):
            def warn(msg):
                warnings.append(f"第 {i} 页  {msg}")

            ref = next((v for k, v in item.items() if k.endswith("}id")), None)
            if ref not in ids or ids[ref][0] != "slide":
                raise ValueError(f"第 {i} 页的幻灯片关系缺失")
            part = ids[ref][1]
            slide, refs = xml(part), links(part)
            rels = dict(refs.values())
            for obj in slide.iter():
                for key, val in obj.items():
                    if key.endswith(("/relationships}id", "/relationships}embed", "/relationships}link")) and val and val not in refs:
                        warn(f"找不到页面对象关系 {val}")
            layout = rels.get("slideLayout")
            if not layout:
                warn("缺少版式关系")
            title, section, chapter = check_shapes(slide, xml(layout) if layout else None, width, height, warn)
            if section:
                seq = tuple(map(int, section.split(".")))
                if len(seq) == 1:
                    integer_headers.append((i, seq[0]))
                if chapter and chapter != seq[0]:
                    warn(f"左上角 {section} 与章名中的第 {chapter} 章不符")
                if previous and (seq[0] < previous[0] or (len(seq) == len(previous) and seq < previous)):
                    warn(f"章节号从 {'.'.join(map(str,previous))} 回退到 {section}，请核对页序")
                previous = seq
            note, cue = rels.get("notesSlide"), ""
            if note:
                if note in used_notes:
                    warn(f"与第 {used_notes[note]} 页共用同一备注文件")
                used_notes[note] = i
                if dict(links(note).values()).get("slide") != part:
                    warn("备注回链与本页不符，可能发生讲稿错位")
                cue = speaker_cue(xml(note))
            if not cue:
                warn("缺少口语讲稿")
            else:
                if re.search(r"(?:[。！？!?]+|(?<!\d)\.(?=\s))[”’）]?\s*[^。！？!?\s]", cue):
                    warn("讲稿可能超过一句")
                if PLACEHOLDER.search(cue):
                    warn("讲稿含疑似占位文字")
                key = re.sub(r"\s+", "", cue).rstrip("。！？.!?")
                if key in used_cues:
                    warn(f"讲稿与第 {used_cues[key]} 页重复")
                used_cues.setdefault(key, i)
            pages.append((title, section, cue))
    if len(integer_headers) >= 3:
        deltas = [p - n for p, n in integer_headers]
        if len(set(deltas)) == 1:
            warnings.append("左上角数字随页码连续变化，请核对是否误用了页码")
    return pages, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path, help="要检查的 .pptx 文件")
    parser.add_argument("--script", type=Path, metavar="讲稿.md", help="将逐页讲稿写入新文件")
    parser.add_argument("--strict", action="store_true", help="有警告时返回 1")
    args = parser.parse_args()
    try:
        pages, warnings = audit(args.pptx)
        print(f"共 {len(pages)} 页，{sum(bool(row[2]) for row in pages)} 页有讲稿，{len(warnings)} 条警告。")
        for warning in warnings:
            print(warning)
        if args.strict and warnings:
            return 1
        if args.script:
            with args.script.open("x", encoding="utf-8") as f:
                f.write(f"# {args.pptx.stem} 逐页讲稿\n\n")
                for i, (title, section, cue) in enumerate(pages, 1):
                    label = "  ".join(x for x in [f"第 {i} 页", section, title] if x)
                    f.write(f"## {label}\n\n{cue or '【本页缺少讲稿】'}\n\n")
            print(f"讲稿已写入 {args.script}")
        return 0
    except FileExistsError:
        print("讲稿文件已存在，请指定新文件名。", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, zipfile.BadZipFile, RuntimeError) as exc:
        print(f"检查失败，{exc}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
