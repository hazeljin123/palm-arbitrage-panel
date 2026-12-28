"""
每日抓取马盘 FCPO 各分合约「北京时间 15:00」那一分钟的价，累积落盘到 data/palm_1500.csv。
新浪外盘分钟线 getGlobalFuturesMinLine 只保留最近一个交易日的分时，故须每交易日跑一次存下来。
date 取 bar 自带真实交易日期（末字段 'YYYY-MM-DD 15:00:00' 前10位），按 (date,symbol) 去重覆盖。
年份动态：覆盖 去年/今年/明年 全部月份，无需每年手改。
"""
import requests, json, csv, os, time
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

CN_TZ = timezone(timedelta(hours=8))
def now_cn():
    return datetime.now(CN_TZ)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'palm_1500.csv')
H = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://finance.sina.com.cn/'}
URL = 'https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_t=/GlobalFuturesService.getGlobalFuturesMinLine?symbol='


def minline(sym):
    for _ in range(4):
        try:
            s = requests.get(URL + sym, headers=H, timeout=15).text
            a = s.find('({'); b = s.rfind('})')
            if a != -1 and b != -1 and b > a:
                return json.loads(s[a + 1:b + 1]).get('minLine_1d', [])
        except Exception:
            time.sleep(0.5)
    return []


def point_1500(sym):
    ml = minline(sym)
    for r in ml:
        if str(r[0]) == '15:00' and len(r) >= 2:
            ts = r[-1] if len(r) >= 6 else ''
            day = str(ts)[:10] if len(str(ts)) >= 10 else ''
            try:
                return (day, sym, float(r[1]))
            except Exception:
                return None
        if len(r) >= 6 and str(r[4]) == '15:00':
            ts = r[-1] if len(r) >= 10 else ''
            day = str(ts)[:10] if len(str(ts)) >= 10 else str(r[0])
            try:
                return (day, sym, float(r[1]))
            except Exception:
                return None
    return None


def main():
    y = now_cn().year
    tasks = [f'FCPO{yy % 100:02d}{m:02d}' for yy in (y - 1, y, y + 1) for m in range(1, 13)]
    tasks.append('FCPO')
    got = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in as_completed([ex.submit(point_1500, t) for t in tasks]):
            r = res.result()
            if r and r[0]:
                got[(r[0], r[1])] = r[2]
    existing = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                existing[(row['date'], row['symbol'])] = float(row['price_1500'])
    existing.update(got)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['date', 'symbol', 'price_1500'])
        for (day, sym), p in sorted(existing.items()):
            w.writerow([day, sym, p])
    days = sorted({k[0] for k in existing})
    if not got:
        print('[警告] 马盘 15:00 价本轮抓取为空，保留已有数据不变')
    print(f'palm_1500 rows={len(existing)} new={len(got)} latest_day={days[-1] if days else "-"}')


if __name__ == '__main__':
    main()
