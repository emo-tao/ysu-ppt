// 推免与项目汇报正文。所有字段均为可编辑占位符，插图按原比例适应。
export function addDefenseLayouts({body,slot,pos,style,rect}) {
 const navy='#123261', ice='#D7E4F8', mist='#ECEFF3', ink='#15263B', orange='#C04B15', white='#FFFFFF';
 const page=(key,label)=>body(key,label,true);
 const field=(d,key,label,x,y,w,h,pt,color=ink,bold=false,align='left',va='middle')=>
  slot(d,key,label,pos(x,y,w,h),style(pt,color,bold,align,{verticalAlignment:va}));
 function bar(d,key,label,x,y,w,h,{bg=navy,fg=white,pt=16}={}){
  rect(d.l,key+' 底色',pos(x,y,w,h),bg);
  field(d,key,label,x+4,y,w-8,h,pt,fg,true,'center');
 }
 function photo(d,i,x,y,w,height,pt=14){
  d.images.push(pos(x,y,w,height-41));
  bar(d,'Caption'+i,'图注 '+(i+1),x,y+height-36,w,36,{bg:ice,fg:navy,pt});
 }
 function rows(d){
  const labels=['项目内容','负责工作','项目成果'];
  for(let i=0;i<3;i++){
   const y=[121,190,234][i], h=i===0?63:38;
   rect(d.l,'内容底色'+i,pos(184,y,1044,h),i===2?'#E7EFFB':'#EEEEEE');
   bar(d,'Label'+i,labels[i],52,y,128,h);
   field(d,'Summary'+i,['对象、问题及方案','本人承担的任务','有依据的结果或当前进展'][i],197,y,1019,h,15);
  }
 }
 {
  const d=page('profile','10 个人概况');
  d.images.push(pos(52,121,316,202));
  for(let i=0;i<4;i++){
   const y=121+52*i;
   bar(d,'Label'+i,'字段 '+(i+1),389,y,130,46);
   rect(d.l,'信息底色'+i,pos(523,y,705,46),mist);
   field(d,'Fact'+i,'简要信息 '+(i+1),536,y,680,46,16);
  }
  bar(d,'Insight','最能说明研究基础的一句话',52,338,1176,52,{bg:ice,fg:navy,pt:18});
  d.images.push({...pos(52,407,780,252),table:true});
  for(let i=0;i<3;i++){
   const y=407+84*i;
   field(d,'Metric'+i,'指标 '+(i+1),858,y,156,80,16,navy,true);
   field(d,'Value'+i,'数值与单位',1018,y,208,80,20,orange,true,'right');
   if(i<2)rect(d.l,'指标分隔'+i,pos(858,y+81,370,1),'#C5D1E4');
  }
 }
 {
  const d=page('record','11 分类荣誉');
  for(let i=0;i<3;i++){
   const y=121+i*184;
   bar(d,'Label'+i,'类别 '+(i+1),52,y,208,40);
   rect(d.l,'分组横线'+i,pos(260,y+38,436,2),navy);
   field(d,'Item'+i,'条目名称、级别和时间',55,y+51,637,115,16,ink,false,'left','top');
  }
  for(let i=0;i<2;i++)photo(d,i,724,121+275*i,504,263);
 }
 {
  const d=page('project','12 项目概览');rows(d);
  photo(d,0,52,290,584,369,15);
  for(let i=0;i<2;i++)photo(d,i+1,650+i*296,290,282,369);
 }
 {
  const d=page('sequence','13 结构演进');
  for(let i=0;i<6;i++){
   const x=52+(i%3)*398, y=i<3?121:421;
   bar(d,'Label'+i,'环节 '+(i+1),x,y,380,36,{pt:15});
   photo(d,i,x,y+40,380,198,13);
  }
  field(d,'Insight','两排图之间的技术联系',52,363,1176,54,20,navy,true,'center');
 }
 {
  const d=page('results','14 仿真与结果');rows(d);
  for(let i=0;i<2;i++)photo(d,i,52,290+190*i,388,179,13);
  photo(d,2,454,290,472,369);
  for(let i=0;i<2;i++){
   const y=290+190*i;
   bar(d,'Metric'+i,'结果 '+(i+1),940,y,288,37,{pt:15});
   field(d,'Value'+i,'数值与单位',942,y+41,284,65,24,orange,true,'center');
   field(d,'Detail'+i,'工况或比较基准',944,y+108,280,69,14,ink,false,'center','top');
  }
 }
 {
  const d=page('showcase','15 三栏实践');
  for(let i=0;i<3;i++){
   const x=52+398*i;
   field(d,'Label'+i,'经历 '+(i+1),x,121,380,57,20,navy,true,'center');
   rect(d.l,'栏目线'+i,pos(x,179,380,4),navy);
   d.images.push(pos(x,192,380,224));
   bar(d,'Role'+i,'身份或负责事项',x,430,380,47,{pt:16});
   field(d,'Action'+i,'做过的具体工作',x+6,490,368,96,16,ink,false,'center');
   rect(d.l,'成果分隔'+i,pos(x+5,589,370,1),'#C5D1E4');
   field(d,'Outcome'+i,'可核对的成果',x+3,598,374,61,17,orange,true,'center');
  }
 }
 {
  const d=page('roadmap','16 阶段计划');
  rect(d.l,'基础衬底',pos(52,128,778,94),mist);
  rect(d.l,'基础引线',pos(52,128,6,94),navy);
  field(d,'BasisTitle','现有基础',77,131,724,34,17,navy,true);
  field(d,'Basis','可继续利用的经验或成果',77,168,725,51,15,ink,false,'left','top');
  for(let i=0;i<3;i++){
   const x=52+i*398,y=352-i*112;
   bar(d,'Label'+i,'阶段与任务 '+(i+1),x,y,380,56,{pt:18});
   field(d,'Goal'+i,'计划开展的具体工作',x+10,y+68,360,135,17,ink,false,'left','middle');
   rect(d.l,'预期成果底色'+i,pos(x,y+215,380,86),ice);
   field(d,'Output'+i,'阶段产出',x+8,y+215,364,86,17,navy,true,'center');
  }
 }
}

export function fillDefensePage({s,put,pic,txt,exactly}) {
 const each=(key,n,f)=>exactly(s[key],n,key).forEach(f);
 const pairs=(key,size,a,b)=>each(key,size,(v,i)=>{
  exactly(v,2,key+'['+i+']');put(a+i,v[0]);put(b+i,v[1]);
 });
 function photos(n,heading=false){
  each('figures',n,(v,i)=>{
   if(heading)put('Label'+i,v.heading);
   put('Caption'+i,v.caption);pic(v.image,i,v.caption);
  });
 }
 if(s.kind==='profile'){
  pic(s.image,0,txt(s.alt,'alt'));pairs('facts',4,'Label','Fact');
  put('Insight',s.insight);pairs('metrics',3,'Metric','Value');
 }
 if(s.kind==='record'){pairs('groups',3,'Label','Item');photos(2)}
 if(['project','results'].includes(s.kind)){
  const labels=exactly(s.labels??['项目内容','负责工作','项目成果'],3,'labels');
  each('summary',3,(v,i)=>{put('Label'+i,labels[i]);put('Summary'+i,v)});
  photos(3);
  if(s.kind==='results')each('metrics',2,(v,i)=>{
   put('Metric'+i,v.label);put('Value'+i,v.value);put('Detail'+i,v.detail);
  });
 }
 if(s.kind==='sequence'){photos(6,true);put('Insight',s.insight)}
 if(s.kind==='showcase')each('experiences',3,(v,i)=>{
  put('Label'+i,v.heading);pic(v.image,i,v.heading);
  put('Role'+i,v.role);put('Action'+i,v.action);put('Outcome'+i,v.outcome);
 });
 if(s.kind==='roadmap'){
  put('BasisTitle',s.basisTitle??'现有基础');put('Basis',s.basis);
  each('stages',3,(v,i)=>{
   put('Label'+i,v.heading);put('Goal'+i,v.goal);put('Output'+i,v.output);
  });
 }
}
