"""
马来棕榈油套利数据 · 逐日取价与利润/月差计算（马来棕榈油专用）
口径：
  棕榈 N 月船期 = 马盘 FCPO N 月 + 内盘 P (N+1) 月（N=12 时内盘为次年1月）
  利润(d) = P(d) - 1.09*1.09 * FCPO(d) * MYR/CNY(d)
  主力月对应：12/1/2/3→05，4/5/6/7→09，8/9/10/11→01
  马盘月差：1/2/3/4→05，5/6/7/8→09，9/10/11/12→01，月差=FCPO(M)-FCPO(基准)，MYR/吨
  取价范围：两合约共同上市的全部交易日；马盘命中 data/palm_1500.csv 的用15:00价，否则回退日线close
  横轴内部坐标 x = 距交割月15日的天数（历年对齐），图上标签显示具体月/日
"""
import csv, os, json, sys
from datetime import date, datetime, timedelta, timezone

CN_TZ = timezone(timedelta(hours=8))
def now_cn():
    return datetime.now(CN_TZ)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CD = os.path.join(BASE, 'data', 'contracts')
FX = os.path.join(BASE, 'data', 'fx')

def load_contract(sym):
    p = os.path.join(CD, sym + '.csv')
    if not os.path.exists(p): return {}
    with open(p, encoding='utf-8') as f:
        return {r['date']: float(r['close']) for r in csv.DictReader(f) if r['close']}

def load_fx(name):
    with open(os.path.join(FX, name + '.csv'), encoding='utf-8') as f:
        return {r['date']: float(r[name]) for r in csv.DictReader(f) if r[name]}

FX_MYR = load_fx('MYRCNY')
def fx_on(d, tbl):
    if d in tbl: return tbl[d]
    prev = [k for k in tbl if k <= d]
    return tbl[max(prev)] if prev else None

CACHE = {}
def contract(sym):
    if sym not in CACHE: CACHE[sym] = load_contract(sym)
    return CACHE[sym]

# 马盘 15:00 时点价覆盖表（每日由 fetch_palm_1500.py 累积）
P1500 = {}
_p1500 = os.path.join(BASE, 'data', 'palm_1500.csv')
if os.path.exists(_p1500):
    with open(_p1500, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get('date') and r.get('symbol') and r.get('price_1500'):
                try: P1500[(r['date'], r['symbol'])] = float(r['price_1500'])
                except: pass
def palm_px(sym, d, default):
    return P1500.get((d, sym), default)

def cc(prefix, y, m):
    return f'{prefix}{y % 100:02d}{m:02d}'
def shift_ym(y, m, delta):
    tot = y * 12 + (m - 1) + delta
    return tot // 12, tot % 12 + 1
def dd(d):
    y, m, day = map(int, d.split('-')); return date(y, m, day)

YMAX = now_cn().year + 1
out = {'palm': {}, 'palm_main': {}, 'palm_spread': {}}

# ---- 棕榈：N 月船期 = 马盘 FCPO{N} + 内盘 P{N+1} ----
palm_rows = []
for N in range(1, 13):
    series = []
    for Y in range(2019, YMAX + 1):
        iy, im = shift_ym(Y, N, 1)
        A = contract(cc('FCPO', Y, N))
        B = contract(cc('P', iy, im))
        common = sorted(set(A) & set(B))
        if not common: continue
        base = date(Y, N, 15)
        pts = []
        for d in common:
            x = (dd(d) - base).days
            fx = fx_on(d, FX_MYR)
            if fx is None: continue
            apx = palm_px(cc('FCPO', Y, N), d, A[d])
            profit = B[d] - 1.09 * 1.09 * apx * fx
            pts.append([x, d, round(apx, 2), round(B[d], 2), round(fx, 4), round(profit, 2)])
        if pts:
            series.append(dict(year=Y, fcpo=cc('FCPO', Y, N), p=cc('P', iy, im),
                               base=base.isoformat(), n=len(pts), pts=pts))
            for x, d, fcp, p, fx, profit in pts:
                palm_rows.append(dict(shipping=N, year=Y, date=d, x=x, fcpo=fcp, p=p, fx=fx, profit=profit))
    out['palm'][str(N)] = series

with open(os.path.join(BASE, 'data', 'palm_shipping_daily.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['shipping', 'year', 'date', 'x', 'fcpo', 'p', 'fx', 'profit']); w.writeheader(); w.writerows(palm_rows)
print('palm daily rows', len(palm_rows))

# ---- 棕榈·主力月对应 ----
def main_inner(y, m):
    if m == 12: return (y + 1, 5)
    if m in (1, 2, 3): return (y, 5)
    if m in (4, 5, 6, 7): return (y, 9)
    return (y + 1, 1)

palm_main_rows = []
for M in range(1, 13):
    series = []
    for Y in range(2019, YMAX + 1):
        iy, im = main_inner(Y, M)
        A = contract(cc('FCPO', Y, M))
        B = contract(cc('P', iy, im))
        common = sorted(set(A) & set(B))
        if not common: continue
        base = date(Y, M, 15)
        pts = []
        for d in common:
            x = (dd(d) - base).days
            fx = fx_on(d, FX_MYR)
            if fx is None: continue
            apx = palm_px(cc('FCPO', Y, M), d, A[d])
            profit = B[d] - 1.09 * 1.09 * apx * fx
            pts.append([x, d, round(apx, 2), round(B[d], 2), round(fx, 4), round(profit, 2)])
        if pts:
            series.append(dict(year=Y, fcpo=cc('FCPO', Y, M), p=cc('P', iy, im),
                               base=base.isoformat(), n=len(pts), pts=pts))
            for x, d, fcp, p, fx, profit in pts:
                palm_main_rows.append(dict(fcpo_month=M, dom_month=im, year=Y, date=d, x=x,
                                           fcpo=fcp, p=p, fx=fx, profit=profit))
    out['palm_main'][str(M)] = series

with open(os.path.join(BASE, 'data', 'palm_main_daily.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['fcpo_month', 'dom_month', 'year', 'date', 'x', 'fcpo', 'p', 'fx', 'profit']); w.writeheader(); w.writerows(palm_main_rows)
print('palm_main daily rows', len(palm_main_rows))

# ---- 马盘月差：M 月对主力基准月(05/09/01)，MYR/吨 ----
def spread_base(y, m):
    if m <= 4: return (y, 5)
    if m <= 8: return (y, 9)
    return (y + 1, 1)

spread_rows = []
for M in range(1, 13):
    series = []
    for Y in range(2019, YMAX + 1):
        by, bm = spread_base(Y, M)
        A = contract(cc('FCPO', Y, M))
        B = contract(cc('FCPO', by, bm))
        common = sorted(set(A) & set(B))
        if not common: continue
        base = date(Y, M, 15)
        pts = []
        for d in common:
            x = (dd(d) - base).days
            apx = palm_px(cc('FCPO', Y, M), d, A[d])
            bpx = palm_px(cc('FCPO', by, bm), d, B[d])
            sp = round(apx - bpx, 2)
            pts.append([x, d, round(apx, 2), round(bpx, 2), sp])
        if pts:
            series.append(dict(year=Y, a=cc('FCPO', Y, M), b=cc('FCPO', by, bm),
                               base=base.isoformat(), n=len(pts), pts=pts))
            for x, d, apx, bpx, sp in pts:
                spread_rows.append(dict(fcpo_month=M, base_month=bm, year=Y, date=d, x=x,
                                        a=apx, b=bpx, spread=sp))
    out['palm_spread'][str(M)] = series

with open(os.path.join(BASE, 'data', 'palm_spread_daily.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['fcpo_month', 'base_month', 'year', 'date', 'x', 'a', 'b', 'spread']); w.writeheader(); w.writerows(spread_rows)
print('palm_spread daily rows', len(spread_rows))

if not any(out.values()) or sum(len(v) for v in out.values()) == 0:
    print('[错误] 计算结果为空，拒绝写出 seasonality.json', file=sys.stderr)
    sys.exit(4)
json.dump(out, open(os.path.join(BASE, 'data', 'seasonality.json'), 'w', encoding='utf-8'), ensure_ascii=False)
