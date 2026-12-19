"""Build editable local PowerPoint files from a checked ysu-ppt JSON outline."""
import argparse
import json
import os
from pathlib import Path
import shutil
import re
import subprocess
import sys
import tempfile
sys.dont_write_bytecode = True
from check_deck import audit

HERE = Path(__file__).resolve().parent

def runtime():
    home = Path.home()
    root = Path(os.environ.get("YSU_RUNTIME", home/".cache/codex-runtimes/codex-primary-runtime/dependencies"))
    plugins = Path(os.environ.get("CODEX_HOME", home/".codex"))/"plugins/cache/openai-primary-runtime/presentations"
    def version(p):
        return tuple(int(n) for n in re.findall(r"\d+", p.parents[2].name))
    candidates = sorted(plugins.glob("*/skills/presentations/container_tools"),key=version,reverse=True)
    configured = os.environ.get("YSU_HELPERS")
    required = ("native_layout_slots.mjs","artifact_tool_utils.mjs",
                "inspect_presentation_package_integrity.py","inspect_presentation_layout_geometry.py")
    if configured:
        candidates=[Path(configured)]
    helpers=next((d for d in candidates if all((d/f).is_file() for f in required)),None)
    node = root/"node/bin/node.exe"
    python = root/"python/python.exe"
    modules = root/"node/node_modules"
    missing=[str(f.name) for f in (node,python,modules/"@oai/artifact-tool/package.json") if not f.is_file()]
    if missing:
        raise ValueError("请核对 YSU_RUNTIME 目录，缺少 "+", ".join(missing))
    if not helpers:
        raise ValueError("请用 YSU_HELPERS 指定含版式和校验脚本的 container_tools 目录。独立导稿可用 check_deck.py。")
    probe=subprocess.run([str(python),"-I","-B","-c","import lxml.etree"],capture_output=True)
    if probe.returncode:
        raise ValueError("演示运行库的 Python 无法导入 lxml.etree，请检查 YSU_RUNTIME。")
    env=dict(os.environ, RUNTIME_PYTHON=str(python), RUNTIME_NODE_MODULES=str(modules),
             YSU_HELPERS=str(helpers), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    return node,env

def run(args,env):
    p=subprocess.run([str(a) for a in args],env=env,stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
    if p.returncode:
        messages=[s[:750] for s in p.stdout.splitlines() if s.strip() and not s.startswith("Inspect result written to file:")]
        raise ValueError("\n".join(messages[-30:]) or f"生成工具退出，返回码 {p.returncode}")

def publish(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    with src.open("rb") as f, dst.open("xb") as out:
        shutil.copyfileobj(f,out)
    print("已写入",dst)

def main():
    parser=argparse.ArgumentParser(description="工科汇报，提纲转可编辑 PPTX 并核对备注。已有输出不会被覆盖。")
    parser.add_argument("--doctor",action="store_true",help="只检查本地演示运行库与依赖")
    parser.add_argument("outline",type=Path,nargs="?",help="UTF-8 JSON 提纲")
    parser.add_argument("pptx",type=Path,nargs="?",help="目标 .pptx")
    parser.add_argument("--script",type=Path,help="另存逐页讲稿 .md")
    parser.add_argument("--template",type=Path,help="同步生成无示例数据的空白 .potx，需要第一页为 cover")
    parser.add_argument("--strict",action="store_true",help="讲稿或章节有警告时停止导出")
    args=parser.parse_args()
    try:
        if args.doctor:
            node,env=runtime()
            run([node,"--check",HERE/"build.mjs"],env)
            run([node,"--check",HERE/"defense.mjs"],env)
            print("找到演示运行库、lxml 和版式工具，脚本语法检查通过。请生成示例验证兼容性。")
            return 0
        if not args.outline or not args.pptx:
            parser.error("需要输入提纲和输出文件名")
        for f,ext in [(args.pptx,".pptx"),(args.script,".md"),(args.template,".potx")]:
            if not f:continue
            if f.suffix.lower()!=ext:raise ValueError("请使用 "+ext+" 后缀")
            if f.exists():raise ValueError("文件已存在，请指定新文件名 "+str(f))
        outline=args.outline.resolve(strict=True)
        cfg=json.loads(outline.read_text(encoding="utf-8-sig"))
        if not isinstance(cfg,dict) or not isinstance(cfg.get("slides"),list) or not cfg["slides"]:
            raise ValueError("提纲必须包含非空 slides 数组")
        if args.template and cfg["slides"][0].get("kind")!="cover":raise ValueError("输出 POTX 需要 cover 封面")
        node,env=runtime()
        with tempfile.TemporaryDirectory(prefix="ysu-ppt-") as w:
            work=Path(w)
            run([node,"--check",HERE/"defense.mjs"],env)
            run([node,"--check",HERE/"build.mjs"],env)
            run([node,HERE/"build.mjs",outline,work],env)
            deck=work/"out/ysu.pptx"
            pages,warnings=audit(deck)
            if len(pages)!=len(cfg["slides"]):raise ValueError("实际页数与提纲不符")
            for i,((_,section,cue),slide) in enumerate(zip(pages,cfg["slides"]),1):
                if slide.get("section") and slide["section"]!=section:
                    raise ValueError(f"第 {i} 页章节号与提纲不符")
                if " ".join(slide["note"].split())!=" ".join(cue.split()):
                    raise ValueError(f"第 {i} 页讲稿与提纲不符")
            print(f"{len(pages)} 页已核对，{len(warnings)} 条静态检查提示。")
            for message in warnings:print(message)
            if args.strict and warnings:return 1
            if args.script:
                md=work/"speech.md"
                with md.open("x",encoding="utf-8") as f:
                    f.write("# "+str(cfg.get("title") or args.pptx.stem)+"　逐页讲稿\n\n")
                    for i,(title,section,cue) in enumerate(pages,1):
                        label="　".join(t for t in [f"第 {i} 页",section,title] if t)
                        f.write(f"## {label}\n\n{cue}\n\n")
            publish(deck,args.pptx)
            if args.script:publish(md,args.script)
            if args.template:publish(work/"draft/blank.potx",args.template)
        return 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as e:
        print("未完成导出，"+str(e),file=sys.stderr)
        return 2
if __name__=="__main__":sys.exit(main())
