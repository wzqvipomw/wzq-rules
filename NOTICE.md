# 许可与来源说明

本仓库以 GNU General Public License v3.0 发布，见 `LICENSE`。

## 规则数据

`meta/`、`surge/`、`loon/`、`shadowrocket/`、`quantumultx/`、`egern/`、
`singbox/` 下的规则集由 `scripts/build.py` 从以下上游公开列表自动拉取、
去重排序并转换格式生成，内容版权归上游项目及其贡献者：

- [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)
  （GPL-3.0；`meta` 分支的 geosite / geoip 文本列表，
  其数据又来自 v2fly/domain-list-community、Loyalsoldier、gfwlist 等项目）
- [SukkaW/Surge](https://github.com/SukkaW/Surge)（AGPL-3.0；
  经其 GitHub 镜像 [SukkaLab/ruleset.skk.moe](https://github.com/SukkaLab/ruleset.skk.moe)
  拉取 `Clash/` 下的规则文件，用于 `stream-us` / `stream-jp` / `stream-hk` /
  `stream-tw` / `stream-kr` / `stream-eu` / `speedtest` / `sogouinput` 分类，
  以及 `cdn` 分类的一部分）
- [Aethersailor/Custom_OpenClash_Rules](https://github.com/Aethersailor/Custom_OpenClash_Rules)
  （CC BY-SA 4.0；`rule/` 目录下的 `Steam_CDN.list`、`Game_Download_CDN.list`、
  `Encrypted_DNS.list`，用于 `steam-cdn` / `game-download-cdn` / `encrypted-dns` 分类）

- [appshubcc/bett-rules](https://github.com/appshubcc/bett-rules)
  （GPL-3.0；`meta` 分支的 `geo/geosite/fakeip-filter.list` 与
  `geo/geosite/httpdns.list`，用于 `fake-ip-filter` 分类的一部分与 `httpdns` 分类）

各上游数据仍受其各自协议约束（GPL-3.0 / AGPL-3.0 / CC BY-SA 4.0），
本仓库的聚合与格式转换不改变这些协议；使用对应分类时请同时遵守上游协议。

`custom/` 下为手写规则。每个分类的具体来源见 `config/categories.json`
和 `summary.json`。

## 附带脚本

- `scripts/build.py`：本仓库原创，GPL-3.0。
- `scripts/rename_self_mod.js`：Sub-Store 节点重命名脚本，个人改版，
  源自 [FengNinger/substore_rename_rule](https://github.com/FengNinger/substore_rename_rule)。
- `scripts/powerfullz-convert.js`：powerfullz 的 Sub-Store 覆写脚本（格式化版），
  源自 [powerfullz/override-rules](https://github.com/powerfullz/override-rules)，
  版权归原作者。
- `templates/openclash-template.yaml`：个人配置模板，不含订阅链接与密钥。
