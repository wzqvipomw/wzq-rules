# wzq-rules

个人使用的代理分流规则集，面向 mihomo / OpenClash、Surge、Loon、Shadowrocket、Quantumult X、Egern 和 sing-box。共 53 个分类，每天北京时间 07:30 由 GitHub Actions 从上游自动更新。

规则数据由 `scripts/build.py` 按 `config/categories.json` 的分类定义，从上游公开列表拉取、去重排序并转换格式；`custom/` 下的手写规则会合并进对应分类。本仓库只做聚合与格式转换，规则质量取决于上游。

## 快速开始

各客户端可直接抄的示例在 `examples/`：

- mihomo / OpenClash：[`examples/mihomo.yaml`](examples/mihomo.yaml)
- Surge：[`examples/surge.conf`](examples/surge.conf)
- Loon：[`examples/loon.conf`](examples/loon.conf)
- Quantumult X：[`examples/quantumultx.conf`](examples/quantumultx.conf)
- sing-box：[`examples/sing-box.json`](examples/sing-box.json)

链接规律（jsDelivr CDN，也可把前缀换成 `https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/`）：

```
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/meta/<分类>.list          # mihomo classical
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/meta/domain/<分类>.yaml   # mihomo domain
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/meta/ipcidr/<分类>.yaml   # mihomo ipcidr
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/surge/<分类>.list         # Surge
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/loon/<分类>.list          # Loon
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/shadowrocket/<分类>.list  # Shadowrocket
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/quantumultx/<分类>.list  # Quantumult X
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/egern/<分类>.yaml         # Egern
https://cdn.jsdelivr.net/gh/wzqvipomw/wzq-rules@main/singbox/<分类>.json       # sing-box
```

## 目录结构

```
config/categories.json  分类定义（名称/说明/上游来源/生成格式），改分类改这里
custom/                 手写规则，custom/<分类>.list 构建时合并进对应分类
examples/               各客户端引用示例
meta/                   mihomo classical 规则集（DOMAIN-SUFFIX / DOMAIN / IP-CIDR 等）
meta/domain/            mihomo domain 类型规则集（payload，+.域名）
meta/ipcidr/            mihomo ipcidr 类型规则集（payload，CIDR）
surge/                  Surge RULE-SET
loon/                   Loon 规则集
shadowrocket/           Shadowrocket 规则集
quantumultx/            Quantumult X 规则集（HOST-SUFFIX / HOST / IP-CIDR）
egern/                  Egern 规则集（YAML）
singbox/                sing-box source 规则集（JSON，version 3）
scripts/                构建脚本与 Sub-Store 脚本
templates/              OpenClash 配置模板
summary.json            最近一次构建的日期与各分类规则数统计
```

生成目录（`meta/`、`surge/`、`loon/`、`shadowrocket/`、`quantumultx/`、`egern/`、`singbox/`）由构建脚本自动生成，不要手改；要改规则内容改 `config/categories.json` 或 `custom/`。

体积取舍：大分类（`cn`、`proxy`、`gfw`、`cncidr`）只生成 `meta/` 与 `singbox/` 两份，不再重复生成 surge/loon/shadowrocket/quantumultx/egern 副本（在 categories.json 的 `formats` 里控制）。Surge、Loon、Shadowrocket 可直接引用 `meta/<分类>.list`，classical 语法相同；Quantumult X 语法不同，这几个大分类在 QuanX 里建议用内置规则代替。

## 分类表

规则数为最近一次构建的结果，以 `summary.json` 为准。

| 分类 | 说明 | 规则数 | 来源 |
| --- | --- | ---: | --- |
| `abema` | AbemaTV | 21 | geosite:abema |
| `adrules` | 广告拦截 | 916 | geosite:category-ads-all |
| `ai` | AI 服务（OpenAI、Claude、Gemini、Copilot 等） | 250 | geosite:category-ai-!cn |
| `apple` | Apple 服务 | 1673 | geosite:apple |
| `apple-cn` | Apple 大陆可直连 | 304 | geosite:apple@cn |
| `bahamut` | 巴哈姆特 | 5 | geosite:bahamut |
| `bilibili` | 哔哩哔哩 | 53 | geosite:bilibili |
| `cdn` | CDN 静态资源（MetaCubeX + Sukka 合并） | 4913 | geosite:category-cdn-!cn, sukka:domainset/cdn.txt, sukka:non_ip/cdn.txt, sukka:ip/cdn.txt |
| `cloudflare` | Cloudflare（域名+IP） | 986 | geosite:cloudflare, geoip:cloudflare |
| `cn` | 大陆域名 | 110177 | geosite:cn |
| `cncidr` | 大陆 IP 段 | 5427 | geoip:cn |
| `crypto` | 加密货币交易所 | 247 | geosite:category-cryptocurrency |
| `dazn` | DAZN | 8 | geosite:dazn |
| `disney` | Disney+ | 224 | geosite:disney |
| `douyin` | 抖音 | 71 | geosite:douyin |
| `ecommerce` | 海外电商 | 1332 | geosite:category-ecommerce |
| `encrypted-dns` | 加密 DNS DoH/DoT（Aethersailor） | 5370 | aethersailor:rule/Encrypted_DNS.list |
| `fake-ip-filter` | Fake-IP 过滤（手写 + Bett Rules） | 126 | bett-rules:geo/geosite/fakeip-filter.list, custom:custom/fake-ip-filter.list |
| `finance` | 金融服务 | 1277 | geosite:category-finance |
| `forum` | 海外论坛 | 114 | geosite:category-forums |
| `game-download-cdn` | 游戏下载 CDN（Aethersailor） | 517 | aethersailor:rule/Game_Download_CDN.list |
| `games` | 游戏平台 | 1103 | geosite:category-games |
| `games-cn` | 游戏大陆可直连 | 37 | geosite:category-games@cn |
| `gfw` | GFW 屏蔽域名 | 4474 | geosite:gfw |
| `github` | GitHub | 66 | geosite:github |
| `httpdns` | HTTPDNS 拦截（Bett Rules） | 22 | bett-rules:geo/geosite/httpdns.list |
| `google` | Google 服务 | 1088 | geosite:google |
| `hulu` | Hulu | 48 | geosite:hulu |
| `microsoft` | Microsoft 服务 | 758 | geosite:microsoft |
| `microsoft-cn` | Microsoft 大陆可直连 | 189 | geosite:microsoft@cn |
| `netflix` | Netflix | 24 | geosite:netflix |
| `onedrive` | OneDrive | 16 | geosite:onedrive |
| `paypal` | PayPal | 245 | geosite:paypal |
| `primevideo` | Prime Video | 24 | geosite:primevideo |
| `private` | 私有/局域网（域名+IP） | 160 | geosite:private, geoip:private |
| `proxy` | 海外需代理域名（geolocation-!cn） | 26855 | geosite:geolocation-!cn |
| `socialmedia` | 海外社交媒体 | 627 | geosite:category-social-media-!cn |
| `socialmedia-cn` | 国内社交媒体 | 57 | geosite:category-social-media-cn |
| `sogouinput` | 搜狗输入法拦截（Sukka） | 9 | sukka:non_ip/sogouinput.txt |
| `speedtest` | 测速域名（Sukka） | 3577 | sukka:domainset/speedtest.txt |
| `spotify` | Spotify | 28 | geosite:spotify |
| `steam-cdn` | Steam CDN（Aethersailor） | 26 | aethersailor:rule/Steam_CDN.list |
| `stream-eu` | 流媒体·欧洲（Sukka） | 8 | sukka:non_ip/stream_eu.txt |
| `stream-hk` | 流媒体·香港（Sukka） | 29 | sukka:non_ip/stream_hk.txt |
| `stream-jp` | 流媒体·日本（Sukka） | 25 | sukka:non_ip/stream_jp.txt |
| `stream-kr` | 流媒体·韩国（Sukka） | 2 | sukka:non_ip/stream_kr.txt |
| `stream-tw` | 流媒体·台湾（Sukka） | 33 | sukka:non_ip/stream_tw.txt |
| `stream-us` | 流媒体·北美（Sukka） | 39 | sukka:non_ip/stream_us.txt |
| `telegram` | Telegram（域名+IP） | 33 | geosite:telegram, geoip:telegram |
| `tiktok` | TikTok | 40 | geosite:tiktok |
| `twitch` | Twitch | 35 | geosite:twitch |
| `twitter` | Twitter/X | 24 | geosite:twitter |
| `youtube` | YouTube | 179 | geosite:youtube |

## 自定义规则

往已有分类加自己的条目：在 `custom/` 下建 `<分类名>.list`（如 `custom/ai.list`），一行一条 classical 规则，构建时自动合并去重。新增纯手写分类、格式细节见 [`custom/README.md`](custom/README.md)。`fake-ip-filter` 的手写部分在 `custom/fake-ip-filter.list`，另合并 Bett Rules 的 fakeip-filter。

## 数据来源与许可

- 主要来源：[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（GPL-3.0，`meta` 分支的 geosite / geoip 文本列表）
- 流媒体地区拆分（`stream-*`）、`speedtest`、`sogouinput` 及 `cdn` 的一部分：[SukkaW/Surge](https://github.com/SukkaW/Surge)（AGPL-3.0），经其 GitHub 镜像 [SukkaLab/ruleset.skk.moe](https://github.com/SukkaLab/ruleset.skk.moe) 拉取
- `steam-cdn`、`game-download-cdn`、`encrypted-dns`：[Aethersailor/Custom_OpenClash_Rules](https://github.com/Aethersailor/Custom_OpenClash_Rules)（CC BY-SA 4.0，`rule/` 目录）
- `fake-ip-filter` 的一部分与 `httpdns`：[appshubcc/bett-rules](https://github.com/appshubcc/bett-rules)（GPL-3.0，`meta` 分支）
- `custom/` 下为手写规则
- 本仓库以 GPL-3.0 发布，见 [`LICENSE`](LICENSE)；来源与附带脚本出处见 [`NOTICE.md`](NOTICE.md)

## 附带脚本与模板

- `scripts/rename_self_mod.js`：Sub-Store 节点重命名脚本（个人改版，源自 FengNinger/substore_rename_rule）
- `scripts/powerfullz-convert.js`：powerfullz 的 Sub-Store 覆写脚本（格式化版，源自 powerfullz/override-rules，版权归原作者）
- `templates/openclash-template.yaml`：Sub-Store 用的 Mihomo 配置模板（不含订阅链接与密钥）

## 本地构建

```bash
python3 scripts/build.py
```

仅依赖 Python 3 标准库。分类定义读 `config/categories.json`，手写规则读 `custom/`。某个上游源拉取失败时会警告并继续；任一分类最终为空则构建失败退出，避免把空规则集提交上来。构建会先清空生成目录再重写，输出确定性排序，重复运行结果一致。
