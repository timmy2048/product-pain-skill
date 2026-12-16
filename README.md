# product-pain-skill

从真实痛点出发，筛选或反推评估 D2C 产品的开源 Agent Skill。不绑定某一家模型或插件市场。跑完必须给出结论报告，结论只允许三种：**值得小规模测试**、**淘汰**、**证据不足先停**。结论旁必写置信度、余量评分总分及分档、品类层级与锁定核心词、阈值版本。

当前版本 **v2.2.4-beta**（补证据获取方法，未改阈值），阈值版本 `v2.2.1-init`：正文里标的数字都是未校准初始值，回测与校准方法见 [`references/backtest.md`](./references/backtest.md)，阈值变更记录在 [`references/calibration-log.md`](./references/calibration-log.md)。旧版正文存档在 [`archive/SKILL-v1.md`](./archive/SKILL-v1.md)。

仓库地址：<https://github.com/timmy2048/product-pain-skill>

## 语言口径

`SKILL.md` 正文为**中文**（frontmatter 含中英双语触发词）；README 中文；报告语言跟随提问，无法判断时用英文，英文模板 [`templates/report.md`](./templates/report.md) 与中文模板 [`templates/report.zh.md`](./templates/report.zh.md) 并行。facts 文件里的结论存英文规范值（`worth a small-scale test` / `reject` / `insufficient evidence — stop for now`）。

## 三种用法

- **推荐选品：** 从赛道、人群或痛点出发，找出值得小规模测试的产品方向。只说「帮我找个产品」、没给赛道时，先走关 0 从信号源列 3–5 个候选。
- **反推评估：** 从已有的产品、链接或概念出发，用同一套关卡判断该不该做。
- **回测校准：** 给历史产品案例集，按 `references/backtest.md` 时点还原、盲测判定，校准阈值，或与旧版规则、简化基线（只用关 1 + 关 8.3）对比决定是否推翻重来。

## 快速开始

1. 克隆本仓库，或直接打开 [`SKILL.md`](./SKILL.md)。
2. 让你的 AI 代理读取 `SKILL.md`，并按推荐、反推或回测模式执行。运行前先声明有无网页浏览/搜索工具；无浏览能力时只输出检索计划和待填证据台账，结论固定「证据不足先停」。
3. 需要检索链接时，运行 `python scripts/build_search_urls.py --help`。推荐模式下若还没有赛道，可加 `--discover`；查候选名加 `--names`；查广告域名加 `--domains`。
4. 结论写入语言对应的报告模板；也可用 `python scripts/render_report.py --help` 做校验并渲染。facts 示例见 [`examples/facts.example.json`](./examples/facts.example.json)，含 v2.2.1 新字段 `tier`、`threshold_version`、`core_keyword`、`confidence`、`scorecard`、`evidence_log`、`unit_economics`（均为可选，给了就校验类型/范围；旧 facts 无新字段仍可渲染）。
5. 可选的评论拉取脚本默认关闭：`python scripts/fetch_amazon_reviews.py --help`。未提供密钥时会提示后退出。自动抓取 Amazon 违反其使用条件，启用即自行承担风险。
6. 跑自测：`python -m unittest discover -s tests`。

只要代理能加载标准 Agent Skill（根目录有 `SKILL.md`，附件在同层目录），就可以用。常见做法是把本仓库放到项目里，或把 `SKILL.md`、`references/`、`scripts/`、`templates/` 一起复制到该代理的 skills 目录。

## 适用范围

- **市场：US、UK、AU。** IE 用 UK 站，NZ 用 AU 站；只做 CA 用 US 口径，置信度最高中。AU 季节与美、英相反，需求核验时写明在季/淡季。
- **零售价 $15–$150**（未给价带时缺省 $20–$80）。超出范围照用，但标「阈值外推」。关 0.5 按锁定核心词 K 的 top 10 自然位价格中位数分层：T1 <$35、T2 $35–$80、T3 >$80，锁层锁词后不得改。
- **不适用：** 药品、处方医疗器械、膳食补充剂功效宣称、婴儿食品、电子烟、武器配件、成人用品；主卖点依赖杀菌/抗菌/除螨/驱虫宣称（US 属 EPA/FIFRA，用户明确接受注册/认证路径除外）；软件/SaaS/虚拟服务、B2B 工业品、批发分销；只要「爆品清单」、拒绝证据约束。IP/合规仅速查，非法律意见。
- **证据渠道：** 证据等级按属性不绑平台（一手原文+可追溯+作者日期可核+实际打开即 S 级）。独立痛点来自 Reddit 原帖（Arctic Shift 存档列表分页+本地过滤）、垂直论坛（Mumsnet 类）、YouTube 观众评论（innertube 无 key）；竞品差评缺口来自 Amazon 或 Chewy/Target 等替代零售商评论页；需求代理仍以 Amazon 目标站点为主（"bought in past month"、评论数与速度）。拿不到一手原文进 PROVISIONAL 待验证，不用摘要凑数。获取阶梯与实测见 [`references/evidence-sources.md`](./references/evidence-sources.md)。TikTok 只作佐证/钩子参考，不作痛点或需求证据；默认不用 Pinterest/Instagram/Facebook 自然流量。Trends、插件搜索量、Similarweb、1688/Alibaba 公开报价只作辅助（B 级），趋势博客与销量快照只是线索（C 级）。
- **工具以免费、可公开访问的入口为主：** Amazon 公开商品页（先看公开 "Customers say" 与精选评论；评论覆盖 full = top 3 竞品各读 ≥20 条 1–3 星，否则 partial）、Meta Ad Library 与 Google Ads Transparency Center（关 5 品牌格局核验）、Google Patents、官方商标库。广告库超时/空白只记「未核实」，全部检索变体在目标区域与 Anywhere 都返回 0 才记「未发现广告」。
- **关于抓取的警告：** 自动抓取 Amazon（含 1–3 星评论文本）违反 Amazon 使用条件，可能导致 IP 或账号被封。本技能默认路径不抓取。可选脚本 `scripts/fetch_amazon_reviews.py` 默认关闭，只有在用户自己提供 ScrapingBee 或 Apify 密钥并加上 `--accept-risk` 时才会调用第三方接口（记 B 级、partial），且只请求未登录的公开内容，从不登录 Amazon 账号。**启用即自行承担风险。**

## 关卡与评分

顺序：0 → 0.5（含关 4）→ 1 → 2 → 3 →（5、6、7 并行）→ 8 → 8b → 9。任一关 `fail`/`unverified` 即停（关 5 除外），报告仍完整输出，未到达章节写「未评估——停在第 N 关」。

- **关 0 选赛道**（仅推荐模式且未给品类）：从信号源列 3–5 候选并排序，最多换 3 个。
- **关 0.5 预筛、锁词锁层**（必做）：不适用范围、关 4 物流红灯、IP/品牌依附粗筛；锁定一个核心词 K 与层级，之后不得改。兼容/替换配件标「品牌依附」。
- **关 1 痛点聚类**：Reddit/论坛/YouTube 评论 + 电商差评聚簇，主簇须达本层门槛（社交独立证据、竞品覆盖、差评提及数/比例），且经反证检索确认未「已被解决」。
- **关 2 需求存在且未衰退**：K 达本层 Amazon 需求门槛；慢衰退/fad 确认判 `fail`，仅 Trends 下滑不判。
- **关 3 反推产品形态**：1–3 个可核查差异（结构/尺寸体系/材料/组件配件/使用场景），top 10 无竞品在结构上实际实现，看图可验证，有同类结构在售先例。
- **关 4 物流与履约**（在关 0.5 执行）：重量、尺寸段、危险品、易碎/温控、退货/卫生、市场教育，任一红灯 `fail`。
- **关 5 品牌格局（评分输入，非关卡）**：品牌自发点名、头部品牌评论占比、top 3 卖家独立站与 Meta/Google 广告核查；状态 `complete`/`partial`，未做时竞争空间按缺省 2 分计入。
- **关 6 竞品矩阵与命中**：差异须命中达本层口径的差评簇，竞品有带日期货架价。
- **关 7 定位与宣称边界**（`complete`/`incomplete`）：目标用户、跨品类审美参照、禁用/允许宣称。
- **关 8 案头核查**：8.1 合规、8.2 IP 速查（专利 ≥3 组关键词 + 1 个 CPC；品牌依附配件查宿主商标）、8.3 单位经济（P/R/HTS 关税实查，EXW_max 为假设上限；R ≤ EXW_max 通过，灰区交 8b，R > 1.5×EXW_max 淘汰）。商标注册检索不是前提（品牌依附配件的宿主商标核查除外）。
- **关 8b RFQ**（不阻塞结论）：≥3 家供应商、每家 ≥2 个数量档，目标价写 < EXW_max 并标注假设上限；未经用户同意不得发送。报价回来按中位报价重算改判。
- **关 9 小规模测试**（最后）：阶段 1 自然流量钩子（0 预算）→ 阶段 2 落地页假门 → 阶段 3 小批量，各有继续/kill 线；置信度低或总分 <2.5 时只允许阶段 1。

**余量评分**（仅标注/排序，非淘汰线）：痛点余量 25%、需求余量 20%、差异强度 20%、竞争空间 10%、经济余量 25%，各 1–5 分；总分 ≥3.5 强、2.5–3.4 可测、<2.5 弱·边缘。封顶/缺省规则见 `SKILL.md` §6。

判定顺序与停止规则以 `SKILL.md` §1 为准；计数口径以 §3.3/§4 为准，成本以 §7 为准。`references/` 为操作说明，与 `SKILL.md` 冲突时以 `SKILL.md` 为准。

## 仓库结构

```
SKILL.md # 技能正文（中文，v2.2.4-beta；frontmatter 双语触发词）
README.md # 本说明（中文）
LICENSE # MIT
archive/SKILL-v1.md # 旧版正文存档（回测对比对象）
templates/report.md # 英文结论报告模板（含评分卡/证据台账/层级/阈值版本）
templates/report.zh.md # 中文结论报告模板
templates/rfq.md # 关 8b 英文询价模板（EXW_max 假设上限标注）
templates/rfq.zh.md # 关 8b 中文询价模板
scripts/build_search_urls.py # 生成检索 URL（--discover/--pain-patterns/--compare/--domains/--names）
scripts/render_report.py # facts 校验与报告渲染（新字段可选、给了就校验，兼容旧 facts）
scripts/fetch_arctic_shift.py # Arctic Shift 列表分页+本地过滤取 Reddit 原帖（串行退避，无 key）
scripts/fetch_amazon_reviews.py # 可选 Amazon 评论拉取，默认关闭，需 --accept-risk
examples/facts.example.json # facts 示例（含 tier/threshold_version/scorecard/evidence_log/unit_economics/confidence）
references/ # 渠道与工具操作说明；evidence-sources.md 证据获取阶梯实测，backtest.md 回测方法，calibration-log.md 阈值日志
tests/ # 脚本自测（评论拉取只用模拟响应，不访问 Amazon）
```

## 使用原则

- 不编造搜索量、销量、出厂价、MOQ、毛利、评论原文、广告数、URL、打开日期；假设一律标，EXW_max 是假设上限、不是报价。
- 不登录/自动化操作 Amazon 账号，不把 cookie 交给脚本；未经用户同意不联系工厂、不花钱；不承诺销量或任何结果。
- 每个计数附条目清单，每条 S 级证据有工具调用编号；价格带日期和站点；广告库超时不写成「无广告」。
- 候选品牌名只是未检索的想法，不进入选品结论；品选定之后再做官方商标检索，检索完成也不等于法律意见。
- 不得把未经核实的医疗、功效或杀菌宣称写成卖点。

## License

[MIT](./LICENSE)
