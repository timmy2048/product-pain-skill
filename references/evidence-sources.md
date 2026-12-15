# 证据获取阶梯（2026-12-16 实测）

> **口径注（v2.2.2）**：本文为操作说明；与 `SKILL.md` 冲突时以 `SKILL.md` 为准——证据分级 §3.1、计数 §3.3、门槛 §4、PROVISIONAL §3.8。
> 实测案例：宠物除毛器（US/UK）。结论是**不降证据标准，扩大合格来源**：Amazon 与 Reddit 官方 API 都不再是必需；拿不到一手原文就进 PROVISIONAL，不许用摘要凑数过关。

## 证据等级按属性，不绑平台

一条证据是否 S 级，看属性不看平台名：**一手原文 + 可追溯链接 + 作者/日期可核 + 本会话实际打开（或经公开存档接口取回原文）**。满足即 S 级，不限 Amazon/Reddit；不满足（搜索摘要、AI 转述、缓存片段、创作者营销自述）最高 C 级，哪个平台都一样。

| 来源 | 实测 | 等级与用途 |
|---|---|---|
| Arctic Shift 存档（Reddit 原帖） | 通，但不稳定，见下 | S 级，关 1 独立痛点 |
| Mumsnet 类垂直论坛 | 通，作者/日期/正文齐全 | S 级，关 1 第二平台 |
| YouTube innertube 评论 | 通，无 key，见下 | S 级，关 1 第三来源；须挑近 24 个月视频 |
| Chewy 评论页 | 通，本品约 1500 条评分，差评原文齐全 | S 级，关 1 电商差评 + 关 6 竞品缺口，替代 Amazon 差评 |
| Target 评论页 | 通，Verified purchase、日期作者齐全 | S 级，同上；注意可能只有竞品、无本品 |
| Walmart 评论 | 直开被 "Robot or human?" 拦；搜索片段混仿品评论 | C 级，不能过关 |
| Reddit 官方 API | OAuth 强制且新申请基本进不去 | 不作主路径；用户已有批准凭据才用 |
| Amazon 评论 | 公开页只有 Customers say/精选；星级筛选要登录 | S 级（实际打开部分）；需求代理仍以 Amazon 为主（关 2） |
| Google Trends | 只拿到第三方转述 | C/B 级，只补规模信号，不证痛点 |
| PullPush | 明确拒绝 agent 抓取 | 不可用 |

## 关 1：独立痛点（Reddit 路线）

### Arctic Shift：列表分页 + 本地过滤，不要靠关键词搜索单点

接口 `https://arctic-shift.photon-reddit.com/api/posts/search`，无需 key，返回作者、日期、正文、score。

实测稳定性：关键词搜索（`title=`/`body=` 带 subreddit scope）约 10 次只成功 1 次，其余多为 422 `Timeout. Maybe slow down a bit`；版块列表拉取（无关键词）可用，偶发 502。可行路线：

1. 选 2–4 个目标子版块（品类版 + 场景版，如宠物毛：cats/dogs/CleaningTips/pets）。
2. 每版列表分页拉取（`limit=100`，用 `before=` 翻页），限定近 24 个月。
3. 本地按痛点关键词过滤（标题+正文），命中帖再取评论树（`comments/tree`，同样不稳定，失败可只用帖子正文）。
4. 全程**串行 + 重试退避**（422/502 等待后重试，禁止并发轰接口）；预留时间，冷门品类凑不满就进 PROVISIONAL，不硬凑。
5. 计数按 §3.3：剔除营销帖、选购帖、removed、同一作者重复；只计实质抱怨（有具体失败任务）。

可用脚本：`python scripts/fetch_arctic_shift.py --subreddits cats,dogs,CleaningTips --keywords "pet hair" --months 24`（串行、退避、本地过滤，输出 JSON 清单供台账引用）。

### 第二平台：垂直论坛

Mumsnet 类论坛（UK 市场在适用范围内）可直接打开帖子拿一手原文：作者、日期、正文、回复数齐全。选版原则：目标人群聚集的垂直/地区论坛（育儿、宠物、家居、健康生活类），先搜站内帖再打开原文。旧帖注意时效（TheCatSite 多为十几年前帖，不合格）。论坛证据与 Reddit 互为独立平台，满足关 1 来源分布。

### 第三来源：YouTube innertube 评论

无 API key、无登录可用 innertube `youtubei/v1/next` 取评论：作者、相对时间、正文齐全，每视频首屏约 20 条。注意新格式是 `commentEntityPayload`，旧 `commentRenderer` 解析会拿 0 条。时效是主要坑：旧测评视频首屏多为 3–7 年前评论，不合格；须选近 24 个月视频或按最新排序。创作者简介/口播是营销自述（B/C 级），只有观众评论原文算痛点证据。有 YouTube Data API key 时优先官方 API。

## 关 1 电商差评 + 关 6 竞品缺口（替代 Amazon 差评）

头部竞品在 Chewy/Target 等零售商的评论页可直接打开：星级、作者、日期、Verified purchase、正文齐全，质量不输 Amazon。规则：

- 必须是**同一头部竞品**（或同品类头部竞品）的评论；只有竞品、无本品时只能作竞品缺口证据，报告注明。
- 读 1–3 星，剔除物流/破损类（§3.3）；覆盖度口径同 §3.5（top 3 竞品各 ≥20 条为 full，否则 partial）。
- Walmart 搜索片段、Google 购物摘要等缓存片段是 C 级，不能替代。
- 电商评论是买后评价，证明竞品缺口，不证明"没买的人也在痛"——不能替代关 1 的独立痛点来源（Reddit/论坛/YouTube 评论）。
- 关 2 需求代理（bought in past month、评论速度）仍以 Amazon 目标站点为主；替代零售商的评论数只能佐证，不能单独过关 2。

## PROVISIONAL（待验证）出口

证据阶梯走完仍凑不齐必须项时，不降标准、不编造，进 PROVISIONAL（规则见 SKILL.md §3.8）：结论上限锁死"证据不足先停（PROVISIONAL）"，报告顶部横幅，附验证清单与预写证伪阈值，后续关卡可继续跑但全部继承 provisional 标记。用户补证据包（按报告给的精确查询词贴原文/截图）后断点续跑，只重判受影响关卡。

## 获取阶梯（顺序）

1. 公开一手页直开：论坛帖、Chewy/Target 评论、Amazon 公开页、YouTube 评论。
2. 公开存档接口：Arctic Shift（串行退避）。
3. 官方 API（用户已有凭据时）：Reddit Data API、YouTube Data API。
4. 用户证据包：给精确查询词与要贴的字段，用户贴原文/截图续跑。
5. 都拿不到 → PROVISIONAL。

禁止：无头浏览器绕验证码、登录态抓取、把 cookie 交给脚本、付费抓取服务默认启用（用户自供 key + `--accept-risk` 的 opt-in 路径除外，记 B 级 partial）。
