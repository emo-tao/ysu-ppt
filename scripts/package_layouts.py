"""Finalize named layouts, deduplicate artwork and strip the example from POTX."""
import copy
import hashlib
import json
import posixpath as pos
import sys
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E

P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
ROOT='ppt/presentation.xml'
CT='[Content_Types].xml'
def xml(data):
    return E.fromstring(data,E.XMLParser(resolve_entities=False,no_network=True))
def put(pkg,key,root):
    pkg[key]=E.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
def relpath(p):
    return pos.join(pos.dirname(p),'_rels',pos.basename(p)+'.rels')
def links(pkg,p):
    return xml(pkg[relpath(p)])
def target(p,ref):
    return pos.normpath(pos.join(pos.dirname(p),ref.get('Target'))).lstrip('/')
def linked(pkg,p,kind):
    return {ref.get('Id'):target(p,ref) for ref in links(pkg,p) if ref.get('Type').endswith('/'+kind)}
def save(pkg,file,template=False):
    # Keep reachable Open XML parts only. A blank template has no example figures or notes.
    keep={CT};queue=[''];media={}
    while queue:
        p=queue.pop()
        if p in keep:continue
        keep.add(p);rp=relpath(p)
        if rp not in pkg:continue
        rs=links(pkg,p);keep.add(rp)
        for ref in rs:
            if ref.get('TargetMode')=='External':raise ValueError('生成结果不应有外部关系')
            dst=target(p,ref)
            if dst.startswith('ppt/media/'):
                digest=hashlib.sha256(pkg[dst]).digest()
                dst=media.setdefault(digest,dst)
                ref.set('Target','/'+dst)
            queue.append(dst)
        put(pkg,rp,rs)
    types=xml(pkg[CT])
    for child in list(types):
        part=child.get('PartName','').lstrip('/')
        if part and part not in keep:types.remove(child)
        if part==ROOT and template:
            child.set('ContentType','application/vnd.openxmlformats-officedocument.presentationml.template.main+xml')
    put(pkg,CT,types)
    # Keep exports independent of local account and workstation metadata.
    if 'docProps/core.xml' in pkg:
        core=xml(pkg['docProps/core.xml'])
        for item in list(core):
            if E.QName(item).localname in ('creator','lastModifiedBy','identifier','description','keywords','title','subject'):
                core.remove(item)
        put(pkg,'docProps/core.xml',core)
    app=xml(pkg['docProps/app.xml'])
    for item in list(app):
        if E.QName(item).localname in ('Manager','Company','HyperlinkBase','Template','TitlesOfParts','HeadingPairs'):
            app.remove(item)
    for field,folder in [('Slides','slides'),('Notes','notesSlides')]:
        node=app.find('{*}'+field)
        if node is not None:node.text=str(sum(n.startswith('ppt/'+folder+'/') and n.endswith('.xml') for n in keep))
    put(pkg,'docProps/app.xml',app)
    with ZipFile(file,'x',ZIP_DEFLATED) as z:
        for part in sorted(keep-{''}):z.writestr(part,pkg[part])

def add_object(tree,box,i):
    is_table=box.get('table',False)
    shape=E.SubElement(tree,P+'sp');nv=E.SubElement(shape,P+'nvSpPr')
    E.SubElement(nv,P+'cNvPr',id=str(201+i),name='插入表格' if is_table else '插入图片 '+str(i+1))
    E.SubElement(nv,P+'cNvSpPr')
    E.SubElement(E.SubElement(nv,P+'nvPr'),P+'ph',type='tbl' if is_table else 'pic',idx=str(100+i))
    props=E.SubElement(shape,P+'spPr')
    xf=E.SubElement(props,A+'xfrm')
    a,b,c,d=[str(round(box[v]*9525)) for v in ('left','top','width','height')]
    E.SubElement(xf,A+'off',x=a,y=b);E.SubElement(xf,A+'ext',cx=c,cy=d)
    E.SubElement(E.SubElement(props,A+'prstGeom',prst='rect'),A+'avLst')

def configure(pkg,roles):
    pres=xml(pkg[ROOT]);ms=linked(pkg,ROOT,'slideMaster')
    remove=set()
    for mid in list(pres.find(P+'sldMasterIdLst')):
        key=mid.get(R+'id');m=ms[key]
        if xml(pkg[m]).find(P+'cSld').get('name')!='Engineering Report':
            mid.getparent().remove(mid);remove.add(key)
    if len(pres.find(P+'sldMasterIdLst'))!=1:raise ValueError('未识别出工科汇报母版')
    pr=links(pkg,ROOT)
    for rel in list(pr):
        if rel.get('Id') in remove:pr.remove(rel)
    put(pkg,relpath(ROOT),pr);put(pkg,ROOT,pres)
    for key in list(pkg):
        if '/theme/theme' in key and key.endswith('.xml'):
            theme=xml(pkg[key]);theme.set('name','工科汇报')
            colors=theme.find('.//'+A+'clrScheme')
            if colors is not None:
                colors.set('name','深海蓝')
                for idx,c in enumerate(['002060','C00000','18767B','9E6520','52657C','615187'],1):
                    accent=colors.find(A+'accent'+str(idx))
                    if accent is not None:
                        accent.clear();E.SubElement(accent,A+'srgbClr',val=c)
            for group in ('majorFont','minorFont'):
                for family in ('latin','ea','font'):
                    for f in theme.findall('.//'+A+group+'/'+A+family):
                        if f.get('script') in (None,'Hans'):f.set('typeface','Microsoft YaHei')
            put(pkg,key,theme)
        if not key.startswith('ppt/slideLayouts/slideLayout') or not key.endswith('.xml'):continue
        layout=xml(pkg[key]);name=layout.find(P+'cSld').get('name')
        if name not in roles:continue
        spec=roles[name];layout.set('preserve','1');layout.set('type','title' if spec['key']=='cover' else 'cust')
        tree=layout.find('.//'+P+'spTree')
        for shape in tree.findall(P+'sp'):
            role=shape.find('.//'+P+'cNvPr').get('name')
            if role not in spec['slots']:continue
            ph=shape.find('.//'+P+'ph');ph.set('hasCustomPrompt','1')
            text=shape.find('.//'+A+'t')
            if text is not None:text.text=spec['slots'][role]['label']
        for i,box in enumerate(spec['images']):add_object(tree,box,i)
        put(pkg,key,layout)

def empty_template(pkg,dest):
    pres=xml(pkg[ROOT]);ids=pres.find(P+'sldIdLst')
    for child in list(ids)[1:]:ids.remove(child)
    rels=links(pkg,ROOT)
    for r in list(rels):
        if r.get('Type').endswith('/slide') and r.get('Id')!=ids[0].get(R+'id'):rels.remove(r)
    put(pkg,ROOT,pres);put(pkg,relpath(ROOT),rels)
    first=linked(pkg,ROOT,'slide')[ids[0].get(R+'id')]
    rels=links(pkg,first)
    for r in list(rels):
        if not r.get('Type').endswith('/slideLayout'):rels.remove(r)
    put(pkg,relpath(first),rels)
    layout=xml(pkg[next(iter(linked(pkg,first,'slideLayout').values()))])
    # Restore space for a future course title even when the source outline omitted one.
    for lp in [k for k in pkg if k.startswith('ppt/slideLayouts/slideLayout') and k.endswith('.xml')]:
        root=xml(pkg[lp])
        for sp in root.findall('.//'+P+'sp'):
            if sp.find('.//'+P+'cNvPr').get('name')=='标题引线':
                sp.find('.//'+A+'off').set('x',str(570*9525))
                sp.find('.//'+A+'ext').set('cx',str(660*9525))
        put(pkg,lp,root)
    slide=xml(pkg[first]);tree=slide.find('.//'+P+'spTree')
    for s in list(tree)[2:]:tree.remove(s)
    for s in layout.findall('.//'+P+'sp'):
        if s.find('.//'+P+'ph') is None:continue
        sp=copy.deepcopy(s);sp.find(P+'spPr').clear()
        ph=sp.find('.//'+P+'ph');ph.attrib.pop('hasCustomPrompt',None)
        body=sp.find(P+'txBody');body.clear()
        for tag in ('bodyPr','lstStyle','p'):E.SubElement(body,A+tag)
        tree.append(sp)
    put(pkg,first,slide)
    save(pkg,dest,True)

EMPHASIS_ROLES={'Insight','Basis','Takeaway','Fact3'} | {
    prefix+str(i) for prefix in ('Summary','Fact','Detail','Item','Action','Goal','Desc') for i in range(3)}

def accent_run(run):
    props=run.find(A+'rPr')
    if props is None:
        props=E.Element(A+'rPr');run.insert(0,props)
    props.set('b','1')
    # DrawingML puts the fill after the optional outline and before effects/fonts.
    for tag in ('noFill','solidFill','gradFill','blipFill','pattFill','grpFill'):
        for node in props.findall(A+tag):props.remove(node)
    fill=E.Element(A+'solidFill');E.SubElement(fill,A+'srgbClr',val='C04B15')
    props.insert(1 if props.find(A+'ln') is not None else 0,fill)

def emphasize(page,terms):
    if (not isinstance(terms,list) or not 1<=len(terms)<=3 or
            any(not isinstance(t,str) or not t.strip() or t.splitlines()!=[t] for t in terms) or
            len(set(terms))!=len(terms)):
        raise ValueError('emphasis 需要 1 至 3 个非空、不重复的单行短语')
    missing=set(terms)
    for shape in page.iter(P+'sp'):
        if shape.find('.//'+P+'cNvPr').get('name') not in EMPHASIS_ROLES:continue
        for para in shape.findall(P+'txBody/'+A+'p'):
            # Match across font changes, never across paragraph breaks, fields or a:br.
            for regular,group in groupby(list(para),key=lambda el:el.tag==A+'r'):
                if not regular:continue
                runs=[(r,r.findtext(A+'t','')) for r in group]
                line=''.join(value for _,value in runs)
                mask=bytearray(len(line))
                for term in terms:
                    start=line.find(term)
                    while start!=-1:
                        missing.discard(term)
                        mask[start:start+len(term)]=b'\1'*len(term)
                        start=line.find(term,start+1)
                offset=0
                for run,value in runs:
                    marks=mask[offset:offset+len(value)];offset+=len(value)
                    if not any(marks):continue
                    if all(marks):
                        accent_run(run);continue
                    for active,part in groupby(zip(value,marks),key=lambda pair:pair[1]):
                        new=copy.deepcopy(run);new.tail=None
                        new.find(A+'t').text=''.join(c for c,_ in part)
                        if active:accent_run(new)
                        run.addprevious(new)
                    new.tail=run.tail
                    para.remove(run)
    if missing:raise ValueError('emphasis 在可强调的正文中找不到短语 '+ '、'.join(t for t in terms if t in missing))

def finish_slide(pkg,name,spec,roles):
    page=xml(pkg[name])
    if 'emphasis' in spec:emphasize(page,spec['emphasis'])
    if spec.get('kind')=='figure' and spec.get('trim'):
        # Native, reversible PowerPoint framing, excluding repeated headings only.
        trim=spec['trim'];top=trim.get('top',0);bottom=trim.get('bottom',0)
        if min(top,bottom)<0 or top+bottom>=1:raise ValueError('图片 trim 范围不合法')
        rect=next(v for v in roles.values() if v['key']=='figure')['images'][0]
        pic=page.find('.//'+P+'pic');fill=pic.find(P+'blipFill')
        src=fill.find(A+'srcRect')
        if src is None:src=E.Element(A+'srcRect');fill.insert(1,src)
        src.attrib.update({'t':str(round(top*100000)),'b':str(round(bottom*100000))})
        xf=pic.find('.//'+A+'xfrm')
        off=xf.find(A+'off');ext=xf.find(A+'ext')
        scale=int(ext.get('cy'))/int(ext.get('cx'))*(1-top-bottom)
        w=min(rect['width'],rect['height']/scale);h=w*scale
        off.set('x',str(round((rect['left']+(rect['width']-w)/2)*9525)))
        off.set('y',str(round((rect['top']+(rect['height']-h)/2)*9525)))
        ext.set('cx',str(round(w*9525)));ext.set('cy',str(round(h*9525)))
    for shape in page.findall('.//'+P+'sp'):
        role=shape.find('.//'+P+'cNvPr').get('name')
        if role=='SectionID':
            for r in shape.iter(A+'r'):
                label=r.findtext(A+'t','')
                if len(label)>=5:
                    rp=r.find(A+'rPr')
                    if rp is None:rp=E.Element(A+'rPr');r.insert(0,rp)
                    rp.set('sz',str({5:1650,6:1450,7:1300,8:1200}.get(len(label),1150)))
        if role=='Topics':
            for p in shape.findall('.//'+A+'p')[:-1]:
                pp=E.Element(A+'pPr');p.insert(0,pp)
                E.SubElement(E.SubElement(pp,A+'spcAft'),A+'spcPts',val='1200' if len(spec['items'])<=3 else '350')
        if role=='Formula':
            for run in list(shape.iter(A+'r')):
                t=run.find(A+'t')
                if t is None or not t.text:continue
                import re
                # Store subscripts as native font baselines, avoiding CJK glyph fallback gaps.
                sub='₀₁₂₃₄₅₆₇₈₉';sup='⁰¹²³⁴⁵⁶⁷⁸⁹'
                for token in re.split('(['+sub+sup+'])',t.text):
                    if not token:continue
                    new=E.Element(A+'r')
                    if token in sub or token in sup:
                        E.SubElement(new,A+'rPr',baseline='30000' if token in sup else '-25000')
                        token=str((sup if token in sup else sub).index(token))
                    E.SubElement(new,A+'t').text=token;run.addprevious(new)
                run.getparent().remove(run)
    put(pkg,name,page)

def main():
    d=Path(sys.argv[1]);cfg=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8-sig'))
    roles=json.loads((d/'roles.json').read_text(encoding='utf-8'))
    with ZipFile(d/'raw.pptx') as z:pkg={p:z.read(p) for p in z.namelist()}
    configure(pkg,roles)
    slides=linked(pkg,ROOT,'slide')
    for i,sid in enumerate(xml(pkg[ROOT]).find(P+'sldIdLst')):
        s=slides[sid.get(R+'id')];spec=cfg['slides'][i]
        try:finish_slide(pkg,s,spec,roles)
        except ValueError as exc:raise ValueError(f'第 {i+1} 页，{exc}') from exc
        notes=xml(pkg[next(iter(linked(pkg,s,'notesSlide').values()))])
        text=[e.text for e in notes.iter(A+'t') if e.text]
        if spec['note'].strip() not in text or not set(spec.get('sources',[])).issubset(text):
            raise ValueError(f'第 {i+1} 页备注或来源丢失')
    save(pkg,d/'candidate.pptx')
    if cfg['slides'][0]['kind']=='cover':empty_template(pkg,d/'blank.potx')
if __name__=='__main__':
    try:
        main()
    except ValueError as exc:
        print(str(exc),file=sys.stderr)
        sys.exit(2)
