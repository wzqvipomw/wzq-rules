#!/usr/bin/env python3
"""Build multi-client proxy rule sets from public upstream lists.

Rule data comes from MetaCubeX/meta-rules-dat (meta branch, text lists).
This script only reformats that data; it contains no rule data of its own
except the small hand-written fake-ip-filter category below.

Usage: python3 scripts/build.py
Outputs are written relative to the repository root (parent of scripts/).
Only the Python standard library is used.
"""

import ipaddress
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEOSITE = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/{}.list"
GEOIP = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/{}.list"
USER_AGENT = "wzq-rules-builder/1.0 (+https://github.com/wzqvipomw/wzq-rules)"

# category -> {"geosite": [...], "geoip": [...], "note": str}
CATEGORIES = {
    "ai": {"geosite": ["category-ai-!cn"]},
    "apple": {"geosite": ["apple"]},
    "apple-cn": {"geosite": ["apple@cn"]},
    "bahamut": {"geosite": ["bahamut"]},
    "bilibili": {"geosite": ["bilibili"]},
    "cdn": {"geosite": ["category-cdn-!cn"]},
    "cloudflare": {"geosite": ["cloudflare"], "geoip": ["cloudflare"]},
    "cn": {"geosite": ["cn"]},
    "cncidr": {"geoip": ["cn"]},
    "crypto": {"geosite": ["category-cryptocurrency"]},
    "dazn": {"geosite": ["dazn"]},
    "abema": {"geosite": ["abema"]},
    "disney": {"geosite": ["disney"]},
    "douyin": {"geosite": ["douyin"]},
    "ecommerce": {"geosite": ["category-ecommerce"]},
    "finance": {"geosite": ["category-finance"]},
    "forum": {"geosite": ["category-forums"]},
    "games": {"geosite": ["category-games"]},
    "games-cn": {"geosite": ["category-games@cn"]},
    "gfw": {"geosite": ["gfw"]},
    "github": {"geosite": ["github"]},
    "google": {"geosite": ["google"]},
    "hulu": {"geosite": ["hulu"]},
    "microsoft": {"geosite": ["microsoft"]},
    "microsoft-cn": {"geosite": ["microsoft@cn"]},
    "netflix": {"geosite": ["netflix"]},
    "onedrive": {"geosite": ["onedrive"]},
    "paypal": {"geosite": ["paypal"]},
    "primevideo": {"geosite": ["primevideo"]},
    "private": {"geosite": ["private"], "geoip": ["private"]},
    "proxy": {"geosite": ["geolocation-!cn"]},
    "socialmedia": {"geosite": ["category-social-media-!cn"]},
    "socialmedia-cn": {"geosite": ["category-social-media-cn"]},
    "spotify": {"geosite": ["spotify"]},
    "telegram": {"geosite": ["telegram"], "geoip": ["telegram"]},
    "tiktok": {"geosite": ["tiktok"]},
    "twitch": {"geosite": ["twitch"]},
    "twitter": {"geosite": ["twitter"]},
    "youtube": {"geosite": ["youtube"]},
    "adrules": {"geosite": ["category-ads-all"]},
}

# Hand-written, original: domains that should bypass Fake-IP so the client
# resolves them to real addresses (LAN, NTP, connectivity checks, push).
FAKE_IP_FILTER = [
    "+.lan",
    "+.local",
    "+.home.arpa",
    "+.direct",
    "localhost",
    "+.msftconnecttest.com",
    "+.msftncsi.com",
    "+.push.apple.com",
    "+.pool.ntp.org",
    "time.apple.com",
    "time.windows.com",
    "+.stun.*.*",
    "keyword:stun",
    "+.srv.nintendo.net",
    "+.xboxlive.com",
    "+.battle.net",
]

# Categories with more rules than this skip the duplicated classical copies
# (surge/loon/shadowrocket/quantumultx/egern) to keep the repo small.
# Those clients can reference meta/<name>.list directly: the classical
# RULE-SET syntax is the same. meta + singbox outputs are always written.
LARGE_THRESHOLD = 4000


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_geosite(text, acc):
    """Parse geosite text format into acc dict of sets.

    Line forms: '+.example.com' suffix, 'full:example.com' / plain domain
    exact, 'keyword:foo', 'regexp:...' (skipped: not portable), '# comment'.
    """
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("+."):
            acc["suffix"].add(line[2:].lower())
        elif line.startswith("full:"):
            acc["domain"].add(line[5:].lower())
        elif line.startswith("keyword:"):
            acc["keyword"].add(line[8:].lower())
        elif line.startswith("regexp:"):
            acc["regexp_skipped"] += 1
        elif ":" in line and "://" not in line:
            # Unknown typed entry; keep the value as an exact domain only
            # if it looks like one, otherwise skip it.
            value = line.split(":", 1)[1].lower()
            if "." in value and " " not in value:
                acc["domain"].add(value)
        else:
            acc["domain"].add(line.lower())


def parse_geoip(text, acc):
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            net = ipaddress.ip_network(line, strict=False)
        except ValueError:
            print(f"  warn: skipping invalid CIDR {line!r}", file=sys.stderr)
            continue
        acc["ip4" if net.version == 4 else "ip6"].add(str(net))


def new_acc():
    return {
        "suffix": set(),
        "domain": set(),
        "keyword": set(),
        "ip4": set(),
        "ip6": set(),
        "regexp_skipped": 0,
    }


def sorted_rules(acc):
    return {
        "suffix": sorted(acc["suffix"]),
        "domain": sorted(acc["domain"]),
        "keyword": sorted(acc["keyword"]),
        "ip4": sorted(acc["ip4"], key=lambda c: (ipaddress.ip_network(c).network_address, ipaddress.ip_network(c).prefixlen)),
        "ip6": sorted(acc["ip6"], key=lambda c: (ipaddress.ip_network(c).network_address, ipaddress.ip_network(c).prefixlen)),
    }


def count(rules):
    return sum(len(rules[k]) for k in ("suffix", "domain", "keyword", "ip4", "ip6"))


def classical_lines(rules):
    lines = [f"DOMAIN-SUFFIX,{d}" for d in rules["suffix"]]
    lines += [f"DOMAIN,{d}" for d in rules["domain"]]
    lines += [f"DOMAIN-KEYWORD,{k}" for k in rules["keyword"]]
    lines += [f"IP-CIDR,{c},no-resolve" for c in rules["ip4"]]
    lines += [f"IP-CIDR6,{c},no-resolve" for c in rules["ip6"]]
    return lines


def quanx_lines(rules):
    lines = [f"HOST-SUFFIX,{d}" for d in rules["suffix"]]
    lines += [f"HOST,{d}" for d in rules["domain"]]
    lines += [f"HOST-KEYWORD,{k}" for k in rules["keyword"]]
    lines += [f"IP-CIDR,{c}" for c in rules["ip4"]]
    lines += [f"IP6-CIDR,{c}" for c in rules["ip6"]]
    return lines


def yaml_payload(items):
    out = ["payload:"]
    out += [f"  - '{item}'" for item in items]
    return "\n".join(out) + "\n"


def egern_yaml(rules):
    out = ["no_resolve: true"]
    sections = [
        ("domain_suffix_set", rules["suffix"]),
        ("domain_set", rules["domain"]),
        ("domain_keyword_set", rules["keyword"]),
        ("ip_cidr_set", rules["ip4"]),
        ("ip_cidr6_set", rules["ip6"]),
    ]
    for key, items in sections:
        if not items:
            continue
        out.append(f"{key}:")
        out += [f"  - '{item}'" for item in items]
    return "\n".join(out) + "\n"


def singbox_json(rules):
    rule = {}
    if rules["domain"]:
        rule["domain"] = rules["domain"]
    if rules["suffix"]:
        # sing-box >= 1.9: a domain_suffix without a leading dot matches the
        # domain itself and all subdomains, exactly like DOMAIN-SUFFIX.
        rule["domain_suffix"] = rules["suffix"]
    if rules["keyword"]:
        rule["domain_keyword"] = rules["keyword"]
    cidrs = rules["ip4"] + rules["ip6"]
    if cidrs:
        rule["ip_cidr"] = cidrs
    doc = {"version": 3, "rules": [rule] if rule else []}
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_category(name, spec):
    acc = new_acc()
    sources = []
    for gs in spec.get("geosite", []):
        url = GEOSITE.format(urllib.parse.quote(gs, safe="@!"))
        try:
            parse_geosite(fetch(url), acc)
            sources.append(f"geosite:{gs}")
        except Exception as exc:  # keep going; empty check happens later
            print(f"  warn: fetch failed {url}: {exc}", file=sys.stderr)
    for gi in spec.get("geoip", []):
        url = GEOIP.format(urllib.parse.quote(gi, safe="@!"))
        try:
            parse_geoip(fetch(url), acc)
            sources.append(f"geoip:{gi}")
        except Exception as exc:
            print(f"  warn: fetch failed {url}: {exc}", file=sys.stderr)
    for line in spec.get("inline", []):
        parse_geosite(line, acc)
    if spec.get("inline"):
        sources.append("inline (hand-written)")

    rules = sorted_rules(acc)
    total = count(rules)
    if total == 0:
        raise SystemExit(f"error: category {name!r} ended up empty; aborting")
    if acc["regexp_skipped"]:
        print(f"  note: {name}: skipped {acc['regexp_skipped']} regexp entries (not portable)")

    classical = "\n".join(classical_lines(rules)) + "\n"
    write(ROOT / "meta" / f"{name}.list", classical)
    domain_items = [f"+.{d}" for d in rules["suffix"]] + rules["domain"]
    if domain_items:
        write(ROOT / "meta" / "domain" / f"{name}.yaml", yaml_payload(sorted(domain_items)))
    ip_items = rules["ip4"] + rules["ip6"]
    if ip_items:
        write(ROOT / "meta" / "ipcidr" / f"{name}.yaml", yaml_payload(ip_items))
    write(ROOT / "singbox" / f"{name}.json", singbox_json(rules))

    if total <= LARGE_THRESHOLD:
        for client in ("surge", "loon", "shadowrocket"):
            write(ROOT / client / f"{name}.list", classical)
        write(ROOT / "quantumultx" / f"{name}.list", "\n".join(quanx_lines(rules)) + "\n")
        write(ROOT / "egern" / f"{name}.yaml", egern_yaml(rules))
    else:
        print(f"  note: {name}: {total} rules > {LARGE_THRESHOLD}, "
              "skipping duplicated surge/loon/shadowrocket/quantumultx/egern copies")

    return total, sources


def main():
    summary = {}
    cats = dict(CATEGORIES)
    cats["fake-ip-filter"] = {"inline": FAKE_IP_FILTER}
    for name in sorted(cats):
        total, sources = build_category(name, cats[name])
        summary[name] = {"count": total, "sources": sources}
        print(f"{name}: {total} rules ({', '.join(sources)})")
    write(ROOT / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(f"done: {len(summary)} categories, {sum(v['count'] for v in summary.values())} rules total")


if __name__ == "__main__":
    main()
