"""生成马来棕榈油套利数据面板 index.html（物流/套保/月差三区），只要图，图例可点按显隐，横轴显示具体月日"""
import json, os, sys
from datetime import date, datetime, timedelta, timezone
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open(os.path.join(BASE,'data','seasonality.json'),encoding='utf-8'))
CN_TZ=timezone(timedelta(hours=8))
def now_cn(): return datetime.now(CN_TZ)
# 正在更新的最新年固定红色；其余年份用高区分度非红色板（去除红/粉红系）
RED='#E53935'
PALETTE=['#0072B2','#009E73','#E69F00','#56B4E9','#7B2CBF','#008B8B','#8C564B','#4B0082','#6A3D9A','#B8860B','#2E7D32','#1565C0']
# 更新日期取数据实际覆盖的最新交易日，避免"页面显示今天但数据仍是旧日期"
_dates=[p[1] for grp in d.values() for series in grp.values() for s in series
        for p in s.get('pts',[]) if len(p)>1 and p[1]]
if not _dates:
    print('[错误] seasonality.json 无任何图表数据，拒绝渲染空壳页面',file=sys.stderr)
    sys.exit(5)
UPDATE_DATE=max(_dates)

def build_series(series,val_idx):
    """每张图：年份最大的那条（进行中活线）固定红色，其余用高区分度非红色板"""
    valid=[]
    for s in series:
        pts=sorted([[p[0],p[val_idx]] for p in s['pts'] if p[val_idx] is not None])
        if len(pts)>=2: valid.append((s['year'],pts))
    if not valid: return []
    maxyear=max(y for y,_ in valid)
    others=sorted(y for y,_ in valid if y!=maxyear)
    color_of={y:PALETTE[i%len(PALETTE)] for i,y in enumerate(others)}
    color_of[maxyear]=RED
    return [dict(year=y,color=color_of[y],n=len(pts),pts=pts) for y,pts in valid]

def page(fname,page_title,page_sub,sections,cols=3,nav_labels=None):
    """sections: list of dict(title, sub, charts); nav_labels: 顶部一级标题按钮文案(与sections一一对应)"""
    payload=[]
    sec_html=''
    nav_html=''
    if nav_labels:
        nav_html='<div class="nav">'+''.join(
            f'<button data-go="sec{si}">{lab}</button>' for si,lab in enumerate(nav_labels)
        )+'</div>'
    for si,sec in enumerate(sections):
        charts=[dict(title=c['title'],sub=c.get('sub',''),base=c['base'],
                     series=c['series'],raw=c['raw'],leg=c.get('leg',None),
                     unit=c.get('unit','元/吨')) for c in sec['charts']]
        payload.append(dict(grid=f'grid{si}',charts=charts))
        sec_html+=(f'<div class="sec" id="sec{si}"><div class="sechd">'
                   f'<h2>{sec["title"]}</h2><button class="backtop">↑ 返回顶部</button></div>'
                   f'<p class="sub">{sec.get("sub","")}</p><div class="grid" id="grid{si}"></div></div>')
    html=r'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>__TITLE__</title><style>
*{box-sizing:border-box}
body{margin:0;padding:18px;background:#fff;color:#222;font-family:-apple-system,"PingFang SC",sans-serif;font-size:13px}
.updated{font-size:12px;color:#666;background:#f4f6f8;border:1px solid #e2e6ea;border-radius:4px;display:inline-block;padding:3px 10px;margin:0 0 10px;font-weight:600}
h1{font-size:20px;margin:0 0 4px;font-weight:600}
.nav{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 20px}
.nav button{font:inherit;font-size:13px;font-weight:600;padding:8px 16px;border:1px solid #d0d6dc;background:#f7f9fb;color:#333;border-radius:5px;cursor:pointer}
.nav button:hover{background:#eef2f6;border-color:#E53935;color:#C62828}
.sechd{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:3px}
h2{font-size:15px;margin:0;font-weight:600;padding-left:8px;border-left:3px solid #E53935}
.backtop{font:inherit;font-size:11px;padding:3px 10px;border:1px solid #d0d6dc;background:#fff;color:#666;border-radius:4px;cursor:pointer;white-space:nowrap}
.backtop:hover{background:#f4f6f8;color:#222}
.sub{color:#888;font-size:12px;margin:0 0 14px}
.sec{margin-bottom:30px;scroll-margin-top:14px}
.grid{display:grid;grid-template-columns:repeat(__COLS__,1fr);gap:16px}
.card{border:1px solid #e2e6ea;border-radius:6px;padding:10px 12px;background:#fff}
.ct{font-size:13px;font-weight:600;margin:0 0 2px}
.cs{color:#999;font-size:11px;margin:0 0 6px}
.legend{display:flex;gap:6px;flex-wrap:wrap;font-size:10px;margin:4px 0 0}
.lg{display:flex;align-items:center;gap:3px;cursor:pointer;user-select:none;padding:1px 4px;border-radius:3px;border:1px solid transparent}
.lg:hover{background:#f4f6f8}
.lg.off{opacity:.35;text-decoration:line-through}
.lg i{width:9px;height:9px;border-radius:1px;display:inline-block}
svg{width:100%;display:block}
.tip{position:fixed;pointer-events:none;background:#222;color:#fff;padding:6px 9px;border-radius:5px;font-size:11px;line-height:1.5;display:none;z-index:99}
</style></head><body><div class="wrap" id="top">
<div class="updated">更新日期：__UPDATED__</div>
<h1>__TITLE__</h1><p class="sub">__PAGESUB__</p>
__NAV__
__SECTIONS__
</div><div class="tip" id="tip"></div>
<script>
const SECTIONS=__DATA__;
const tip=document.getElementById('tip');
document.querySelectorAll('.nav button[data-go]').forEach(b=>b.addEventListener('click',()=>{
  const el=document.getElementById(b.dataset.go);if(el)el.scrollIntoView({behavior:'smooth',block:'start'});
}));
document.querySelectorAll('.backtop').forEach(b=>b.addEventListener('click',()=>window.scrollTo({top:0,behavior:'smooth'})));
function mdOf(baseISO,x){
  const dt=new Date(baseISO+'T00:00:00Z');
  dt.setUTCDate(dt.getUTCDate()+Math.round(x));
  return (dt.getUTCMonth()+1)+'/'+dt.getUTCDate();
}
function drawOne(c){
  const W=460,H=270,L=48,R=10,T=10,B=30,pw=W-L-R,ph=H-T-B;
  const series=c.series;
  let all=[];series.forEach(s=>s.pts.forEach(p=>all.push(p[1])));
  let vmin=Math.min(...all,0),vmax=Math.max(...all,0);
  const pad=(vmax-vmin)*0.07||1;vmin-=pad;vmax+=pad;
  const xs=series.flatMap(s=>s.pts.map(p=>p[0]));
  let xmin=Math.min(...xs),xmax=Math.max(...xs);if(xmax==xmin)xmax=xmin+1;
  const X=v=>L+(v-xmin)*pw/(xmax-xmin),Y=v=>T+ph-(v-vmin)*ph/(vmax-vmin);
  let g='';
  const step=(vmax-vmin)>4000?1000:(vmax-vmin)>2000?500:(vmax-vmin)>1000?200:100;
  for(let k=Math.floor(vmin/step)*step;k<=vmax;k+=step){
    const gy=Y(k);g+=`<line x1="${L}" y1="${gy}" x2="${W-R}" y2="${gy}" stroke="${Math.abs(k)<1e-9?'#888':'#eef0f2'}" stroke-width="${Math.abs(k)<1e-9?1.1:1}"/>`;
    g+=`<text x="${L-6}" y="${gy+3}" text-anchor="end" font-size="10" fill="#888">${k}</text>`;
  }
  for(let i=0;i<=5;i++){
    const xv=xmin+(xmax-xmin)*i/5,px=X(xv);
    const anchor=i===0?'start':(i===5?'end':'middle');
    g+=`<text x="${px}" y="${H-B+16}" text-anchor="${anchor}" font-size="10" fill="#888">${mdOf(c.base,xv)}</text>`;
  }
  let lines='';
  series.forEach((s,si)=>{
    let grp=`<g class="ser" data-s="${si}">`;
    const path='M'+s.pts.map(p=>X(p[0]).toFixed(1)+','+Y(p[1]).toFixed(1)).join(' L');
    grp+=`<path d="${path}" fill="none" stroke="${s.color}" stroke-width="1.6" stroke-linejoin="round" opacity="0.9"/>`;
    s.pts.forEach((p,pi)=>{
      grp+=`<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="2.2" fill="${s.color}" data-s="${si}" data-p="${pi}"/>`;
    });
    grp+='</g>';
    lines+=grp;
  });
  const overlay=`<line class="cross" y1="${T}" y2="${T+ph}" stroke="#555" stroke-width="1" stroke-dasharray="3,2" pointer-events="none" style="display:none"/>`+
    `<g class="hi" pointer-events="none" style="display:none"></g>`+
    `<rect class="hit" x="${L}" y="${T}" width="${pw}" height="${ph}" fill="transparent" style="cursor:crosshair"/>`;
  const card=document.createElement('div');card.className='card';
  card.innerHTML=`<div class="ct">${c.title}</div>`+(c.sub?`<div class="cs">${c.sub}</div>`:'')+
    `<svg viewBox="0 0 ${W} ${H}">${g+lines+overlay}</svg>`+
    `<div class="legend">${series.map((s,si)=>`<span class="lg" data-s="${si}"><i style="background:${s.color}"></i>${s.year}</span>`).join('')}</div>`;
  const svg=card.querySelector('svg');
  const cross=svg.querySelector('.cross'),hi=svg.querySelector('.hi'),hit=svg.querySelector('.hit');
  hit.addEventListener('mousemove',e=>{
    const rect=svg.getBoundingClientRect();
    const vx=(e.clientX-rect.left)/rect.width*W;
    const xval=Math.max(xmin,Math.min(xmax,xmin+(vx-L)/pw*(xmax-xmin)));
    const cx=X(xval);
    cross.setAttribute('x1',cx);cross.setAttribute('x2',cx);cross.style.display='';
    let best=null,bestDist=1e9,rows=[],dots='';
    series.forEach((s,si)=>{
      if(svg.querySelector(`.ser[data-s="${si}"]`).style.display==='none')return;
      let bp=s.pts[0],bd=Math.abs(bp[0]-xval);
      for(const p of s.pts){const d=Math.abs(p[0]-xval);if(d<bd){bd=d;bp=p;}}
      const rawS=(c.raw||[]).find(r=>r.year==s.year);
      const rp=rawS?rawS.pts.find(q=>q[0]==bp[0]):null;
      dots+=`<circle cx="${X(bp[0]).toFixed(1)}" cy="${Y(bp[1]).toFixed(1)}" r="3.6" fill="${s.color}" stroke="#fff" stroke-width="1.2"/>`;
      rows.push({year:s.year,color:s.color,date:rp?rp[1]:'',profit:bp[1],rp});
      if(bd<bestDist){bestDist=bd;best={rp};}
    });
    hi.innerHTML=dots;hi.style.display='';
    let txt=`<b>${mdOf(c.base,xval)}</b> · 距交割 ${Math.round(xval)}天`;
    rows.sort((a,b)=>b.year-a.year).forEach(r=>{
      txt+=`<br><span style="color:${r.color}">●</span> ${r.year}年 ${r.date} <b>${r.profit} ${c.unit||'元/吨'}</b>`;
    });
    if(best&&best.rp){const rp=best.rp;
      const lg=c.leg||['外盘','内盘','汇率'];
      txt+=`<br>──<br>${lg[0]} ${rp[2]} · ${lg[1]} ${rp[3]} · ${lg[2]} ${rp[4]}`;
      }
    tip.innerHTML=txt;tip.style.display='block';
    tip.style.left=Math.min(e.clientX+14,window.innerWidth-250)+'px';
    tip.style.top=(e.clientY+14)+'px';
  });
  hit.addEventListener('mouseleave',()=>{cross.style.display='none';hi.style.display='none';tip.style.display='none';});
  card.querySelectorAll('.lg').forEach(lg=>lg.addEventListener('click',()=>{
    const si=lg.dataset.s,grp=svg.querySelector(`.ser[data-s="${si}"]`);
    const hidden=grp.style.display==='none';
    grp.style.display=hidden?'':'none';
    lg.classList.toggle('off',!hidden);
  }));
  return card;
}
SECTIONS.forEach(sec=>sec.charts.forEach(c=>document.getElementById(sec.grid).appendChild(drawOne(c))));
</script></body></html>'''
    html=html.replace('__DATA__',json.dumps(payload,ensure_ascii=False))
    html=html.replace('__COLS__',str(cols))
    html=html.replace('__TITLE__',page_title).replace('__PAGESUB__',page_sub).replace('__UPDATED__',UPDATE_DATE)
    html=html.replace('__NAV__',nav_html)
    html=html.replace('__SECTIONS__',sec_html)
    out=os.path.join(BASE,fname)
    with open(out,'w',encoding='utf-8') as f: f.write(html)
    print('written',out,'sections',len(sections),'bytes',len(html))

# ---- 棕榈 ----
COMMON_SUB='两合约共同上市期逐日取 15:00 价 · 每年一条逐日曲线 · 红色为正在更新的最新船期 · 点年份可显隐 · 横轴为具体月/日 · 元/吨'
# 分区1：按船期（物流习惯）
sec1=[]
for N in range(1,13):
    series=d['palm'][str(N)]; vis=build_series(series,5)
    im=1 if N==12 else N+1
    im_lab='次年1月' if N==12 else f'{im}月'
    base=series[-1]['base'] if series else '2026-01-01'
    sec1.append(dict(title=f'{N}月船期进口利润（马盘{N}月对内盘{im_lab}）',
        sub='P − 1.09²×FCPO×MYR/CNY ｜ 共同上市期逐日取价',
        base=base,series=vis,raw=series))
# 分区2：按主力月对应（套保习惯）
sec2=[]
for M in range(1,13):
    series=d['palm_main'][str(M)]; vis=build_series(series,5)
    if not series: continue
    im=series[-1]['p'][3:5]  # 内盘主力月 05/09/01（如 P2705 -> 05）
    base=series[-1]['base']
    sec2.append(dict(title=f'{M}月马盘对{im}内盘进口利润',
        sub=f'P({im}) − 1.09²×FCPO({M})×MYR/CNY ｜ 共同上市期逐日取价',
        base=base,series=vis,raw=series))
# 分区3：马盘月差（M月对主力基准月 05/09/01）
sec3=[]
bm_of=lambda m: 5 if m<=4 else (9 if m<=8 else 1)
for M in range(1,13):
    series=d['palm_spread'][str(M)]
    vis=build_series(series,4)
    if not series: continue
    bm=bm_of(M)
    base=series[-1]['base']
    sec3.append(dict(title=f'{M}月马盘对{bm:02d}月差（FCPO{M}月−FCPO{bm:02d}）',
        sub=f'FCPO({M}) − FCPO({bm:02d}) ｜ 共同上市期逐日取价 ｜ MYR/吨',
        base=base,series=vis,raw=series,leg=['M月','基准月','月差'],unit='MYR/吨'))

page('index.html','马来棕榈油套利数据面板',COMMON_SUB,[
    dict(title='棕榈进口利润（按物流习惯排列）',
         sub='马盘 N 月对内盘 N+1 月（按船期/物流月排列）',charts=sec1),
    dict(title='棕榈进口利润（按套保习惯排列）',
         sub='12–3月马盘→05内盘，4–7月马盘→09内盘，8–11月马盘→01内盘',charts=sec2),
    dict(title='马盘月差',
         sub='1–4月对05，5–8月对09，9–12月对01；MYR/吨',charts=sec3),
],cols=3,nav_labels=['棕榈进口利润（按物流习惯排列）','棕榈进口利润（按套保习惯排列）','马盘月差'])
