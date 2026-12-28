"""
每日更新 MYR/CNY 汇率历史（Frankfurter API / ECB 参考汇率）。
口径与 docs/methodology.md 一致：与 data/fx/MYRCNY.csv 原表逐日数值完全相同。
失败或返回空时不覆盖已有文件；按 date 去重合并，保留完整历史。
"""
import csv, json, os, time
import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'data', 'fx', 'MYRCNY.csv')
URL = 'https://api.frankfurter.app/2000-01-01..?from=MYR&to=CNY'


def fetch():
    for attempt in range(4):
        try:
            r = requests.get(URL, timeout=25)
            r.raise_for_status()
            rates = r.json().get('rates') or {}
            got = {d: float(v['CNY']) for d, v in rates.items()
                   if isinstance(v, dict) and v.get('CNY') not in (None, '')}
            if got:
                return got
        except Exception as e:
            print(f'[重试 {attempt + 1}/4] 汇率抓取失败: {e}')
        time.sleep(1.0 * (attempt + 1))
    return {}


def main():
    got = fetch()
    if not got:
        print('[警告] 汇率抓取为空，保留已有 MYRCNY.csv 不变')
        return
    existing = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                try:
                    existing[row['date']] = float(row['MYRCNY'])
                except (ValueError, KeyError):
                    pass
    before = max(existing) if existing else '-'
    existing.update(got)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['date', 'MYRCNY'])
        for d in sorted(existing):
            w.writerow([d, existing[d]])
    print(f'FX rows={len(existing)} new={len(got)} prev_latest={before} latest={max(existing)}')


if __name__ == '__main__':
    main()
