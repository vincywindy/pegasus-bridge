// 交了450的璐璐 • a procedural, time-based Canvas 2D character rig.
// Nominal viewport 800 × 880. All controls are normalized, times in seconds.
(function (root) {
'use strict';
const paths=new Map();
const {sin,cos,abs,max,min,PI,exp}=Math;
const sat=x=>max(0,min(1,x)), smooth=x=>(x=sat(x),x*x*(3-2*x));
const phase=(x,start,end,edge=.28)=>smooth((x-start)/edge)*smooth((end-x)/edge);
const pulse=(x,c,w)=>exp(-((x-c)*(x-c))/(w*w));
const ink='#38203f',wine='#832d52',milk='#fff9eb',sun='#ffda5d',mint='#9cffe0',sea='#21c8c2';
function drawLulu(c,t,open=0,round=0,scene=0,local=t,k=0,cueTime=local){
 const s=c.save.bind(c),r=c.restore.bind(c),tr=c.translate.bind(c),scale=c.scale.bind(c),rot=c.rotate.bind(c);
 const at=(x,y,a=0,sx=1,sy=sx)=>{s();tr(x,y);rot(a);scale(sx,sy)};
 function gradient(g,colors){colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g}
 const g=(a,b,...colors)=>gradient(c.createLinearGradient(0,a,0,b),colors);
 const grad=(x,y,w,...colors)=>gradient(c.createRadialGradient(x,y,0,x,y,w),colors);
 function brush(q,fill,col,w){
  if(fill){c.fillStyle=fill;q?c.fill(q):c.fill()}
  if(col&&w){c.strokeStyle=col;c.lineWidth=w;q?c.stroke(q):c.stroke()}
 }
 function p(d,fill,col=ink,w=6){
  let obj=paths.get(d);if(!obj){obj=new Path2D(d);paths.set(d,obj)}
  brush(obj,fill,col,w);return obj
 }
 const line=(d,col=ink,w=4)=>p(d,null,col,w);
 const f=(d,col)=>p(d,col,null);
 const o=(x,y,rx,ry,col,str=null,w=5,a=0)=>{c.beginPath();c.ellipse(x,y,rx,ry,a,0,PI*2);brush(null,col,str,w)};
 function star(x,y,w,col,angle=0,stretch=1.2,stroke=null) {
  at(x,y,angle,w/20,w*stretch/20);
  p('M0 -20 Q3 -3 20 0 Q3 3 0 20 Q-3 3 -20 0 Q-3 -3 0 -20Z',col,stroke,2);r()
 }
 function cookie(x,y,w,a=0){
  at(x,y,a,w/36);
  p('M-7 -30 Q0 -44 7 -30 L15 -17 31 -14 Q45 -10 34 2 L22 13 23 29 Q24 43 11 36 L0 30 -15 36 Q-29 41 -25 27 L-22 12 -34 0 Q-44 -12 -30 -15 L-15 -17Z',g(-30,36,'#ffffae','#ffcf46','#ff8b28'),ink,5);
  f('M-8 -24 Q0 -38 7 -23 L3 -16 -13 -6 -21 -12 -14 -14Z',milk);
  star(4,7,9,'#ff9839');r()
 }
 function heart(x,y,sz,a,col){
  at(x,y,a,sz/25);
  p('M0 23 C-53 -10 -12 -36 0 -15 C14 -37 50 -9 0 23Z',col,ink,4);
  o(-12,-9,5,3,milk,null,0,-.6);r();
 }
 s();c.lineJoin='round';c.lineCap='round';
 const hello=scene===0,bye=scene===21;
 const warning=[7,11,20].includes(scene)&&k<2;
 const play=hello||bye||scene===18||scene===19;
 const pop=pulse(cueTime,.35,.16), start=phase(local,-.25,2.1,.36);
 const wink=(hello?pulse(local,1.4,.19)+pulse(local,5.64,.18):bye?pulse(cueTime,1.48,.24):0);

 const joy=(play&&k===2?phase(cueTime,.16,1.01,.18):0)+(hello?phase(local,3.43,3.95,.14):0);
 const tick=t%7.4;
 const blink=max(0,1-abs(tick-2.36)/.107,1-abs(tick-5.01)/.102,1-abs(tick-5.29)/.096);
 const left=(!hello&&!bye?phase(cueTime-((scene+k)%4===2?.86:0),.15,1.88,.39):0);
 const notion=(hello&&k===0?phase(local,1.8,3.47,.45):0)+(warning?.55:0);
 const lookX=-12*left+2*sin(.93*t)+6*notion;
 const lookY=-2.2*notion+1.2*sin(1.2*t);
 const bounce=10*sin(3.1*t)+3*sin(t*5.8)+open*1.8+pop*14+joy*12;
 const lean=8*sin(1.7*t)-10*left+6*sin(.7*t);
 const tilt=.063*sin(1.92*t)+.018*cos(4.6*t)-.084*left+.145*notion-.09*wink+.045*pop;
 const flutter=sin(t*4.5)*.06+sin(2.8*t)*.045;
 // Soft halo dust follows the pose, outside the silhouette.
 for(let i=0;i<6;i++){
  const q=i*1.17+t*1.6, x=400+(i%2?1:-1)*(275+20*cos(q)+i*8);
  const y=127+i*89+16*sin(q);
  star(x,y,3+10*(.5+.5*sin(q*2.2)),i%3?mint:sun,q*.35,1.45);
 }
 // Hair below the shoulders and the two springy curls.
 at(400+lean,364-bounce*.68,tilt*.68);
 p('M-204 -25 Q-249 74 -203 145 Q-195 198 -223 238 Q-204 237 -192 221 Q-202 273 -160 301 L-155 282 Q-140 328 -96 328 L90 329 Q144 320 154 288 L158 305 Q195 296 196 231 L212 254 Q228 224 208 149 C276 -37 134 -199 0 -204 Q-134 -201 -204 -25Z',g(90,320,'#17386b','#206184','#4199a3'));
 for(const d of [-1,1]){
  at(d*183,56,flutter*.72,d,1);
  p('M-13 -30 Q41 -52 79 7 Q99 39 89 66 Q106 54 111 40 C126 103 36 139 69 173 C84 193 109 176 100 161 Q95 152 88 161 C83 126 135 129 136 172 C139 243 19 264 -8 180 Q-17 235 22 254 C-51 248 -74 164 -32 108 C-7 69 -39 45 -13 -30Z',g(23,232,'#145c87','#22acb2','#62e5d0','#4690bc'));
  f('M55 27 Q99 59 59 105 C42 124 18 168 58 196 Q38 192 26 178 Q36 219 82 224 C-27 219 15 121 43 84 Q63 52 55 27Z','#26769c');
  f('M14 112 C-29 171 18 230 62 224 C7 252 -55 171 14 112Z','#92f7d5');
  line('M84 101 Q60 137 64 152','#abffdf',6);o(77,218,12,5,'#a5fede',null,0,-.3);
  r()
 }
 r();
 // Jacket, flared hem, pleated skirt.
 at(400+lean*.48,614-bounce*.53,.023*sin(t*1.9));
 p('M-109 83 Q-140 149 -165 188 Q-178 218 -149 218 L-125 231 Q-104 246 -81 233 Q-60 253 -30 235 Q-1 255 30 236 Q60 254 83 234 Q113 247 128 229 Q178 221 156 191 L113 79Z',g(117,232,'#432760','#6d438b','#af6ec2'));
 for(const d of [-1,1]){
  at(0,0,0,d,1);
  f('M51 145 Q74 186 77 232 L88 223 91 228 78 146Z','#4c326e');
  f('M104 134 L127 224 138 212 128 136Z','#573679');r();
 }
 line('M-160 204 Q-83 233 0 218 Q84 232 156 205','#ffd265',6)
 p('M-96 -46 Q-44 -72 0 -63 Q51 -71 96 -46 L145 154 Q153 176 128 187 Q44 206 0 169 Q-47 205 -127 188 Q-151 184 -144 158Z',g(-37,176,'#e43e63','#ff7355','#f64e66'));
 f('M-115 66 L-90 39 -72 147 Q-16 153 0 128 Q78 170 107 98 L140 163 Q57 199 0 151 Q-57 199 -139 165Z','#bc3461');
 line('M-135 167 Q-55 188 0 147 Q57 188 135 167','#ffdb83',9);
 p('M-51 18 L0 163 52 18Z',milk,ink,4);
 p('M-134 -14 Q-124 -64 -46 -57 L1 -38 L61 -57 Q123 -54 134 -21 Q157 29 123 32 Q115 58 88 51 Q61 81 30 51 L-37 55 Q-67 78 -85 54 Q-119 65 -123 34 Q-152 27 -134 -14Z',g(-21,59,'#ffc7ac','#fff5de',milk));
 p('M-54 -84 Q-58 -38 -41 -31 Q-5 -6 38 -29 Q63 -39 53 -79Z','#ffb39c',ink,5);
 // Rounded silk bow, coin set into the knot. Numerals drawn as paths.
 at(0,59,.09*sin(2.8*t+.7)+.09*left);
 for(const d of [-1,1]){
  at(0,0,0,d,1);
  p('M23 10 Q50 39 48 97 L73 78 96 89 Q91 43 45 12Z','#257386',ink,4);
  p('M13 -6 Q91 -81 105 -36 Q115 -3 105 37 Q95 67 12 17Z',g(-40,46,'#7effdf','#37d4c1','#2e7da4'),ink,5);
  f('M35 -6 Q100 -28 89 -9 Q60 -8 51 0 L89 21 Q61 18 32 11Z','#1e7f97');
  line('M60 -29 Q97 -51 98 -21',milk,5);r()
 }
 o(0,4,57,57,'#c7632e',ink,6);o(0,-2,56,55,g(-59,49,'#fff8ac','#ffa315','#ffe063'),ink,4);
 o(0,-2,45,44,g(-46,44,'#ffa320','#ffd844','#ffe575'),'#b95424',3);
 line('M-47 -16 Q-39 -43 -13 -49',milk,6);o(36,32,4,4,milk);
 line('M-27 -19 L-39 0 -17 0 M-23 -12 V12 M7 -18 H-8 L-9 -5 C13 -13 14 16 -8 10 M30 -18 C16 -18 16 12 30 12 C43 12 43 -18 30 -18Z','#70334a',6);
 star(42,-37,8+4*sin(5*t),milk,t*.7);
 r();r();

 // Head rigid transform. The ears, eyes and side locks have their own pivots.
 at(400+lean,356-bounce,tilt);
 p('M-202 82 C-289 -101 -169 -221 -15 -231 C170 -256 285 -58 202 89 L136 171 -121 166Z',g(-209,114,'#b6ffdc','#49ded0','#1c77a7'));
 for(const d of [-1,1]){
  at(168*d,64,d*(.06*sin(4*t+1)-.08*pop),d,1);
  p('M-11 -20 Q28 -15 96 -49 C118 -61 109 6 69 42 Q26 83 -14 51Z',g(-36,51,'#fff7df','#ffceac','#ff979e'),ink,6);
  f('M19 8 Q31 4 79 -20 Q76 10 39 30 Q50 17 19 8Z','#e77c87');
  line('M95 -36 Q95 -20 90 -11',milk,5);
  o(60,50,11,11,sun,ink,4);cookie(61,79,18,d*(flutter+tilt)*3);r()
 }
 // Face: oval with a rounded lower cheek and warm side light.
 const face='M-192 -4 C-196 -126 -98 -175 0 -171 C133 -171 205 -105 192 25 C186 128 125 178 24 190 Q0 196 -26 190 C-135 173 -195 122 -192 -4Z';
 p(face,g(-58,188,'#ffcdac','#ffe8ce','#fff3dd'),ink,7);
 s();c.clip(paths.get(face));
 f('M-213 -69 Q-178 15 -146 17 L-152 -16 Q-131 9 -78 -19 L-94 -1 Q-37 -7 -4 -51 Q-12 -20 -28 -14 Q20 -14 62 -59 Q70 -17 146 -4 L135 -30 190 43 202 -136 -104 -187Z','#ffb9a5');
 f('M-192 -14 Q-182 152 -71 168 Q8 196 83 164 Q0 218 -99 196 L-204 128Z','#ffaaa0');
 for(let d of [-1,1]){
  at(128*d,100,.1*d,d,1);
  o(0,0,58,34,grad(0,0,53,'#ff847fef','#ff9b8d99','#ffb89d00'));
  for(let j=-1;j<=1;j++){at(j*12,-1,.5);o(0,0,2.7,7,'#fa7e76');r()}
  o(20,-8,6,3,'#fff6df');r()
 }
 r();
 // Expressive jewel eyes, independent brows/lids with gaze and a catchlight.
 for(const d of [-1,1]){
  const close=max(blink,joy,d===1?wink:0);
  at(d*91+lookX*.25,47+lookY,0,d,1);
  at(0,-82-pop*5-notion*d*10+warning*d*5,warning?.2:.01);
  f('M-37 5 Q0 -25 37 1 Q14 -8 -3 -4 Q-21 0 -26 6 Q-35 12 -37 5Z','#64344a');r();
  if(close>.72){
   at(3,5,0,1,blink>.5&&wink<.35&&joy<.1?-1:1);
   f('M-47 12 Q0 -43 44 -7 Q59 3 72 -7 Q69 6 53 10 Q66 15 62 19 Q8 -10 -41 18 Q-47 20 -47 12Z',ink);
   r()
  }else{
   scale(1,1-.89*close-.075*notion);
   const eye='M-51 14 Q-56 -58 -2 -59 Q60 -61 58 4 C57 47 30 55 -5 54 Q-48 54 -51 14Z';
   p(eye,g(-47,0,'#d9c8ea','#fffdfb'),null);
   s();c.clip(paths.get(eye));
   at(-4+lookX*d,lookY-3);
   o(0,0,45,56,g(-45,50,'#1b1a4b','#743797','#da64ba','#ffb36f'),ink,4);
   f('M-41 14 Q-37 49 -6 52 Q25 58 42 16 Q16 39 -1 33 Q-25 33 -41 14Z','#ffbc7d');
   o(-2,29,27,14,'#ff83ab');o(0,-7,25,37,g(-35,28,'#211938','#452460'));
   f('M-42 2 Q-46 -30 -24 -44 Q0 -65 30 -37 Q46 -21 42 -4 Q26 -15 4 -12 Q-23 -15 -42 2Z','#2c2053');
   for(const j of [-1,1])o(32*j,10,6,10,'#d083e8',null,0,j*.35);
   o(-18*d,-25,16,15,'#fff');o(-17*d,-26,10,9,milk);
   o(6*d,-11,5,5,'#fff');
   star(d*19,20,9+2*sin(4*t),milk,.1,1.3);
   o(-10*d,39,6,4,'#ffe6ca');o(-28*d,27,4,4,milk);r();r();
   f('M-51 18 C-62 -49 -20 -79 24 -62 Q56 -48 71 -60 Q74 -52 58 -41 Q73 -38 81 -45 Q75 -27 61 -26 Q67 0 56 22 Q59 -47 9 -52 Q-42 -60 -51 18Z',ink);
   line('M-42 -36 Q-14 -76 26 -54','#643050',4);
   line('M20 52 Q40 48 47 36','#873950',3.8);
  }
  r()
 }
 o(lookX,91,5,3,'#f49b80');o(lookX+1,88,3.5,2,milk);
 // Speech. Lip height and rounding come from independent audio tracks.
 const v=sat(open),u=sat(round)*sat(v*6);
 at(lookX*.8,122+v*4,-.03+left*.07);
 if(v<.05){
  line('M-27 -3 Q-15 10 0 -1 Q14 11 27 -3','#82344b',5.6);
 }else{
  const width=(.73+.24*v)*(1-.47*u),height=(.085+v*.95);
  scale(width,height);
  const lip='M-40 -9 Q-42 -16 -32 -14 Q0 -8 32 -14 Q43 -16 40 -7 C31 43 -28 42 -40 -9Z';
  const circ='M-33 4 Q-33 -23 0 -23 Q32 -23 33 4 Q33 30 0 30 Q-33 30 -33 4Z';
  const shape=u>.69?circ:lip;
  p(shape,'#8f3456',null);
  s();c.clip(paths.get(shape));o(2,28,29,17,'#ff8089');
  if(u<.66)f('M-42 -18 L41 -19 34 -7 Q10 -1 -15 -6 Q-19 10 -26 -6 L-40 -9Z',milk);
  r();line(shape,'#703048',4.6/max(.77,height))
 }
 r();
 // Hair frame.
 for(const d of [-1,1]){
  at(d*178,-80,d*.04*sin(3.3*t+.3),d,1);
  p('M-31 -43 C35 -36 84 32 42 113 Q42 98 34 86 C25 120 -1 168 45 192 Q15 199 0 178 Q5 208 27 212 C-20 230 -42 172 -23 116 Q-6 58 -31 28Z',g(-60,201,'#a7ffd4','#4be8d5','#2fbfc3','#2872a7'));
  f('M-17 39 Q21 54 17 100 Q13 134 7 135 Q9 73 -17 65Z','#46c9c7');
  f('M9 26 Q39 53 22 93 Q28 67 13 52 L8 62Z','#b9ffdf');
  line('M-17 116 Q-39 188 1 209','#62dedd',4);r()
 }
 // Piecey, asymmetric fringe with individual reflected strips.
 p('M-201 -4 C-238 -145 -126 -229 8 -203 Q134 -244 207 -95 Q225 -56 201 -4 L173 -47 Q166 -16 187 0 Q128 2 96 -68 Q100 -29 119 -22 Q82 -21 58 -64 Q50 -96 44 -102 Q35 -29 -47 -18 Q-23 -35 -22 -61 Q-72 -7 -146 -9 Q-128 -22 -126 -41 Q-171 -13 -201 -4Z',g(-205,-3,'#20889e','#51e6cf','#8cfadb','#37c4ce'),ink,6);
 f('M-174 -39 C-172 -120 -84 -166 -38 -154 Q-112 -129 -134 -83 L-130 -104Z','#23b6ba');
 f('M-20 -141 Q32 -177 92 -158 Q118 -143 162 -153 Q132 -187 47 -190 Q-4 -189 -20 -141Z','#198ba3');
 f('M-109 -27 Q-29 -67 -16 -124 Q-2 -79 -30 -55 Q-19 -71 -26 -88 Q-40 -39 -109 -27Z','#b9ffe9');
 f('M-152 -86 Q-129 -122 -67 -131 L-86 -115 Q-57 -126 -42 -121 Q-53 -100 -95 -92 L-93 -99 Q-127 -97 -152 -86Z','#dbffe6');
 f('M71 -129 Q127 -125 162 -91 L140 -94 144 -83 Q92 -92 71 -129Z','#d6ffe5');
 line('M-134 -19 Q-44 -38 -19 -99 M-30 -27 Q43 -68 34 -136 M184 -20 Q107 -53 98 -112','#2498b3',4);
 o(-171,-67,9,7,milk);star(125,-71,8,'#fff',.5);
 // Heart slide and pearl.
 heart(172,-55,32,.27,g(-70,-28,'#ffb380','#ff5767'));
 cookie(141,-26,16,.04);
 // Tilted berry beret with piping and animated sprout.
 at(-39,-170,-.19+.023*cos(t*2.3));
 p('M-165 33 C-210 14 -211 -42 -150 -74 Q-105 -127 -35 -109 Q11 -126 61 -97 Q136 -91 162 -34 C204 5 171 52 137 57 Q24 -11 -165 33Z',g(-105,45,'#ffab70','#ff6862','#e53964','#b53168'),ink,7);
 f('M-185 8 C-198 -36 -153 -31 -155 -65 Q-99 -99 -80 -83 Q-135 -71 -139 -30 Q-131 -36 -115 -35 C-153 -16 -141 1 -185 8Z','#ff9272');
 f('M-57 -95 Q29 -121 58 -87 Q81 -82 93 -64 Q44 -76 33 -74 Q7 -98 -57 -95Z','#ffd093');
 f('M-26 -91 Q-74 -65 -60 -27 Q-69 -64 -26 -91Z','#ca315e');
 line('M58 -93 Q95 -70 93 -52 M-142 -64 Q-128 -85 -102 -88','#b73156',4);
 o(-123,-64,14,6,milk,null,0,-.5);o(-143,-48,6,5,milk);
 p('M-163 15 C-85 -19 74 -16 153 31 L143 58 Q30 3 -160 44Z',g(-5,60,'#6c4276','#492755'),ink,6);
 line('M-155 24 Q-22 -22 145 40','#ffcb56',7);
 for(let i=-2;i<=2;i++){let x=i*47;star(x,15+x*x*.0017+x*.05,7,sun,.33)}
 at(4,-96,.18*sin(t*2.4));
 p('M-3 0 Q-29 7 -43 -32 Q-6 -34 -3 0 M3 -4 Q12 -47 55 -36 Q40 1 3 -4Z','#72edbd',ink,5);
 line('M-5 -7 L-25 -22 M7 -9 Q24 -25 38 -25','#258e8b',3);r();
 cookie(-147,25,44,-.27+.06*sin(3*t));
 o(-105,2,10,10,milk,ink,4);
 r();r();

 // Articulated shoulders, elbow, cuff, hand and thumb.
 for(const d of [-1,1]){
  const wave=d===1?max(hello?max(phase(local,-.25,2.24,.41),phase(local,4.11,6.92,.47)):0,bye&&k===2?smooth(cueTime/.37):0):0;
  const delay=(scene+k)%4===2?.86:0; const cue=!hello&&!bye&&((2*scene+k)%5!==2||k===0)?phase(cueTime-delay,-.11,2.15+.24*sin(scene),.42):0;
  const explain=d===-1?max(cue,hello&&k===2?phase(cueTime,0,2.1,.36):0):0;
  const hi=wave+explain;
  const cheer=d===1?max((play&&k===2?.7:0),pop*.32):0;
  const hand=hi>.45, point=explain>.53&&(k+scene)%3!==1;

  const ex=158+45*hi+6*sin(2*t+d),ey=701-16*hi-6*cheer;
  const wx=ex-16+62*hi+wave*14*sin(t*9.1)-cheer*40;
  const wy=ey+34-139*hi+8*sin(t*3+d)-cheer*80;
  at(400+lean*.48,-bounce*.52,0,d,1);
  // Rounded cap sleeve.
  o(156+20*hi,644,43,72,'#e14262',ink,5,-.52);
  at(126,608,-.24-.36*hi);
  p('M-42 -35 C-16 -64 40 -47 57 -12 C72 5 69 35 59 49 L65 90 Q36 122 -38 89 Q-60 -21 -42 -35Z',g(-40,89,'#ff9b71','#ff565b','#d32e5e'));
  f('M-30 15 Q-14 61 28 55 Q-16 78 -28 60Z','#ee3860');
  line('M-21 -32 Q21 -48 43 -10','#ffcd97',7);r();
  // Puffball sleeve, its shape follows the elbow and wrist.
  const vx=wx-ex,vy=wy-ey;
  at(ex,ey,Math.atan2(vy,vx)+PI/2);
  const u=Math.hypot(vx,vy);
  o(0,-u*.47,59,u*.50+48,g(-u-44,59,milk,'#ffdeb4','#f59599'),ink,6);
  o(-7,-u*.4,50,u*.45+37,g(-u-43,44,'#fffdf2','#ffe1c1'));
  line('M-29 19 Q-22 31 2 32','#f79e8f',5);
  r();
  const wrist=.22*wave+.49*wave*sin(t*9.1+.4)+explain*(point?1.08:.61)+.12*sin(2.9*t+d)-.54*(1-hi);
  at(wx,wy,wrist);
  if(hand){
   if(point){
    p('M-35 -1 C-46 -22 -65 -56 -54 -67 Q-46 -74 -32 -61 L-25 -56 -25 -104 Q-23 -125 -9 -120 Q1 -119 2 -100 L3 -64 Q8 -75 22 -69 Q31 -68 32 -58 Q51 -61 50 -44 Q62 -39 52 -19 L32 6Z',g(-101,0,milk,'#fffcef','#ffccbc'),ink,6);
    line('M3 -62 Q3 -36 18 -40 L25 -45 M32 -58 L29 -46 Q29 -30 48 -37 M-34 -60 Q-4 -44 -11 -29 Q-15 -24 -28 -34','#b6606c',4)
   }else{
    p('M-30 5 C-48 -10 -74 -42 -63 -55 Q-55 -64 -36 -46 L-41 -87 Q-43 -101 -33 -104 Q-18 -106 -14 -71 L-13 -101 Q-13 -117 0 -115 Q12 -114 11 -99 L11 -75 Q18 -107 31 -101 Q42 -96 31 -61 Q46 -84 55 -77 C66 -70 45 -41 45 -22 Q43 -4 29 5Z',g(-104,5,milk,'#fff9e8','#ffc4b8'),ink,6);
    line('M-36 -46 Q-19 -41 -14 -25 M-18 -44 Q4 -56 20 -47','#eea091',4);
    heart(2,-28,13,.19,'#ff7575');
   }
  }else{
   p('M-39 11 C-55 -9 -49 -43 -28 -50 Q-18 -64 0 -55 Q15 -62 28 -51 Q42 -53 48 -34 Q58 -6 34 12Z',g(-50,13,milk,'#ffe4c6','#ffa9a1'),ink,6);
   line('M-28 -48 L-23 -33 M0 -55 L4 -37 M28 -50 L29 -34','#e5a07e',4);
   p('M-39 2 Q-61 -26 -37 -35 Q-22 -40 -11 -27 Q-6 -16 -31 -10',milk,ink,5)
  }
  p('M-44 0 Q0 12 44 -2 Q57 17 41 34 Q-6 49 -44 35 Q-54 14 -44 0Z',g(0,40,'#594c8c','#41265d'),ink,5);
  line('M-42 12 Q0 25 43 10',sun,6);star(14,23,10,milk);
  r();r()
 }
 r();
}
if(typeof module!=='undefined'&&module.exports)module.exports=drawLulu;
if(root)root.drawLulu=drawLulu;
})(typeof window!=='undefined'?window:null);
