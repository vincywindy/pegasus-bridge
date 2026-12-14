const fs = require('fs'), path = require('path'), md = require('markdown-it')();
const repo = path.resolve(__dirname, '../..')+path.sep;
const root = 'https://github.com/vincywindy/pegasus-bridge';
const tag = 'v1.0.1';
const raw = 'https://raw.githubusercontent.com/vincywindy/pegasus-bridge/'+tag+'/';
const target = path.join(repo, 'artifacts');
fs.mkdirSync(target, {recursive:true});
const destination = path.join(target, 'Pegasus-Bridge-Guide.html');
const original = fs.readFileSync(path.join(repo,'docs/guide.md'),'utf8').replace(/\r\n/g,'\n');
const markdown = original
  .replace(/\]\((images\/[^)]+)\)/g,']('+raw+'docs/$1)')
  .replace(/src="images\//g,'src="'+raw+'docs/images/')
  .replace(/\]\((\.\.\/[^)]+|[a-z-]+\.md([#][^)]*)?)\)/g,
     (_,file)=>']('+root+'/blob/'+tag+'/'+path.posix.normalize('docs/'+file)+')');
const request = original.match(/^> (请按文末的 AI 部署手册[^\n]*)/m);
if (!request || !original.includes('## AI 部署手册')) throw Error('Missing AI deployment instructions');
const prompt = '请先读取 '+raw+'docs/guide.md\n'+request[1];
fs.writeFileSync(path.join(target,'Pegasus-Bridge-Guide.md'),markdown);
const spriteFile = path.join(repo, 'docs/images/lulu.js');
let spriteSource = fs.existsSync(spriteFile) ? fs.readFileSync(spriteFile,'utf8').trim() : '';
if(spriteSource) {
  try { new (require('node:vm').Script)(spriteSource,{filename:'lulu.js'}); }
  catch(error) {
    console.warn('lulu.js is not complete. Using the PNG fallback.',error.message);
    spriteSource='';
  }
}
const guide = original
  .replace(/<img src="images\/lulu.png"[^>]+>/,'![薄荷色头发的小精灵交了450的璐璐，戴着一枚写有 450 的游戏代币](images/lulu.png)')
  .replace(/^\[打开预览报告示例\].*$/m,'REPORTS_EXAMPLE')
  .replace('若在代码托管页看到源码，先下载 HTML 文件，再用浏览器打开。','如当前阅读器无法显示内嵌报告，可用浏览器打开本教程，再点击报告的下载链接。')
  .replace('<br clear="right">','');
const links = ['<a href="#part7"><b>AI</b>自动部署手册</a>'];
const nav = ['RomM 服务','按标题试迁一款','补齐街机依赖','网页扫描与存档','掌机安装与配对','同步与冲突处理'];
let chapter = 0;
const regular = md.renderer.rules.link_open || ((tokens,i,options,env,self)=>self.renderToken(tokens,i,options));
md.renderer.rules.link_open = (ts,i,opt,env,self)=>{
 const src = ts[i].attrGet('href');
 if (src && src.startsWith('#')) ts[i].attrSet('href', decodeURI(src)==='#ai-部署手册'?'#part7':src);
 else if (src && src.includes('examples/romm/')) ts[i].attrSet('href','#examples');
 else if(src && !src.includes('://')) ts[i].attrSet('href',root+'/blob/'+tag+'/'+path.posix.normalize('docs/'+src));
 return regular(ts,i,opt,env,self);
};
md.renderer.rules.heading_open = (ts,i,opt,env,self)=>{
 if(ts[i].tag==='h3'&&ts[i+1].content.startsWith('同样在网页')){
   ts[i].attrSet('id','play');
   links.push('<a href="#play"><b>Q</b>网页为何能玩</a>');
 }else if(ts[i].tag==='h2'){
   chapter++;
   ts[i].attrSet('id','part'+chapter);
   if(chapter<7)links.push('<a href="#part'+chapter+'"><b>0'+chapter+'</b>'+nav[chapter-1]+'</a>');
 }
 return self.renderToken(ts,i,opt,env);
};
let n=0;
md.renderer.rules.image = (ts,i)=>{
 const file=ts[i].attrGet('src');
 const mime={'.svg':'svg+xml','.png':'png','.jpg':'jpeg','.jpeg':'jpeg','.webp':'webp'}[path.extname(file)];
 if(!mime||file.includes('..'))throw Error('Unsupported image '+file);
 const key='pic'+(++n);
 const url='data:image/'+mime+';base64,'+fs.readFileSync(repo+'docs/'+file).toString('base64');
 const desc=md.utils.escapeHtml(ts[i].content);
 if(file==='images/lulu.png'){
   const preview='<img class="host" id="lulu-still" alt="'+desc+'" src="'+url+'">';
   if(!spriteSource) return preview;
   return preview+'<canvas hidden id="lulu-motion" width="800" height="880" role="img" aria-label="'+desc+'"></canvas>'+
     '<button hidden id="lulu-toggle" type="button" aria-controls="lulu-motion">暂停动画</button>';
 }
 return '<span class="visual"><input id="'+key+'" class="toggle" type="checkbox" aria-label="放大或缩小图片"><label for="'+key+'"><img alt="'+desc+'" src="'+url+'"></label><span class="caption">'+(mime==='svg+xml'?'操作图解':'界面截图')+'　·　点击图片可放大或还原</span></span>';
};
const reports=['plan','apply'].map((mode,i)=>{
 const data='data:text/html;charset=utf-8;base64,'+fs.readFileSync(repo+'examples/reports/'+mode+'.html').toString('base64');
 const name=i===0?'迁移预览':'执行结果';
 return '<details class="sample"'+(i===0?' open':'')+'><summary>'+name+'示例 · '+(i===0?'待复制 3，跳过 1':'已复制 3，跳过 1')+'</summary><p><a download="pegasus-example-'+mode+'.html" href="'+data+'">下载这份'+name+'报告</a></p><iframe sandbox="allow-scripts" title="'+name+'示例" src="'+data+'"></iframe></details>';
}).join('');
const handoff = `<section class="handoff" aria-label="交给 AI 部署">
<div><strong>让 AI 帮你部署</strong><p>把指令发给能操作 NAS 的 AI。不能打开链接时，附上下方的 Markdown 手册。</p></div>
<div class="controls"><button type="button" id="copy">复制部署指令</button>
<button type="button" id="save-md">保存 Markdown</button><a href="#part7">阅读步骤</a></div>
<details id="manual"><summary>展开纯文字部署资料</summary>
<label for="ask">部署指令</label><textarea id="ask" readonly rows="5">${md.utils.escapeHtml(prompt)}</textarea>
<label for="plain">图文教程 Markdown 全文</label><textarea id="plain" readonly rows="12">${md.utils.escapeHtml(markdown)}</textarea></details>
<small id="notice" role="status"></small></section>`;
function wireHandoff() {
 const byId = id => document.getElementById(id);
 byId('copy').onclick = async () => {
  try {
   await navigator.clipboard.writeText(byId('ask').value);
   byId('notice').textContent='已复制。发送前可以补充 NAS 地址和游戏包路径。';
  } catch {
   byId('manual').open=true;
   byId('ask').select();
   byId('notice').textContent='已选中指令，请用系统的复制功能。';
  }
 };
 byId('save-md').onclick=()=>{
  const link = document.createElement('a');
  link.download='Pegasus-Bridge-Guide.md';
  link.href=URL.createObjectURL(new Blob([byId('plain').value],{type:'text/markdown;charset=utf-8'}));
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),1500);
 };
}
const article=md.render(guide).replace('</h1>',()=>'</h1>'+handoff).replace('<p><img class="host"','<p class="hostslot"><img class="host"').replace('<p>REPORTS_EXAMPLE</p>',reports);
const extras=['examples/romm/compose.yaml','examples/romm/.env.example'].map(file=>'<details><summary>'+file+'</summary><pre><code>'+md.utils.escapeHtml(fs.readFileSync(repo+file,'utf8'))+'</code></pre></details>').join('');
function attachLulu(){
 const still=document.getElementById('lulu-still');
 const canvas=document.getElementById('lulu-motion');
 const button=document.getElementById('lulu-toggle');
 if (!still || !canvas || !button || typeof window.drawLulu!=='function' ||
     typeof window.requestAnimationFrame!=='function' || typeof window.cancelAnimationFrame!=='function') return;
 const ctx=canvas.getContext('2d');
 if (!ctx) return;
 const motion=window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
 let paused=Boolean(motion && motion.matches);
 let inView=true, failed=false, frame=null, previous=null, t=0;
 function draw(now){
   frame=null;
   if(paused || failed || document.hidden || !inView)return;
   if(previous===null || now-previous>=1000/30-1) {
     if(previous!==null)t += (now-previous)/1000;
     previous=now;
     ctx.save();
     try {
       ctx.setTransform(1,0,0,1,0,0);
       ctx.clearRect(0,0,800,880);
       const local=t%9;
       window.drawLulu(ctx,t,0,0,0,local,0,local);
       canvas.hidden=false;
       still.hidden=true;
     } catch {
       failed=true;
       canvas.hidden=true;
       still.hidden=false;
       button.hidden=true;
       return;
     } finally {
       ctx.restore();
     }
   }
   frame=window.requestAnimationFrame(draw);
 }
 function sync(){
   if(failed)return;
   if(frame!==null)window.cancelAnimationFrame(frame);
   frame=null;
   previous=null;
   button.hidden=false;
   button.textContent=paused?'播放动画':'暂停动画';
   if(!paused && inView && !document.hidden)frame=window.requestAnimationFrame(draw);
 }
 button.addEventListener('click',()=>{paused=!paused;sync();});
 document.addEventListener('visibilitychange',sync);
 const handleMotion=()=>{paused=Boolean(motion.matches);sync();};
 if(motion && motion.addEventListener)motion.addEventListener('change',handleMotion);
 else if(motion && motion.addListener)motion.addListener(handleMotion);
 if(window.IntersectionObserver){
   const observer=new window.IntersectionObserver(entries=>{
     inView=entries[entries.length-1].isIntersecting;
     sync();
   });
   observer.observe(still.parentNode);
 }
 sync();
}
const inlineScript=code=>'<script>\n'+code.replace(/<\/script/gi,'<\\/script')+'\n</script>';
const luluScripts=spriteSource ? inlineScript(spriteSource)+inlineScript('('+attachLulu.toString()+')();') : '';
const output = `<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>怀旧游戏党的福音，随时随地，任何设备打开网页即玩，还能同步存档！ · Pegasus Bridge</title>
<style>
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:24px}
body{margin:0;background:#f7f9fa;color:#263448;font:17px/1.86 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;overflow-wrap:anywhere}
header{background:#101c2f;color:#bcd3ec}
header div{display:flex;justify-content:space-between;align-items:center;gap:1.2em;max-width:1240px;padding:19px 32px;margin:0 auto;font-size:14px}
header a{color:#63e9c8;letter-spacing:.055em;text-decoration:none;font-size:17px;font-weight:700}
header a:before{content:"";display:inline-block;vertical-align:middle;border-left:11px solid #63e9c8;border-top:7px solid transparent;border-bottom:7px solid transparent;margin-right:12px}
main{display:grid;grid-template-columns:222px minmax(0,1fr);gap:40px;align-items:start;max-width:1240px;margin:2.5em auto;padding:0 32px}
aside{position:sticky;top:32px;line-height:1.45;max-height:calc(100vh - 64px);overflow:auto}
nav a{display:block;margin:.25em 0;padding:.7em 0;color:#263448;font-weight:600;text-decoration:none;font-size:16px}
nav a b{color:#00735e;display:inline-block;width:35px;font-size:15px;font-family:Consolas,monospace}
aside small{display:block;color:#5d6c7c;border-bottom:1px solid #d2dbe2;letter-spacing:.06em;font-weight:600;padding-bottom:13px;margin-bottom:12px}
aside .get{margin-top:16px;border-top:1px solid #d2dbe2;padding-top:20px;font-size:15px}
a{color:#006b5f;text-underline-offset:.2em}a:hover{color:#1243ae;text-decoration:underline}
h1,h2,h3,strong{color:#111d30}h1{font-size:clamp(1.95rem,3vw,2.5rem);line-height:1.37;margin:0 0 .6em;font-weight:750;letter-spacing:-.015em}
h2{font-size:1.68rem;line-height:1.48;margin:2.4em 0 .55em;border-top:2px solid #b6c5d2;padding-top:.9em}h3{font-size:1.26rem;margin:1.7em 0 .5em}
article{min-width:0}
article>p.hostslot+p{font-size:1.12em;color:#3f5166}
p.hostslot{float:right;width:clamp(180px,24%,222px);margin:0 0 1em 1.3em;line-height:0;text-align:center}
[hidden]{display:none!important}
.hostslot img,.hostslot canvas{width:100%;height:auto;vertical-align:top;margin:0}
.hostslot button{font-weight:500;font-family:inherit;font-size:13px;line-height:1.5;border:1px solid #85bfb0;border-radius:18px;color:#005449;background:#ecf8f2;cursor:pointer;margin:.6em auto 0;padding:5px 15px}
.hostslot button:hover{background:#d0f2e5}
.hostslot button:focus-visible{outline:3px solid #087364;outline-offset:3px}
img{display:block;width:100%;height:auto;}
#play{clear:both;padding-top:.9em}
h1{text-wrap:balance;line-height:1.45}
.visual{margin:1.6em 0 1.5em;display:block;max-width:100%;overflow:auto;position:relative}
.visual img{border-radius:13px;box-shadow:0 0 0 1px #dfe7eb}
.visual label{display:block;cursor:zoom-in}
.toggle{position:absolute;inset:0 auto auto 0;opacity:0;width:1px;height:1px}
.toggle:focus-visible+label{outline:3px solid #148b74;outline-offset:-4px}
.toggle:checked+label{cursor:zoom-out;width:140%;min-width:1080px}
.caption{display:block;font-size:13px;margin-top:7px;text-align:center;color:#576776}
strong{font-weight:650}
pre{background:#101c2f;color:#b9f4e5;padding:1.2em 1.45em;border-radius:12px;overflow:auto;font-size:.92em;line-height:1.7}
code{font-family:Consolas,Menlo,monospace}p code,li code,td code{font-size:.92em;background:#e3ebf1;border-radius:4px;color:#19314d;padding:.08em .23em}
p{margin:.9em 0}ol{padding-left:1.6em}li{padding-left:.3em;margin-bottom:.7em}li::marker{color:#00735e;font-weight:700}
table{width:100%;font-size:16px;line-height:1.7;background:white;border-collapse:collapse;margin:1.6em 0}
th,td{text-align:left;padding:.8em 1em;border-bottom:1px solid #dce3ea;vertical-align:top}
th{background:#dfe9ef;color:#122844}td:first-child{font-weight:600;width:28%}
footer{margin:3em 0 1em;font-size:15px;border-top:1px solid #d2dbe2;padding-top:1.4em}
summary{cursor:pointer;color:#006b5f;font-weight:600;margin:.5em 0}
.sample{background:#fff;border:1px solid #c5d4de;border-radius:10px;padding:.45em 1.1em;margin:.8em 0}
.sample p{margin:0 0 .8em;font-size:15px}
iframe{display:block;width:100%;height:750px;max-height:78vh;border:0;border-radius:8px;margin-bottom:.65em}
@media(max-width:960px){main{display:block;margin:1.6em auto;padding:0 20px}aside{position:static;max-height:none;margin-bottom:2em}
aside small{display:none}nav{display:grid;grid-template-columns:repeat(3,1fr);gap:0 .7em}nav a b{width:27px}nav a{font-size:14px;margin:0;padding:.45em 0}aside .get{margin-top:8px;padding-top:12px}header div{padding:16px 20px}}
@media(max-width:620px){body{font-size:16px}nav{grid-template-columns:repeat(2,1fr)}header a{font-size:14px}header div{font-size:12px}h2{font-size:1.4em}table{font-size:14px}th,td{padding:.6em .45em}img{margin:1.15em auto}pre{font-size:14px;padding:1em}article>p:first-of-type{font-size:1.015em}}
@media print{body{background:white;color:#000;font-size:11pt}header,aside,footer,details{display:none}main{display:block;margin:0;padding:0}h1{font-size:20pt}h2,h3{break-after:avoid}h2{font-size:16pt}img{max-width:95%;break-inside:avoid}pre{white-space:pre-wrap;overflow-wrap:anywhere;break-inside:avoid;background:#fff;color:#000;border:1px solid #ccc}tr{break-inside:avoid}table{font-size:10pt}}
@media(max-width:620px){p.hostslot{width:116px;margin:0 0 .55em .8em}article>p.hostslot+p{font-size:1em}nav a:first-child{grid-column:1/-1}.caption{font-size:12px}}
@media print{.visual{overflow:visible;margin:1em auto;break-inside:avoid}.toggle:checked+label{min-width:0;width:100%}.caption{display:none}.hostslot{max-width:120px}iframe,.hostslot button,.hostslot canvas{display:none!important}#lulu-still{display:block!important}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
.handoff{margin:1.4em 0 1.6em;padding:1.1em 1.25em;border-radius:14px;background:#e5f6ef;border:1px solid #b6dfd0}
.handoff p,.handoff label,.handoff summary{font-size:15px;margin:4px 0}
.handoff .controls{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:13px 0}
.handoff button{cursor:pointer;color:#fff;font:inherit;font-weight:600;font-size:15px;border:0;border-radius:8px;padding:6px 14px;background:#006752}
.handoff button+button{background:white;color:#005949;border:1px solid #a3cbbe}
.handoff button:hover{background:#123443;color:white}
.handoff textarea{box-sizing:border-box;display:block;width:100%;background:white;border:1px solid #bfd4cf;padding:12px;font:14px/1.65 Consolas,monospace;resize:vertical;color:#233146}
.handoff a{font-size:15px}
blockquote{margin:1em 0;padding:.2em 1em;border-left:4px solid #078573;background:#eef5f4}
@media print{.handoff{display:none}}
</style>
</head><body id="top">
<header><div><a href="${root}">PEGASUS BRIDGE</a><span>玩家指南　/　NAS × Android</span></div></header>
<main><aside><small>操作目录</small><nav aria-label="章节">${links.join('')}</nav>
<div class="get"><a href="#examples">附录 · 服务配置</a><br><a href="${root}/releases/latest">获取工具与教程</a>　<a href="#top">回到顶部</a></div></aside>
<article>${article}
<footer id="examples"><strong>附录　RomM 新建服务示例</strong><p>展开即可离线查看。两个文件放在同一目录，部署前按第 1 节填写自己的路径和密钥。</p>${extras}
<p><a href="#top">回到顶部</a>　·　<a href="${root}">Pegasus Bridge 项目主页</a></p></footer></article>
</main>
${luluScripts}
${inlineScript('('+wireHandoff.toString()+')();')}
</body></html>`;
if(chapter!==7||!output.includes('data:image/svg+xml;base64'))throw Error('Incomplete content');
if(!output.includes('id="part7"') || !output.includes('id="lulu-motion"') || !output.includes('deploy.py --mode new'))throw Error('Missing required tutorial elements');
fs.writeFileSync(destination,output);
console.log(path.basename(destination),spriteSource?'Canvas + PNG':'PNG only',Buffer.byteLength(output),'bytes');
