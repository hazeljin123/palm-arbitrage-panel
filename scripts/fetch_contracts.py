"""
从新浪抓取棕榈相关分合约日线（P 国内棕榈 + FCPO 马盘），落地 data/contracts/。
年份动态：2019 ~ 今年+1，覆盖进行中合约；带重试，拉空不覆盖已有文件。
"""
import requests, json, csv, os, time, sys
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

CN_TZ = timezone(timedelta(hours=8))
def now_cn():
    return datetime.now(CN_TZ)
H = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://finance.sina.com.cn/'}
DOM = 'InnerFuturesNewService.getDailyKLine'
GLB = 'GlobalFuturesService.getGlobalFuturesDailyKLine'
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'contracts')
os.makedirs(OUT, exist_ok=True)


def rows(sym, svc):
    u = f'https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_t=/{svc}?symbol={sym}'
    for _ in range(4):
        try:
            s = requests.get(u, headers=H, timeout=15).text
            a = s.find('(['); b = s.rfind('])')
            if a != -1 and b != -1 and b > a:
                return json.loads(s[a + 1:b + 1])
        except Exception:
            time.sleep(0.5)
    return []


def job(args):
    sym, svc = args
    d = rows(sym, svc)
    if not d:
        return (sym, 0, None)
    p = os.path.join(OUT, sym + '.csv')
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['date', 'open', 'high', 'low', 'close', 'volume', 'position', 'settle'])
        for x in d:
            w.writerow([x.get('d') or x.get('date'), x.get('o') or x.get('open'),
                        x.get('h') or x.get('high'), x.get('l') or x.get('low'),
                        x.get('c') or x.get('close'), x.get('v') or x.get('volume'),
                        x.get('p') or x.get('position'), x.get('s') or x.get('settlement', '')])
    return (sym, len(d), d[-1].get('d') or d[-1].get('date'))


tasks = []
for y in range(2019, now_cn().year + 2):
    yy = y % 100
    for m in range(1, 13):
        tasks.append((f'P{yy:02d}{m:02d}', DOM))
        tasks.append((f'FCPO{yy:02d}{m:02d}', GLB))

ok = 0; empty = 0; latest = ''
with ThreadPoolExecutor(max_workers=8) as ex:
    for res in as_completed([ex.submit(job, t) for t in tasks]):
        sym, n, last = res.result()
        if n:
            ok += 1
            if last and str(last) > latest:
                latest = str(last)
        else:
            empty += 1
print(f'DONE total={len(tasks)} ok={ok} empty={empty} latest={latest or "-"}')
if not ok:
    print('[错误] 全部合约抓取为空，疑似新浪接口不可达；保留已有数据不变', file=sys.stderr)
    sys.exit(3)
