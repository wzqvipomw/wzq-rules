# custom/ 手写规则

这里放手写维护的规则，构建时由 `scripts/build.py` 合并进对应分类，
再生成各客户端格式。改这里的文件不会被自动构建覆盖。

## 怎么用

- 文件名与分类名一致：`custom/<分类名>.list` 会自动合并进该分类，
  例如往 `custom/ai.list` 里加一行，`ai` 分类的所有客户端格式都会带上。
- 分类定义在 `config/categories.json`。`fake-ip-filter` 没有上游来源，
  它的全部内容来自 `custom/fake-ip-filter.list`。
- 想新增一个纯手写分类（比如自己的直连/代理/拦截名单）：
  1. 建 `custom/direct.list`（或 `proxy-custom.list`、`reject.list` 等）写入规则；
  2. 在 `config/categories.json` 里加一条分类，`custom` 字段指向该文件，
     不写 `geosite`/`geoip` 即为纯手写分类；
  3. 提交后等自动构建（或本地跑 `python3 scripts/build.py`）生成各格式。
- `direct.list`、`proxy.list`、`reject.list` 三个模板文件默认只有注释，
  未在 categories.json 中引用时不会生成任何规则集，填了内容记得按上面第 2 步引用。

## 格式

一行一条，支持 classical 写法（推荐）和 geosite 写法，`#` 开头为注释：

```
DOMAIN-SUFFIX,example.com      # 域名后缀（含子域）
DOMAIN,www.example.com         # 精确域名
DOMAIN-KEYWORD,example         # 域名关键字
IP-CIDR,203.0.113.0/24         # IPv4 段（可带 ,no-resolve，会被忽略）
IP-CIDR6,2001:db8::/32         # IPv6 段
+.example.com                  # geosite 写法，等同 DOMAIN-SUFFIX
full:www.example.com           # geosite 写法，等同 DOMAIN
keyword:example                # geosite 写法，等同 DOMAIN-KEYWORD
```

注意：

- 不要写策略（DIRECT/PROXY/REJECT），策略由引用规则集的客户端配置决定。
- 与上游重复的条目会自动去重；输出按字母序排序，文件里顺序随意。
- 写错的行构建时会警告并跳过，不会让整次构建失败（分类最终为空才会失败）。
