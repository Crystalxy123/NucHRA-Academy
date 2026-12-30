'use strict';
const $ = id => document.getElementById(id);
const repo = 'https://github.com/Crystalxy123/NucHRA-Academy';
const params = new URLSearchParams(location.search);
let zh = params.get('lang') === 'zh';
let course = params.get('course') || '01';
let data;
const t = (en,cn) => zh ? cn : en;
const lang = () => t('en','zh');
const esc = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const time = seconds => Math.floor(Math.round(seconds)/60)+':'+String(Math.round(seconds)%60).padStart(2,'0');
const plain = s => s.toLowerCase().replace(/[\s.,_–-]+/g,'');
const docName = ref => ref.number || ref.accession;
const text = (id,en,cn) => $(id).textContent = t(en,cn);
const a = (href,label) => '<a href="'+esc(href)+'">'+esc(label)+'</a>';
const file = path => repo+'/blob/main/'+path;
const lessons = id => data.videos.filter(v=>v.id.startsWith(id+'-'));
function updateURL() {
  const url = new URL(location.href);
  url.search = '';
  if(zh) url.searchParams.set('lang','zh');
  url.searchParams.set('course',course);
  if($('search').value) url.searchParams.set('q',$('search').value);
  history.replaceState(null,'',url);
}
function render() {
  document.documentElement.lang = t('en','zh');
  text('nav','Courses','课程');
  text('refs','Sources','文献');
  text('lang','简体中文','English');
  text('eyebrow','Island Post Office  /  Open classroom','海岛邮局  /  开放课堂');
  text('title','Nuclear human reliability analysis','核电人因可靠性开放课堂');
  text('description','A parcel misses the ferry. What went wrong? Explore cognition, teamwork and risk through short stories from a fictional island post office.',
       '包裹没赶上船，究竟是哪一步出了问题？跟着海岛邮局的故事，从注意与判断，到团队协作和失误概率，走进核电人因可靠性分析。');
  const total = data.videos.reduce((sum,v)=>sum+v.duration,0);
  $('stats').innerHTML = '<span><b>'+data.courses.length+'</b> '+t('courses','个专题')+'</span><span><b>'+data.videos.length+'</b> '+t('videos','集')+'</span><span><b>'+Math.round(total/60)+'</b> '+t('min','分钟')+'</span><span>'+t('Mandarin audio','普通话配音')+'</span>';
  text('heading','Course library','课程目录');
  $('search').placeholder = t('Search lessons or report numbers','搜索课程、IDHEAS 或 NRC 文献编号');
  $('search').setAttribute('aria-label',$('search').placeholder);
  text('note','Follow the numbered path or choose a topic. Chinese captions are visible in the video. Downloadable VTT files use approximate screen timings.',
       '按编号顺序学习，或直接选择专题。视频画面含中文字幕，可下载的 VTT 根据画面文字识别，时间点为近似值。');
  text('sourceTitle','Primary sources','原始文献');
  $('list').innerHTML = Object.values(data.sources).map(r=>'<div class="sourceLine"><div><div class="kicker">'+esc(docName(r))+' · '+r.year+'</div><b>'+esc(r.title)+'</b><p>'+esc(r.authors.join(', '))+'</p></div><div class="links">'+a(r.web,r.number?'NRC ↗':'ADAMS ↗')+a(r.pdf,'PDF ↗')+'</div></div>').join('');
  $('footerLinks').innerHTML = a(file('CITATION.cff'),t('Cite','引用'))+a(file('CONTRIBUTING.md'),t('Contribute','贡献指南'))+a(file('DISCLAIMER.md'),t('Disclaimer','使用声明'))+a('catalog.json','JSON')+a('metadata/videos.csv','CSV')+a(repo,'GitHub ↗');
  text('disclaimer','Independent, AI-assisted education. Fictional examples only. No NRC endorsement or plant operating guidance. Check technical claims against the original reports. All rights remain with their holders.',
       '本项目独立维护，由 AI 辅助制作，虚构情景仅供学习。不代表美国核管会立场，不构成核电厂运行指导。技术内容以原始报告为准，各项权利归原权利人所有。');
  show();
}
function show(){
  const q = plain($('search').value);
  const active = data.courses.find(c=>c.id===course) || data.courses[0];
  course = active.id;
  $('route').innerHTML = data.courses.map(c=>'<button data-id="'+c.id+'" aria-pressed="'+(!q&&c.id===course)+'"><span>'+c.id+'</span>'+esc(c[lang()].short)+'</button>').join('');
  const groups = [];
  for(const c of data.courses){
    if(!q && c.id!==course) continue;
    for(const key of c.sources){
      const ref = data.sources[key];
      const values = [c.en.title,c.zh.title,c.method,ref.number,ref.accession,ref.title,ref.authors.join(' ')].join(' ');
      const result = lessons(c.id).filter(v=>v.source===key && (!q || plain([values,v.id,v.file,v.title_en,v.title_zh,v.summary_en,v.summary_zh].join(' ')).includes(q)));
      if(result.length) groups.push({ref,result,c});
    }
  }
  const n = groups.reduce((s,g)=>s+g.result.length,0);
  const info = active[lang()];
  $('context').innerHTML = q ? '<h3>'+n+t(' matching lessons',' 集符合条件')+'</h3><button id="clear">'+t('Clear search','清除搜索')+' ×</button>' :
     '<div class="kicker">'+active.method+' · '+n+t(' lessons',' 集')+' · '+time(lessons(course).reduce((s,v)=>s+v.duration,0))+'</div><h3>'+esc(info.title)+'</h3><p>'+esc(info.question)+'</p><div class="links">'+a(file('courses/'+active.folder+'/'+t('README.md','README_CN.md')),t('Study guide ↗','学习指南 ↗'))+a(active.release,t('All downloads ↗','专题下载 ↗'))+(groups.length===1?a(groups[0].ref.pdf,docName(groups[0].ref)+' ↗'):'')+'</div>';
  if(q) $('clear').onclick = ()=>select(course);
  $('cards').innerHTML = groups.map(({ref,result,c})=>{
    const title = q||groups.length>1?'<div class="sectionTitle">'+a(ref.pdf,docName(ref)+' ↗')+'<span>'+esc(c[lang()].short)+'</span></div>':'';
    return title+'<div class="grid">'+result.map(v=>'<article><button class="cover" data-read="'+v.id+'" aria-label="'+esc(v['title_'+lang()])+'"><img src="'+v.thumbnail+'" alt="" loading="lazy" width="600" height="512"><small>'+time(v.duration)+'</small></button><div class="copy"><div class="kicker">'+v.id+'</div><h3>'+esc(v['title_'+lang()])+'</h3><p>'+esc(v['summary_'+lang()])+'</p><div class="links"><button data-read="'+v.id+'">'+t('Lesson','查看课程')+' →</button>'+a(v.download,'MP4 ↓')+(v.subtitle?'<a download href="'+v.subtitle+'">VTT ↓</a>':'')+'</div></div></article>').join('')+'</div>';
  }).join('');
}
function select(id){
  course=id;
  $('search').value='';
  show(); updateURL();
  $('route').querySelector('[aria-pressed=true]').scrollIntoView({block:'nearest',inline:'nearest'});
  $('catalog').scrollIntoView();
}
async function read(id){
  const v=data.videos.find(v=>v.id===id);
  const ref=data.sources[v.source];
  $('reading').innerHTML = '<div class="kicker">'+id+' · '+time(v.duration)+'</div><h2>'+esc(v['title_'+lang()])+'</h2><p>'+esc(v['summary_'+lang()])+'</p><div class="links">'+a(v.download,'MP4 ↓ · '+(v.bytes/1e6).toFixed(1)+' MB')+(v.subtitle?'<a download href="'+v.subtitle+'">VTT ↓</a>':'')+a(ref.pdf,docName(ref)+' ↗')+'</div><div id="player"></div><div id="words"></div>';
  $('reader').showModal();
  $('reader').scrollTop=0;
  const player=$('player');
  const start=document.createElement('button');
  start.className='button';
  start.textContent=t('▶ Play in Mandarin','▶ 播放普通话视频');
  start.onclick=()=>{
    const video=document.createElement('video');
    video.controls=true; video.playsInline=true;
    video.onerror=()=>{player.textContent=t('In-browser playback unavailable. Use the MP4 link above.','暂时无法在线播放，请用上方 MP4 链接下载。');};
    video.src=v.download;
    player.replaceChildren(video);video.play().catch(()=>{});
  };
  player.append(start);
  if(!v.subtitle) return;
  const words=$('words');
  const result=await fetch(v.subtitle);
  if(!result.ok){words.textContent=t('Caption file unavailable','字幕暂不可用');return;}
  const blocks=(await result.text()).trim().split(/\n\s*\n/).slice(1);
  words.innerHTML='<p style="margin:18px 0 10px">'+t('On-screen Chinese · OCR, approximate timing','画面中文字幕 · OCR 识别，时间轴近似')+'</p>'+blocks.map(block=>{
    const [ts,...lines]=block.split('\n');
    return '<div class="cue"><time>'+esc(ts.slice(3,8))+'</time><span>'+esc(lines.join(' '))+'</span></div>';
  }).join('');
}
$('reader').onclose=()=>{$('reading').replaceChildren();};
$('reader').onclick=e=>{
  const r=$('reader').getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom) $('reader').close();};
$('lang').onclick=()=>{zh=!zh;render();updateURL();};
$('route').onclick=e=>{const b=e.target.closest('button');if(b) select(b.dataset.id);};
$('cards').onclick=e=>{const b=e.target.closest('[data-read]');if(b) read(b.dataset.read);};
$('search').oninput=()=>{show();updateURL();};
$('search').value=params.get('q')||'';
fetch('catalog.json').then(r=>r.json()).then(c=>{data=c;render();if(location.hash==='#sources') $('sources').scrollIntoView();}).catch(()=>{
  $('context').innerHTML=a(repo,'Open the course guide on GitHub · 前往 GitHub 阅读课程目录');
});
