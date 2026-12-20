"""1200x630 share card: one HTML layout, drawn in CSS/SVG. Used by og_images.py.

window.draw(data) fills the card, shrinks text until it fits and returns a list
of layout problems (empty list = no overflow, no overlap).
"""

# Lucide-style stroke icons, 24x24.
ICONS = {
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V4H8v3M2 13h20"/>',
    "file-text": '<path d="M14 2H6v20h12V6zM14 2v4h4M9 13h6M9 17h6"/>',
    "trophy": '<path d="M7 3h10v6a5 5 0 0 1-10 0zM7 5H3c0 4 2 5 4 5M17 5h4c0 4-2 5-4 5M12 14v4M8 21h8M9 21l1-3h4l1 3"/>',
    "id-card": '<rect x="2" y="5" width="20" height="14" rx="2"/><circle cx="8" cy="11" r="2"/><path d="M5 16c1-3 5-3 6 0M14 10h5M14 14h4"/>',
    "file-check": '<path d="M14 2H6v20h12V6zM14 2v4h4M9 14l2 2 4-4"/>',
    "graduation-cap": '<path d="M2 9l10-5 10 5-10 5zM6 11v5c3 3 9 3 12 0v-5M22 9v6"/>',
    "book-open": '<path d="M12 6C9 3 5 4 3 5v14c2-1 6-2 9 1 3-3 7-2 9-1V5c-2-1-6-2-9 1zM12 6v14"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4"/>',
    "landmark": '<path d="M3 9l9-6 9 6zM5 10v8M10 10v8M14 10v8M19 10v8M3 21h18"/>',
    "map": '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14"/>',
    "grid": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
}

HTML = r"""<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:N;src:url(data:font/ttf;base64,__FONT__);font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1200px;height:630px;overflow:hidden;font-family:N,sans-serif;font-weight:700;color:#0A1F4D;
 background:linear-gradient(180deg,#EAF3FF,#fff)}
.a{position:absolute}
svg{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
#logo{left:24px;top:22px;height:74px;width:74px;border-radius:14px}
#brand{left:112px;top:22px;font-size:36px;line-height:44px;color:var(--main)}
#site{left:112px;top:66px;font-size:21px;color:#D4141C}
#pill{right:24px;top:30px;max-width:520px;height:64px;padding:0 26px;border-radius:32px;background:var(--main);
 color:#fff;display:flex;align-items:center;gap:12px;font-size:24px;white-space:nowrap}
#pill svg{width:30px;height:30px;color:var(--accent)}
#title{left:24px;top:128px;width:826px;height:172px;border-radius:22px;background:var(--main);color:#fff;
 padding:8px 26px;display:flex;flex-direction:column;justify-content:center;overflow:hidden}
#t{line-height:1.3;overflow-wrap:anywhere}
#t b{color:var(--yellow)}
#banner{left:24px;top:310px;width:736px;height:82px;border-radius:18px;background:var(--accent);
 display:flex;align-items:center;padding:0 26px;overflow:hidden;white-space:nowrap;color:#0A1F4D;
 text-shadow:0 0 6px #fff,0 0 6px #fff}
#banner span{line-height:1.3}
#banner em{font-style:normal;color:#C1121A}
.row{display:flex;gap:14px}
#chips{left:24px;top:404px;width:826px;height:82px;justify-content:center}
.chip{flex:1;min-width:0;background:#fff;border:2px solid #cfdcf5;border-radius:16px;display:flex;
 align-items:center;gap:10px;padding:0 12px}
.chip i{flex:none;width:44px;height:44px;border-radius:22px;background:var(--main);color:#fff;
 display:flex;align-items:center;justify-content:center}
.chip svg{width:24px;height:24px}
.chip div{min-width:0}
.chip small{display:block;font-size:17px;line-height:22px;color:#52618a}
.chip p{line-height:32px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#checks{left:24px;top:498px;width:400px;height:66px;border:2px dashed var(--main);border-radius:14px;
 padding:3px 14px;font-size:19px;line-height:28px;display:flex;flex-direction:column;justify-content:center}
#checks div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#cta{left:438px;top:498px;width:412px;height:66px;border-radius:33px;background:#D4141C;color:#fff;padding:0 20px;
 display:flex;align-items:center;justify-content:center;white-space:nowrap;overflow:hidden}
#items{left:24px;top:404px;width:826px;height:160px;display:flex;flex-direction:column;gap:8px}
#items div{height:48px;flex:none;background:#fff;border:2px solid #cfdcf5;border-left:10px solid var(--accent);
 border-radius:12px;padding:0 16px;font-size:23px;line-height:44px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#who{right:24px;bottom:56px;height:456px;max-width:300px;object-fit:contain;object-position:bottom}
#halo{left:880px;top:200px;width:300px;height:300px;border-radius:50%;background:var(--accent);opacity:.22}
#foot{left:0;bottom:0;width:1200px;height:56px;background:#0B2A6F;color:#fff;display:flex;align-items:center;
 justify-content:center;gap:18px;font-size:23px}
#foot b{color:#FFE600}
</style>
<div class="a" id="halo"></div>
<img class="a" id="logo"><div class="a" id="brand">Top Sarkari Jobs</div><div class="a" id="site">www.topsarkarijobs.com</div>
<div class="a" id="pill"></div>
<div class="a" id="title"><div id="t"></div></div>
<div class="a" id="banner"><span></span></div>
<div class="a row" id="chips"></div>
<div class="a" id="items"></div>
<div class="a" id="checks"></div>
<div class="a" id="cta"></div>
<img class="a" id="who">
<div class="a" id="foot"><b>www.topsarkarijobs.com</b>|<span>सरकारी नौकरी की भरोसेमंद वेबसाइट</span></div>
<script>
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const num=s=>esc(s).replace(/(\d[\d,]*\+?)/,'<em>$1</em>');
const svg=n=>'<svg viewBox="0 0 24 24">'+ICONS[n]+'</svg>';
function fit(el,max,min,over){let s=max;el.style.fontSize=s+'px';while(s>min&&over()){s-=2;el.style.fontSize=s+'px';}}
window.draw=async d=>{
  const r=document.documentElement.style;
  r.setProperty('--main',d.main);r.setProperty('--accent',d.accent);r.setProperty('--yellow','#FFE600');
  $('#logo').src=d.logo;$('#who').src=d.who;
  $('#pill').innerHTML=svg(d.icon)+'<span>'+esc(d.label)+'</span>';
  const words=d.title.split(/\s+/);const cut=Math.ceil(words.length*.55);
  const t=$('#t'),box=$('#title');
  const paint=w=>{const c=Math.ceil(w.length*.55);t.innerHTML=esc(w.slice(0,c).join(' '))+' <b>'+esc(w.slice(c).join(' '))+'</b>';};
  paint(words);
  const tall=()=>t.offsetHeight>box.clientHeight-16;
  fit(t,64,34,tall);
  let w=words.slice();while(tall()&&w.length>3){w.pop();paint(w.concat('…'));}
  const b=$('#banner');b.style.display=d.banner?'flex':'none';
  b.firstChild.innerHTML=num(d.banner||'');
  fit(b,54,26,()=>b.firstChild.offsetWidth>b.clientWidth-52);
  // A line that cannot fit is left out rather than cut off.
  if(d.banner&&b.firstChild.offsetWidth>b.clientWidth-40){b.style.display='none';d.banner='';}
  const chips=d.items.length?[]:d.chips;
  $('#chips').innerHTML=chips.map(c=>'<div class="chip"><i>'+svg(c[0])+'</i><div><small>'+esc(c[1])+'</small><p>'+esc(c[2])+'</p></div></div>').join('');
  document.querySelectorAll('.chip p').forEach(p=>fit(p,26,19,()=>p.scrollWidth>p.clientWidth));
  $('#items').innerHTML=d.items.map(i=>'<div>'+esc(i)+'</div>').join('');
  $('#items').style.display=d.items.length?'flex':'none';
  const listing=d.items.length>0;
  $('#checks').style.display=(!listing&&d.checks.length)?'flex':'none';
  $('#checks').innerHTML=d.checks.map(c=>'<div>✓ '+esc(c)+'</div>').join('');
  const cta=$('#cta');cta.textContent=d.cta+'  →';
  // Listing cards keep three item rows, so the button moves into the banner row.
  Object.assign(cta.style,listing?{left:'480px',top:'318px',width:'370px'}
    :d.checks.length?{left:'438px',top:'498px',width:'412px'}:{left:'231px',top:'498px',width:'412px'});
  b.style.width=listing?'442px':'736px';
  if(listing)fit(b,44,22,()=>b.firstChild.offsetWidth>b.clientWidth-52);
  fit(cta,28,17,()=>cta.scrollWidth>cta.clientWidth);
  await Promise.all([document.fonts.ready,$('#who').decode(),$('#logo').decode()]);
  const bad=[];
  if(tall())bad.push('title');
  if(b.firstChild.offsetWidth>b.clientWidth-40&&d.banner)bad.push('banner');
  if(cta.scrollWidth>cta.clientWidth)bad.push('cta');
  const who=$('#who').getBoundingClientRect();
  for(const s of ['#title','#banner','#chips .chip','#items div','#checks','#cta','#pill']){
    for(const e of document.querySelectorAll(s)){const a=e.getBoundingClientRect();
      if(a.width&&a.right>who.left&&a.left<who.right&&a.bottom>who.top&&a.top<who.bottom)bad.push('overlap '+s);}}
  if($('#pill').getBoundingClientRect().left<$('#brand').getBoundingClientRect().left+340)bad.push('pill');
  return bad;
};
</script>"""
