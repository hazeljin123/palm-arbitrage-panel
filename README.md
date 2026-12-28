# 马来棕榈油套利数据面板（GitHub 自动更新版）

本目录是「马来棕榈油套利数据面板」的**独立、自包含**版本，仅含马来棕榈油相关数据与图表。
推到 GitHub 后，由 **GitHub Actions 在云端每个交易日自动更新**——你出差、本地电脑不开 WorkBuddy 也能照常更新。

## 一、它怎么自动更新

`.github/workflows/update.yml` 配置了定时任务：

- **周一至周五，北京时间 15:40 左右**（UTC 07:40）在 GitHub 服务器上自动运行
- 依次执行：抓 ECB/Frankfurter 汇率 → 抓马盘 15:00 价 → 抓分合约日线 → 逐日计算利润/月差 → 重建 `index.html` → 产物完整性与新鲜度自检
- 跑完自动把更新后的 `index.html` 和 `data/` 提交回仓库；顶部「更新日期」显示数据实际覆盖的最新交易日
- 也可以在 GitHub 网页点 **Actions → 更新马来棕榈油套利数据面板 → Run workflow** 手动立即更新

> 说明：GitHub 的定时任务用 UTC、且可能延迟几分钟；15:40 触发是为保证马盘 15:00 价已生成、且 16:40 前完成。数据来自新浪财经和 ECB 汇率，均免费、无需密钥。

## 二、推到 GitHub（在公司电脑上操作）

### 方式 A：直接把本目录交给公司电脑的 WorkBuddy
解压后，对公司电脑的 WorkBuddy 说：

> 「把当前 `palm-arbitrage-panel` 目录初始化为 git 仓库并推送到我新建的 GitHub 仓库 `xxx`，然后开启 GitHub Pages。」

### 方式 B：手动命令（终端里执行）

1. 先在 GitHub 网页新建一个**空仓库**（名字随意，如 `palm-arbitrage-panel`），**不要**勾选初始化 README。
2. 在本目录打开终端，执行（把 `用户名/仓库名` 换成你的）：

```bash
cd palm-arbitrage-panel
git init
git add .
git commit -m "init: 马来棕榈油套利数据面板"
git branch -M main
git remote add origin https://github.com/你的用户名/你的仓库名.git
git push -u origin main
```

3. 推送后，打开仓库网页 → **Actions** 标签 → 确认「更新马来棕榈油套利数据面板」工作流已启用（首次可能需要点一下 "I understand my workflows, go ahead and enable them"）。
4. 想有公开网址直接看面板：仓库 **Settings → Pages → Build and deployment → Source 选 `main` 分支 / root**，保存后得到 `https://你的用户名.github.io/你的仓库名/`，打开就是面板。

## 三、注意事项（重要）

1. **网络**：GitHub Actions 的服务器在境外，访问新浪财经接口偶发可能受限；脚本已带重试，且某天抓取失败时**不会覆盖已有数据**，面板会保留最近一次成功的数据，不会变空。若连续多天没更新，去 Actions 页面看日志，可手动点 Run workflow 重试。
2. **首次推送体积**：`data/contracts/` 有约 198 个 CSV，整个目录约 10 MB，GitHub 完全没问题。
3. **私有 vs 公开**：私有仓库也能跑 Actions（有每月免费额度，个人用量远用不完）；若要公开网址用 GitHub Pages，则需公开仓库。
4. **时区**：`update.yml` 里的 cron 是 UTC，不要改成北京时间，否则会错 8 小时。
5. **本地定时任务**：推到 GitHub 后，本地 WorkBuddy 上原来的「内外套利季节性图·每日更新」定时任务可以停掉，避免两边重复（云端已接管）。

## 四、目录结构

```
palm-arbitrage-panel/
├── index.html                 # 面板成品（含更新日期、三分区导航、返回顶部、红线活线）
├── .github/workflows/update.yml  # 云端每日定时更新
├── scripts/
│   ├── fetch_fx.py            # 抓 Frankfurter(ECB) MYR/CNY 汇率
│   ├── fetch_palm_1500.py     # 抓马盘各分合约北京时间15:00价
│   ├── fetch_contracts.py     # 抓 P / FCPO 分合约日线
│   ├── build_seasonality.py   # 逐日计算利润/主力月对应/月差
│   ├── render.py              # 生成 index.html
│   └── check_output.py        # 产物完整性 + 数据新鲜度自检
├── data/
│   ├── palm_1500.csv          # 马盘15:00时点价累积
│   ├── palm_shipping_daily.csv / palm_main_daily.csv / palm_spread_daily.csv
│   ├── seasonality.json       # 面板数据源
│   ├── contracts/             # P 与 FCPO 分合约日线
│   └── fx/MYRCNY.csv          # 汇率
├── docs/methodology.md
└── requirements.txt
```

详细计算口径见 `docs/methodology.md`。
