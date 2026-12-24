const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
// Only inert PNG bytes or a small drawing vocabulary. Never insert user SVG.
function imageURI(f){
 const reject=()=>{throw Error('配图无效，请核对图注、图源、坐标和文件格式。')};
 const label=(s,n=500)=>typeof s==='string'&&s.trim()&&[...s.trim()].length<=n;
 const num=(v,max,min=0)=>Number.isInteger(v)&&v>=min&&v<=max;
 if(!f||![f.caption,f.alt,f.source].every(s=>label(s)))reject();
 if('png' in f){
  if(Object.keys(f).length!==4||typeof f.png!=='string'||f.png.length>1600000||
     !/^iVBORw0KGgoAAAANSUhEUg[A-Za-z0-9+/]+=*$/.test(f.png))reject();
  const b=atob(f.png),u=i=>b.charCodeAt(i)*16777216+b.charCodeAt(i+1)*65536+b.charCodeAt(i+2)*256+b.charCodeAt(i+3);
  if(!num(u(16),4096,1)||!num(u(20),4096,1)||u(16)*u(20)>8000000||
    !b.endsWith('\x00\x00\x00\x00IEND\xae\x42\x60\x82'))reject();
  return 'data:image/png;base64,'+f.png;
 }
 const {height:h,marks}=f;
 if(Object.keys(f).length!==5||!num(h,1000,100)||!Array.isArray(marks)||!num(marks.length,500,2))reject();
 const parts=marks.map(m=>{
  if(!Array.isArray(m))reject();
  const [k,x,y,a,b,c]=m,color=m.at(-1);
  if(!num(x,800)||!num(y,h)||typeof color!=='string'||!/^#[a-f0-9]{6}$/i.test(color))reject();
  if(k==='text'&&m.length===7&&num(a,56,14)&&['start','middle','end'].includes(b)&&label(c,80))
   return '<text x="'+x+'" y="'+y+'" fill="'+color+'" font-size="'+a+'" text-anchor="'+b+'">'+esc(c)+'</text>';
  if(k==='dot'&&m.length===5&&num(a,80,1))return '<circle cx="'+x+'" cy="'+y+'" r="'+a+'" fill="'+color+'"/>';
  if(k==='box'&&m.length===6&&num(a,800-x,1)&&num(b,h-y,1))
   return '<rect x="'+x+'" y="'+y+'" width="'+a+'" height="'+b+'" rx="'+Math.min(7,a/2,b/2)+'" fill="'+color+'"/>';
  if(k==='line'&&m.length===7&&num(a,800)&&num(b,h)&&num(c,24,1))
   return '<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+color+'" stroke-width="'+c+'"/>';
  reject()
 });
 return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="'+h+'" viewBox="0 0 800 '+h+'" font-family="Arial, Noto Sans CJK SC, Microsoft YaHei, sans-serif">'+parts.join('')+'</svg>');
}

const figures=lecture.sections.flatMap(s=>s.figures||[]);
document.querySelector('main').innerHTML=lecture.sections.map(s=>'<section><h2>'+esc(s.heading)+'</h2><p>'+esc(s.body)+'</p>'+(s.figures||[]).map(f=>'<figure><img src="'+esc(imageURI(f))+'" alt="'+esc(f.alt)+'"><figcaption>'+esc(f.caption)+'<br>'+esc(f.source)+'</figcaption></figure>').join('')+'</section>').join('');
Promise.all([...document.images].map(i=>i.decode())).then(()=>document.title='OK '+document.images.length+' / '+figures.length).catch(()=>document.title='ERROR');
