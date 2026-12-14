'use strict';
const $=id=>document.getElementById(id);
const {names,model:m,fold,demo,ranges}=JSON.parse($('data').textContent);
$('data').remove();
const words=new Set(m.words), grams=new Map(m.grams.map((v,i)=>[v,i]));
const sep=new RegExp('[^'+ranges+']+','gu');
let ru=navigator.language.startsWith('ru'), rows=[], sample=false, page=0, generation=0;
const t=(en,rus)=>ru?rus:en;
const level=x=>x==='exact'?t('Exact','Точное совпадение'):x==='ancestor'?t('Parent','Вышестоящая'):t('No prediction','Нет ответа');
const reason=k=>({
 unknown_id:t('ID absent from ROR 1.40','Кода нет в ROR 1.40'),
 multiple:t('Supply one ID','Оставьте один код'),
 empty:t('No words in affiliation','Нет слов в записи'),
 parent:t('Check the unit','Уточните подразделение'),
 unseen:t('No familiar text fragments','Нет знакомых фрагментов текста'),
 no_overlap:t('No shared words','Нет общих слов с названием'),
 conflict:t('The keyword rule disagrees','Проверка по ключевым словам дала другой ответ')
})[k];
function norm(s){
 return Array.from(s.normalize('NFKC'),c=>fold[c]??c).join('').replace(sep,' ').trim();
}
function predict(raw,name){
 const text=norm(raw), title=norm(name);
 if(!text||!title)return {level:null,status:'error',review_reasons:['empty'],contributions:[]};
 const T=text.split(' '),N=title.split(' '),A=new Set(T),B=new Set(N);
 const both=[...A].filter(w=>B.has(w)).length;
 const unit=+T.some(w=>words.has(w));
 const extra=[unit,Math.min(T.length,50)/50,Math.min(raw.split(',').length-1,10)/10,
  both/B.size,both/A.size,both/(A.size+B.size-both),
  +(' '+text+' ').includes(' '+title+' '),+T.some(w=>!B.has(w)&&words.has(w))];
 const counts=new Map();
 for(const w of T){
  const chars=Array.from(' '+w+' ');
  for(let n=3;n<=5;n++){
   for(let j=0;j<=chars.length-n;j++){
    const i=grams.get(chars.slice(j,j+n).join(''));
    if(i!==undefined)counts.set(i,(counts.get(i)||0)+1);
   }
   if(chars.length<=n)break;
  }
 }
 const pairs=[...counts].map(([i,v])=>[i,v*m.idf[i]]).sort((a,b)=>a[0]-b[0]);
 const size=Math.sqrt(pairs.reduce((s,[,v])=>s+v*v,0));
 const terms=pairs.map(([i,v])=>[i,v/size*m.w[i]]);
 extra.forEach((v,k)=>terms.push([m.w.length-8+k,v*m.w[m.w.length-8+k]]));
 const score=terms.reduce((s,[,v])=>s+v,m.bias);
 const level=score>0?'exact':'ancestor', reasons=[];
 if(level==='ancestor')reasons.push('parent');
 if(!size)reasons.push('unseen');
 if(!both)reasons.push('no_overlap');
 if((score>0)===Boolean(unit))reasons.push('conflict');
 const contributions=terms.filter(([,v])=>v).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])||a[0]-b[0])
   .slice(0,3).map(([index,value])=>({index,value,fragment:m.grams[index]??null}));
 return {level,score,status:'ok',review_reasons:reasons,contributions,bias:m.bias};
}
function classify([record_id,affiliation,ror_id]){
 const ror_name=Object.hasOwn(names,ror_id)?names[ror_id]:null;
 const result=ror_name?predict(affiliation,ror_name):{status:'error',level:null,contributions:[],
   review_reasons:[ror_id.split('https://ror.org/').length>2?'multiple':'unknown_id']};
 return {record_id,affiliation,ror_id,ror_name,...result};
}
function parse(s){
 let list=[],fields=[],v='',quoted=false,closed=false,ids=new Set();
 const fail=msg=>{throw Error(t('Record ','Запись ')+list.length+' · '+msg)};
 function field(){
  if(Array.from(v).length>4096)fail(t('Shorten field to 4,096 characters','Сократите поле до 4 096 символов'));
  fields.push(v); v=''; closed=false;
  if(fields.length>3)fail(t('Expected three columns','Оставьте три столбца'));
 }
 function record(){
  field();
  if(fields.length!==3)fail(t('Expected three columns','Укажите три столбца'));
  if(!list.length){
   if(fields.join(',')!=='record_id,affiliation,ror_id')fail(t('Use the sample header','Скопируйте заголовок из примера'));
  }else{
   if(!fields[0].trim()||ids.has(fields[0]))fail(t('Use a unique record ID','Укажите непустой уникальный номер'));
   if(list.length>10000)fail(t('Split the file','Разделите таблицу на части'));
   ids.add(fields[0]);
  }
  list.push(fields); fields=[];
 }
 for(let i=0;i<s.length;i++){
  const c=s[i];
  if(quoted){
   if(c!=='"')v+=c;
   else if(s[i+1]==='"'){v+=c;i++}
   else{quoted=false;closed=true}
  }else if(c===',')field();
  else if(c==='\n'||(c==='\r'&&s[i+1]==='\n')){if(c==='\r')i++;record()}
  else if(!closed&&c==='"'&&!v)quoted=true;
  else if(closed||c==='"'||c==='\r')fail(t('Check quotes or line endings','Проверьте кавычки и переносы строк'));
  else v+=c;
 }
 if(quoted)fail(t('Close quotes','Закройте кавычки'));
 if(fields.length||v||closed)record();
 if(list.length<2)fail(t('Add a header and records','Добавьте заголовок и строки'));
 return list.slice(1);
}
function el(tag,txt,cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=txt;return e;
}
function render(){
 const filter=$('filter').value;
 const labels=[t('Records','Записей'),level('exact'),level('ancestor'),t('Input errors','Ошибок ввода')];
 const review=r=>r.review_reasons.length;
 const counts=[rows.length,...['exact','ancestor',null].map(x=>rows.filter(r=>r.level===x).length)];
 $('counts').replaceChildren(...labels.map((v,i)=>{
  const e=el('div',v,'small');e.prepend(el('strong',counts[i]));return e;
 }));
 $('results').hidden=$('clear').hidden=!rows.length;
 $('heading').textContent=sample?t('Example · AffRoDB','Пример · AffRoDB'):t('Your records','Ваши записи');
 $('filter').replaceChildren(...[t('All records','Все записи'),t('Needs review','Требует просмотра')+' ('+rows.filter(review).length+')',labels[3]].map((v,i)=>new Option(v,i)));
 $('filter').value=filter||'0';
 const visible=rows.map((r,i)=>[r,i]).filter(([r])=>filter==='1'?review(r):filter==='2'?!r.level:true);
 const list=$('list');list.replaceChildren();
 const feats=ru?['Признак подразделения','Длина текста','Запятые','Слова названия','Слова текста','Сходство','Полное название','Дополнительное подразделение']:
 ['Unit term','Length','Commas','Name coverage','Text coverage','Similarity','Full name','Extra unit term'];
 for(const [r,i] of visible.slice(page*20,page*20+20)){
  const a=el('article','',review(r)?'review':'');
  const line=el('div','','line'),info=el('div','');
  info.append(el('p','#'+(i+1)+' · '+r.record_id,'small'),el('h3',r.affiliation),
    el('p',(r.ror_name||'—')+' · '+r.ror_id,'small'));
  line.append(info,el('span',level(r.level),'pill'+(r.level==='exact'?'':' amber')));a.append(line);
  if(sample)a.append(el('p',t('Expert label · ','Ответ экспертов · ')+level(demo[i][3])));
  if(review(r))a.append(el('p',r.review_reasons.map(reason).join(' · ')));
  if(r.level){
   const d=el('details','');d.append(el('summary',t('What influenced this result?','Что повлияло на решение?')));
   for(const v of r.contributions){
    const name=v.fragment===null?feats[v.index-m.grams.length]:'«'+v.fragment+'»';
    d.append(el('p',name+' → '+level(v.value>0?'exact':'ancestor')+' ('+v.value.toFixed(4)+')'));
   }
   d.append(el('p',t('Starting value ','Начальное значение ')+r.bias.toFixed(4)+t(' · Total ',' · Сумма ')+r.score.toFixed(4),'small'),
    el('p',t('Up to three largest contributions are shown. A positive total favours exact. This is not a probability.',
    'Показаны до трёх наибольших вкладов. При сумме выше нуля программа выбирает точное совпадение. Сумма не выражает вероятность.'),'small'));
   a.append(d);
  }
  list.append(a);
 }
 if(rows.length&&!visible.length)list.append(el('p',t('No matching records','Нет подходящих записей')));
 $('prev').disabled=!page;$('next').disabled=(page+1)*20>=visible.length;
 $('page').textContent=(page+1)+' / '+Math.max(1,Math.ceil(visible.length/20));
}
function language(){
 document.documentElement.lang=ru?'ru':'en';
 const ui={lang:['Русский','English'],tag:['Research edition   /   Offline','Исследовательская версия   /   Без интернета'],
 title:['Which organization does the ID represent?','Насколько точно указано место работы автора?'],
 lead:['Check whether a verified ROR ID points to the most specific organization named or to its parent. Review suggestions before assigning publications to a unit.',
 'Проверьте, соответствует ли код ROR самой конкретной организации в записи или только вышестоящей. Перед распределением публикаций по подразделениям проверьте ответы.'],
 load:['Choose CSV','Выбрать таблицу'],demo:['Open example','Открыть пример'],clear:['Clear','Очистить'],
 how:['Prepare your table','Как подготовить таблицу'],spec:['Use a unique record ID, the original affiliation and one verified ROR URL. Save as UTF-8 CSV with commas.',
 'Укажите уникальный номер, исходный текст и один проверенный адрес ROR. Сохраните таблицу в CSV с запятыми и кодировкой UTF-8.'],
 limits:['Up to 5 MiB, 10,000 rows and 4,096 characters per field. Only IDs in the January 2024 registry are recognized.',
 'До 5 МиБ, 10 000 записей и 4 096 символов в поле. Поддерживаются коды из справочника за январь 2024 года.'],
 prompt:['Are the organization links verified?','Связи с организациями уже проверены?'],
 privacy:['This tool cannot validate IDs or identify missing departments. Your file stays on this device.',
 'Программа не проверяет правильность выбора организации и не восстанавливает название подразделения. Файл остаётся на устройстве.'],
 yes:['Yes, choose file','Да, выбрать файл'],no:['Cancel','Отмена'],
 json:['Save full report · JSON','Сохранить отчёт · JSON'],csv:['Save table · CSV','Сохранить таблицу · CSV'],
 export:['Exports include all rows. CSV uses row numbers instead of source text. The full report includes your input. Clearing does not delete downloads.',
 'Сохраняются все строки. В CSV указаны их номера. Полный отчёт содержит исходные данные. Очистка не удаляет скачанные файлы.'],
 foot:['Model M1 · v1.0.0   /   ROR 1.40 · 10 Jan 2024   /   AffRoDB 1.0 · examples 38 & 127   /   Research use only',
 'Модель M1 · v1.0.0   /   ROR 1.40 · 10 января 2024   /   AffRoDB 1.0 · примеры 38 и 127   /   Для исследования']};
 for(const [id,pair] of Object.entries(ui))$(id).textContent=t(...pair);
 $('filter').ariaLabel=t('Show','Показать');render();
}
function reset(){
 generation++;rows=[];page=0;sample=false;$('filter').value='0';$('notice').hidden=true;
 $('notice').textContent='';$('file').value='';render();
}
async function readFile(file){
 reset();const id=generation;
 try{
  if(file.size>5242880)throw Error(t('Split the file into parts of 5 MiB or less','Разделите файл на части до 5 МиБ'));
  const bytes=await file.arrayBuffer();
  let s;
  try{s=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}
  catch{throw Error(t('Save the file as UTF-8','Сохраните файл в UTF-8'))}
  const parsed=parse(s),out=[];
  for(let i=0;i<parsed.length;i+=100){
   if(id!==generation)return;
   $('notice').hidden=false;$('notice').textContent=i+' / '+parsed.length;
   out.push(...parsed.slice(i,i+100).map(classify));
   await new Promise(resolve=>setTimeout(resolve,0));
  }
  if(id===generation){rows=out;$('notice').hidden=true;render()}
 }catch(e){if(id===generation){$('notice').textContent=e.message;$('notice').hidden=false}}
}
function save(ext){
 const data=ext==='json'?JSON.stringify({model:'M1-'+m.version,ror:'1.40',schema:1,rows}):
 ['row,level,status,review_reasons',...rows.map((r,i)=>[i+1,r.level,r.status,r.review_reasons.join('|')].join(','))].join('\r\n')+'\r\n';
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([data],{type:ext==='json'?'application/json':'text/csv'}));
 link.download='affiliation-levels.'+ext;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),0);
}
$('lang').onclick=()=>{ru=!ru;language()};
$('load').onclick=()=>$('confirm').showModal();
$('no').onclick=()=>$('confirm').close();
$('yes').onclick=()=>{$('confirm').close();$('file').click()};
$('file').onchange=e=>{if(e.target.files.length)readFile(e.target.files[0])};
$('clear').onclick=reset;
$('demo').onclick=()=>{reset();sample=true;rows=demo.map(classify);render()};
$('filter').onchange=()=>{page=0;render()};
$('prev').onclick=()=>{page--;render()};
$('next').onclick=()=>{page++;render()};
for(const ext of ['json','csv'])$(ext).onclick=()=>save(ext);
language();
