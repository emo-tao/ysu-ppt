// 从经过核对的中文提纲生成可编辑演示文稿。仅读取本地文件。
import {addDefenseLayouts,fillDefensePage} from './defense.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
const {RUNTIME_NODE_MODULES: modules, YSU_HELPERS: helpers, RUNTIME_PYTHON: python} = process.env;
const lib = createRequire(path.join(modules,'runtime.cjs'));
const {Presentation,PresentationFile} = await import(pathToFileURL(lib.resolve('@oai/artifact-tool')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(helpers,'native_layout_slots.mjs')));
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(path.join(helpers,'artifact_tool_utils.mjs')));
const here=path.dirname(fileURLToPath(import.meta.url));
const [,,input,work]=process.argv;
const cfg = JSON.parse(fs.readFileSync(input,'utf8').replace(/^\uFEFF/,''));
const family='Microsoft YaHei', fontPolicy={basis:'design',families:[family]};
const presentation=Presentation.create({slideSize:{width:1280,height:720}});
const master=presentation.masters.add('Engineering Report');
const N='#002060',B='#002E69',R='#C00000',D='#182B42',G='#52657C',L='#CDD8E7',P='#EEF1F8',W='#FFFFFF';
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(pt,color=D,bold=false,alignment='left',opts={})=>({typeface:family,fontSize:pt+'pt',color,bold,alignment,verticalAlignment:'middle',insets:0,wrap:'square',autoFit:'none',...opts});
const noLine={fill:'none',style:'solid',width:0};
const layouts={}, meta={}, tables=[];
function picture(scope,source,box,alt,extra={}){
 const ext=path.extname(source).toLowerCase();
 if(!['.png','.jpg','.jpeg'].includes(ext)) throw Error('图片需要使用本地 PNG/JPG 文件');
 const image=scope.images.add({blob:fs.readFileSync(source),contentType:ext==='.png'?'image/png':'image/jpeg',alt,fit:'contain',position:box,...extra});
 image.name=alt;return image;
}
function rect(scope,name,box,fill,geometry='rect'){
 return scope.shapes.add({name,geometry,position:box,fill,line:noLine});
}
function fixed(scope,name,str,box,fmt){
 const o=rect(scope,name,box,'none','textbox');o.text=str;o.text.style=fmt;return o;
}
function begin(key,name){
 const l=presentation.layouts.add(name);l.setParentLayoutId(master.id);l.background.fill=W;
 const def=layouts[key]={l,slots:{},images:[],name};
 meta[name]={key,slots:{},images:def.images};return def;
}
function slot(d,name,label,box,fmt){
 const index=name==='Title'?0:1+Object.keys(d.slots).length;
 const type=name==='Title'?'title':'body';
 const ph=defineLayoutSlot(d.l,{name,type,index,position:box,style:fmt});
 d.slots[name]=ph;meta[d.name].slots[name]={index,label,box,fmt};
 return ph;
}
function frame(d){
 rect(d.l,'页眉短线',pos(1098,49,122,6),B);
 rect(d.l,'页眉强调线',pos(1220,49,26,6),'#DF632C');
 rect(d.l,'底线',pos(0,669,1280,7),N);
}
function cover(key,label){
 const d=begin(key,label);frame(d);
 rect(d.l,'引导标记一',pos(36,116,23,25),R,'chevron');
 rect(d.l,'引导标记二',pos(60,116,23,25),R,'chevron');
 slot(d,'Course','课程或汇报类型',pos(97,99,460,56),style(22,B,true));
 const labelled=cfg.slides.some(s=>s.kind===key && (s.course??cfg.course)?.trim());
 if(labelled)rect(d.l,'标题引线',pos(570,127,660,3),B);
 else rect(d.l,'标题引线',pos(100,127,1130,3),B);
 slot(d,'Title','汇报题目',pos(52,191,1176,161),style(36,N,true,'center'));
 slot(d,'Subtitle','副标题或汇报人',pos(254,358,772,58),style(21,B,true,'center'));
 slot(d,'Byline','汇报单位或团队',pos(332,435,616,52),style(17,D,false,'center'));
 slot(d,'Team','小组成员',pos(229,525,822,85),style(15,G,false,'center'));
 slot(d,'Date','日期',pos(925,677,305,35),style(13,N,false,'right',{italic:true}));
}
cover('cover','01 封面');
{
 const d=begin('agenda','02 目录');frame(d);
 slot(d,'Title','汇报提纲',pos(61,205,370,86),style(38,N,true));
 rect(d.l,'目录强调线',pos(64,312,118,5),R);
 slot(d,'Lead','汇报要回答的问题',pos(64,345,356,170),style(20,D,false,'left',{verticalAlignment:'top'}));
 d.count=Math.min(6,Math.max(1,cfg.chapters?.length||3));
 const delta=Math.min(118,498/d.count), top=380-delta*d.count/2;
 for(let i=0;i<d.count;i++){
  const y=top+i*delta+(delta-56)/2;
  rect(d.l,'编号底色'+i,pos(478,y,62,56),B);
  fixed(d.l,'目录序号'+i,String(i+1).padStart(2,'0'),pos(478,y,62,56),style(21,W,true,'center'));
  slot(d,'Topic'+i,'章名 '+(i+1),pos(569,y-5,649,66),style(22,B,true));
  if(i<d.count-1)rect(d.l,'分隔'+i,pos(478,y+28+delta/2,741,1),L);
 }
}
{
 const d=begin('section','03 章节过渡');frame(d);
 rect(d.l,'章节底色',pos(0,120,451,549),B);
 slot(d,'Part','章节序号',pos(64,180,328,143),style(83,W,true));
 rect(d.l,'章节强调线',pos(72,335,140,5),R);
 slot(d,'PartLabel','章节英文编号',pos(71,353,317,56),style(22,'#D8E4FA',true));
 slot(d,'Course','课程名',pos(71,548,347,83),style(15,W));
 slot(d,'Title','章节名称',pos(509,159,720,119),style(30,N,true));
 rect(d.l,'提纲顶线',pos(511,291,694,2),L);
 slot(d,'Topics','本章小节与对应编号',pos(511,315,694,190),style(20,D));
 rect(d.l,'提纲底线',pos(511,518,694,2),L);
 slot(d,'Focus','本章的关键问题',pos(511,536,702,104),style(18,B,true));
}
function body(key,label,defense=false){
 const d=begin(key,label);
 d.defense=defense;
 const header=defense?'#123261':B;
 if(defense)rect(d.l,'小节竖线',pos(113,13,5,59),header);
 rect(d.l,'小节底色',pos(24,13,84,59),header);
 slot(d,'SectionID','小节号',pos(25,13,82,59),style(19,W,true,'center'));
 slot(d,'Title','正文标题',pos(131,4,1097,76),style(defense?27:26,defense?header:N,true));
 rect(d.l,'页眉线',defense?pos(52,82,1176,4):pos(131,82,1149,4),header);
 slot(d,'Chapter','章名',pos(538,90,684,29),style(13,G,false,'right'));
 if(!defense){
 rect(d.l,'结论衬底',pos(52,583,1176,76),P);
 rect(d.l,'结论左线',pos(52,583,7,76),B);
 fixed(d.l,'结论标签','核心结论',pos(76,585,113,72),style(17,R,true));
 slot(d,'Takeaway','有证据支持的结论',pos(196,585,1013,72),style(17,N,true));
 }
 rect(d.l,'页脚线',pos(0,676,1280,3),B);
 slot(d,'Source','简短来源或适用条件',pos(52,682,1026,33),style(11,G));
 addSlideNumber(d.l,{name:'Page number',position:pos(1142,681,85,35),style:style(13,R,true,'right')});
 return d;
}
function pair(d,i,x,y,w,h){
 slot(d,'Label'+i,'要点标题 '+(i+1),pos(x,y,w,43),style(20,B,true));
 slot(d,'Desc'+i,'要点说明 '+(i+1),pos(x,y+51,w,h-51),style(17,D,false,'left',{verticalAlignment:'top'}));
}
{
 const d=body('figure','04 主图与说明');
 d.images.push(pos(50,129,721,396));
 slot(d,'Caption','图号与图名',pos(52,530,717,37),style(13,G,false,'center'));
 pair(d,0,810,154,407,172);pair(d,1,810,361,407,193);
 rect(d.l,'右栏分隔',pos(810,340,405,1),L);
}
{
 const d=body('compare','05 双图对比');
 for(let i=0;i<2;i++){
  const x=54+607*i;
  slot(d,'SideTitle'+i,'方案名称 '+(i+1),pos(x,125,565,54),style(21,B,true,'center'));
  d.images.push(pos(x,192,565,230));
  slot(d,'SideText'+i,'方案说明 '+(i+1),pos(x+5,440,555,124),style(17,D,false,'left',{verticalAlignment:'top'}));
 }
 rect(d.l,'分栏线',pos(640,135,1,408),L);
}
{
 const d=body('table','06 参数与方案表');
 slot(d,'Caption','表号与表题',pos(53,116,1165,43),style(16,B,true));
 d.images.push({...pos(52,171,1176,384),table:true});
}
{
 const d=body('calculation','07 计算与校核');
 slot(d,'Formula','公式或判据',pos(60,142,652,98),style(30,B,true,'center'));
 slot(d,'Result','关键结果和单位',pos(60,255,652,127),style(52,R,true,'center'));
 slot(d,'Explain','结果含义',pos(80,407,612,138),style(18,D,false,'center'));
 rect(d.l,'条件分隔',pos(738,144,1,392),L);
 pair(d,0,790,145,428,188);pair(d,1,790,348,428,210);
}
{
 const d=body('steps','08 技术路线与总结');
 for(let i=0;i<3;i++){
  const y=125+147*i;
  fixed(d.l,'顺序'+i,'0'+(i+1),pos(54,y+24,100,73),style(30,B,true,'center'));
  slot(d,'Label'+i,'步骤或判断 '+(i+1),pos(185,y+1,1027,49),style(20,B,true));
  slot(d,'Desc'+i,'依据或操作 '+(i+1),pos(185,y+55,1027,78),style(17,D,false,'left',{verticalAlignment:'top'}));
  if(i<2)rect(d.l,'分隔'+i,pos(181,y+137,1034,1),L);
 }
}
cover('closing','09 致谢');
addDefenseLayouts({body,slot,pos,style,rect});

const txt=(str,what='文本')=>{if(typeof str!=='string'||!str.trim())throw Error(what+' 需要非空字符串');return str.trim()};
const exactly=(arr,n,what)=>{if(!Array.isArray(arr)||arr.length!==n)throw Error(what+' 需要 '+n+' 项');return arr};
if(!cfg.slides?.length)throw Error('提纲缺少 slides');
const chapterTitle=n=>txt(cfg.chapters?.[n-1],'chapters 第 '+n+' 章名');
function fillPage(s,i){
 const d=Object.hasOwn(layouts,s.kind)?layouts[s.kind]:null;if(!d)throw Error('未知版式 '+s.kind);
 const page=presentation.slides.add({layoutId:d.l.id});
 const put=(field,value,optional=false)=>{
  if(optional && (value==null || value===''))return;
  fillLayoutSlot(page,d.slots[field],txt(value,field));
 };
 const pic=(file,n,alt)=>{const name=txt(file,'图片路径');if(/^([a-z]+:)?[\\/]{2}/i.test(name))throw Error('请提供本地图片');
   if(path.isAbsolute(name) || /^[a-z][a-z0-9+.-]*:/i.test(name))throw Error('图片需使用本地相对路径');
   const filePath=fs.realpathSync(path.resolve(path.dirname(input), name));
   const outlineDir=path.dirname(input);
   const roots=[outlineDir,path.resolve(outlineDir,'../diagrams')];
   const allowed=roots.some(root=>{
     const relative=path.relative(root,filePath);
     return !path.isAbsolute(relative) && relative!=='..' && !relative.startsWith('..'+path.sep);
   });
   if(!allowed)throw Error('图片应放入提纲所在目录、其子目录或同级 diagrams 目录');
   return picture(page,filePath,d.images[n],alt)};
 const pts=n=>exactly(s.points,n,'points').forEach((p,j)=>{exactly(p,2,'要点');put('Label'+j,p[0]);put('Desc'+j,p[1]);});
 if(['cover','closing'].includes(s.kind)){
  put('Title',s.title??cfg.title);put('Course',s.course??cfg.course,true);
  for(const k of ['subtitle','byline','team','date'])put(k[0].toUpperCase()+k.slice(1),s[k]??(s.kind==='closing'&&k!=='byline'?'':cfg[k]),true);
 }else if(s.kind==='agenda'){
  put('Title',s.title||'汇报提纲');put('Lead',s.lead,true);
  exactly(cfg.chapters,d.count,'目录 chapters').forEach((v,j)=>put('Topic'+j,v));
 }else if(s.kind==='section'){
  const n=Number(s.chapter);const nn=String(n).padStart(2,'0');
  put('Part',nn);put('PartLabel','PART '+nn);put('Course',cfg.course,true);
  put('Title',chapterTitle(n));put('Topics',s.items.map(v=>txt(v)).join('\n'));put('Focus',s.focus,true);
 }else{
  const id=txt(s.section,'section');
  if(!/^\d{1,2}(?:\.\d{1,2}){0,2}$/.test(id))throw Error('章节号请用字符串，如 "2.1"');
  const ch=Number(id.split('.')[0]);put('Title',s.title);put('SectionID',id);
  put('Chapter','第 '+ch+' 章　'+chapterTitle(ch));if(d.slots.Takeaway)put('Takeaway',s.takeaway);
  put('Source',s.source,true);
  if(d.defense)fillDefensePage({s,put,pic,txt,exactly});
  if(s.kind==='figure'){put('Caption',s.caption,true);pic(s.image,0,s.caption||s.title);pts(2)}
  if(s.kind==='compare')exactly(s.sides,2,'sides').forEach((v,j)=>{put('SideTitle'+j,v.heading);put('SideText'+j,v.text);pic(v.image,j,v.heading)});
  if(s.kind==='steps')pts(3);
  if(s.kind==='calculation'){put('Formula',s.formula);put('Result',s.result);put('Explain',s.explain);pts(2)}
  if(s.kind==='table'||s.kind==='profile'){
   const compact=s.kind==='profile';
   if(!compact)put('Caption',s.caption);
   tables.push(i+1);
   if(!Array.isArray(s.rows)||!Array.isArray(s.rows[0]))throw Error('rows 需要包含表头和数据的二维数组');
   const rows=s.rows.length, columns=s.rows[0].length;
   if(compact&&(rows>6||columns>4))throw Error('概况页表格最多 6 行、4 列');
   if(rows<2||rows>8||columns<2||columns>7)throw Error('表格限 2–8 行、2–7 列，请分表或另设版式');
   const values=s.rows.map(a=>exactly(a,columns,'表格各行').map(v=>String(v??'')));
   const widths=exactly(s.widths||Array(columns).fill(1),columns,'widths');
   if(!widths.every(v=>Number.isFinite(v)&&v>0))throw Error('widths 需要正数');
   const area=d.images.find(box=>box.table);
   const height=Math.min(area.height,rows*84),top=area.top+(area.height-height)/2;
   const t=page.tables.add({rows,columns,values,left:area.left,top,width:area.width,height,columnWidths:widths.map(v=>area.width*v/widths.reduce((a,b)=>a+b,0))});
   t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false,lastColumn:false};
   t.borders.assign({style:'solid',fill:'#CED9E9',width:1});
   for(let r=0;r<rows;r++){
    t.rows[r].height=height/rows;
    for(let c=0;c<columns;c++){
     const cell=t.getCell(r,c);cell.fill=r===0?B:r%2?'#EFF2F8':W;
     cell.anchor='center';cell.margins={left:11,top:4,right:11,bottom:4};
     cell.text.style=style(compact?14:15,r===0?W:c===0?B:D,r===0||c===0,s.numeric?.includes(c)?'right':c===0?'center':'left',{insets:{left:13,top:4,right:13,bottom:4}});
    }
   }
  }
 }
 const sources=s.sources??[];if(!Array.isArray(sources)||sources.some(x=>typeof x!=='string'||!x.trim()))throw Error('sources 应为字符串数组');
 page.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[txt(s.note,'一句话讲稿 note')],sources});
}
cfg.slides.forEach((s,i)=>{try{fillPage(s,i)}catch(e){console.error('第 '+(i+1)+' 页，'+e.message);process.exit(2)}});
const draft=path.join(work,'draft'),out=path.join(work,'out');
for(const p of [draft,out])fs.mkdirSync(p,{recursive:true});
fs.writeFileSync(path.join(draft,'roles.json'),JSON.stringify(meta));
const raw=path.join(draft,'raw.pptx'),candidatePath=path.join(draft,'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(raw);
const proc=spawnSync(python,['-X','utf8','-B',path.join(here,'package_layouts.py'),draft,input],{stdio:'inherit'});
if(proc.error)throw proc.error;
if(proc.status!==0)process.exit(proc.status??1);
const opts={workspaceDir:work,candidatePath,finalPath:path.join(out,'ysu.pptx'),pythonExecutable:python,
 integrityValidatorPath:path.join(helpers,'inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(helpers,'inspect_presentation_layout_geometry.py'),
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...(cfg.slides[0].kind==='cover'?['--cover-role','cover']:[]),...tables.flatMap(n=>['--require-native-table-slide',String(n)])],
 requiredNativeTableOwnerSlides:tables,fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(draft,'validation.json')};
await finalizePresentation(opts);
