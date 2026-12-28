"""产物完整性 + 数据新鲜度自检：失败时返回非 0，阻止提交空壳/过期页面。"""
import csv, json, os, sys
from datetime import date, datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(BASE, 'data', 'seasonality.json'), encoding='utf-8'))
n = sum(len(s.get('pts', [])) for grp in d.values() for series in grp.values() for s in series)
dates = [p[1] for grp in d.values() for series in grp.values() for s in series
         for p in s.get('pts', []) if len(p) > 1 and p[1]]
size = os.path.getsize(os.path.join(BASE, 'index.html'))
p1500 = os.path.join(BASE, 'data', 'palm_1500.csv')
fx = os.path.join(BASE, 'data', 'fx', 'MYRCNY.csv')

def last_col_date(path, col):
    if not os.path.exists(path):
        return '-'
    with open(path, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    return max((r[col] for r in rows if r.get(col)), default='-')

print(f'校验: 图表组={sum(len(v) for v in d.values())} 数据点={n} '
      f'最新日期={max(dates) if dates else "-"} index.html={size}B '
      f'palm_1500={last_col_date(p1500, "date")} fx={last_col_date(fx, "date")}')
if not all(k in d and d[k] for k in ('palm', 'palm_main', 'palm_spread')) or n < 1000 or size < 500000:
    print('::error::产物结构或体积异常，拒绝提交', file=sys.stderr)
    sys.exit(1)
latest = date.fromisoformat(max(dates))
today = datetime.now(timezone(timedelta(hours=8))).date()
lag = (today - latest).days
if lag > 5:
    print(f'::warning::数据最新日期 {latest} 距今 {lag} 天，可能为非交易日或数据源延迟')
if lag > 12:
    print('::error::数据停滞超过 12 天，终止提交', file=sys.stderr)
    sys.exit(1)
