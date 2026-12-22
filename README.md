# wzq-rules

个人使用的代理分流规则集，面向 mihomo / OpenClash、Surge、Loon、Shadowrocket、Quantumult X、Egern 和 sing-box。

规则数据由 `scripts/build.py` 从上游公开列表自动拉取并转换格式，每天北京时间 07:30 由 GitHub Actions 自动更新。本仓库只做格式转换，不维护规则内容本身；规则质量取决于上游。

## 数据来源

- 主要来源：[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)（`meta` 分支的 geosite / geoip 文本列表）
- `fake-ip-filter` 为手写小列表（局域网、NTP、连通性检测、推送等应绕过 Fake-IP 的域名）

各分类对应的上游名称见下方分类表「来源」列。

## 目录结构

```
meta/               mihomo classical 规则集（DOMAIN-SUFFIX / DOMAIN / IP-CIDR 等）
meta/domain/        mihomo domain 类型规则集（payload，+.域名）
meta/ipcidr/        mihomo ipcidr 类型规则集（payload，CIDR）
surge/              Surge RULE-SET
loon/               Loon 规则集
shadowrocket/       Shadowrocket 规则集
quantumultx/        Quantumult X 规则集（HOST-SUFFIX / HOST / IP-CIDR）
egern/              Egern 规则集（YAML）
singbox/            sing-box source 规则集（JSON，version 3）
scripts/            构建脚本与 Sub-Store 脚本
templates/          OpenClash 配置模板
summary.json        每次构建的分类规则数统计
```

体积取舍：规则数超过 4000 的分类（`cn`、`proxy`、`gfw`、`cncidr`）只生成 `meta/` 与 `singbox/` 两份，不再重复生成 surge/loon/shadowrocket/quantumultx/egern 副本。Surge、Loon、Shadowrocket 可直接引用 `meta/<分类>.list`，classical 语法相同。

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
| `cdn` | CDN 静态资源 | 197 | geosite:category-cdn-!cn |
| `cloudflare` | Cloudflare（域名+IP） | 986 | geosite:cloudflare, geoip:cloudflare |
| `cn` | 大陆域名 | 110177 | geosite:cn |
| `cncidr` | 大陆 IP 段 | 5427 | geoip:cn |
| `crypto` | 加密货币交易所 | 247 | geosite:category-cryptocurrency |
| `dazn` | DAZN | 8 | geosite:dazn |
| `disney` | Disney+ | 224 | geosite:disney |
| `douyin` | 抖音 | 71 | geosite:douyin |
| `ecommerce` | 海外电商 | 1332 | geosite:category-ecommerce |
| `fake-ip-filter` | Fake-IP 过滤（手写） | 16 | inline (hand-written) |
| `finance` | 金融服务 | 1277 | geosite:category-finance |
| `forum` | 海外论坛 | 114 | geosite:category-forums |
| `games` | 游戏平台 | 1103 | geosite:category-games |
| `games-cn` | 游戏大陆可直连 | 37 | geosite:category-games@cn |
| `gfw` | GFW 屏蔽域名 | 4474 | geosite:gfw |
| `github` | GitHub | 66 | geosite:github |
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
| `spotify` | Spotify | 28 | geosite:spotify |
| `telegram` | Telegram（域名+IP） | 33 | geosite:telegram, geoip:telegram |
| `tiktok` | TikTok | 40 | geosite:tiktok |
| `twitch` | Twitch | 35 | geosite:twitch |
| `twitter` | Twitter/X | 24 | geosite:twitter |
| `youtube` | YouTube | 179 | geosite:youtube |

## 使用方法

本仓库是私有仓库，raw 链接不能直接匿名拉取，需要带 GitHub token 的 Authorization 请求头。下面示例中的 `<TOKEN>` 换成你自己的 fine-grained personal access token（只需本仓库 Contents 只读权限），不要把真实 token 提交进任何配置文件仓库。

### mihomo / OpenClash

```yaml
rule-providers:
  ai:
    type: http
    behavior: classical
    format: text
    interval: 86400
    url: https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/meta/ai.list
    path: ./ruleset/ai.list
    header:
      Authorization:
        - "Bearer <TOKEN>"
  cn-domain:
    type: http
    behavior: domain
    format: yaml
    interval: 86400
    url: https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/meta/domain/cn.yaml
    path: ./ruleset/cn-domain.yaml
    header:
      Authorization:
        - "Bearer <TOKEN>"

rules:
  - RULE-SET,ai,AI服务
  - RULE-SET,cn-domain,DIRECT
```

### Surge / Loon / Shadowrocket

```
RULE-SET,https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/surge/ai.list,AI服务
```

注意：这些客户端拉取私有仓库同样需要能带请求头；不支持自定义请求头的客户端无法直接拉私有 raw 链接，可改用本地文件或把规则同步到自己的服务器。

### Quantumult X

```
[filter_remote]
https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/quantumultx/ai.list, tag=ai, enabled=true
```

### sing-box

```json
{
  "route": {
    "rule_set": [
      {
        "tag": "ai",
        "type": "remote",
        "format": "source",
        "url": "https://raw.githubusercontent.com/wzqvipomw/wzq-rules/main/singbox/ai.json",
        "download_detour": "direct",
        "update_interval": "1d",
        "headers": { "Authorization": "Bearer <TOKEN>" }
      }
    ],
    "rules": [
      { "rule_set": "ai", "outbound": "proxy" }
    ]
  }
}
```

## 附带脚本与模板

- `scripts/rename_self_mod.js`：Sub-Store 节点重命名脚本（个人改版，源自 FengNinger/substore_rename_rule）
- `scripts/powerfullz-convert.js`：powerfullz 的 Sub-Store 覆写脚本（格式化版，源自 powerfullz/override-rules，版权归原作者）
- `templates/openclash-template.yaml`：Sub-Store 用的 Mihomo 配置模板（不含订阅链接与密钥）

## 本地构建

```bash
python3 scripts/build.py
```

仅依赖 Python 3 标准库。某个上游源拉取失败时会警告并继续；任一分类最终为空则构建失败退出，避免把空规则集提交上来。
