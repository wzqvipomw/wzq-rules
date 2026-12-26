#!/usr/bin/env python3
"""Build multi-client proxy rule sets from public upstream lists.

Category definitions live in config/categories.json (name, description,
geosite/geoip/remote sources, formats to generate). Rule data comes from
MetaCubeX/meta-rules-dat (meta branch, text lists) and from the public
remote lists named per category (SukkaLab/ruleset.skk.moe mirror of
SukkaW/Surge, Aethersailor/Custom_OpenClash_Rules); hand-written additions
in custom/<category>.list are merged into the matching category.

Usage: python3 scripts/build.py
Outputs are written relative to the repository root (parent of scripts/).
Only the Python standard library is used. Output is deterministic:
categories are processed in name order and every rule list is sorted.
"""

import datetime
import ipaddress
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "categories.json"
CUSTOM_DIR = ROOT / "custom"
GEOSITE = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/{}.list"
GEOIP = "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/{}.list"
USER_AGENT = "wzq-rules-builder/1.0 (+https://github.com/wzqvipomw/wzq-rules)"

# Directories that contain only generated files. They are cleared before
# each build so removed/renamed categories do not leave stale outputs.
GENERATED_DIRS = [
    ROOT / "meta",
    ROOT / "meta" / "domain",
    ROOT / "meta" / "ipcidr",
    ROOT / "surge",
    ROOT / "loon",
    ROOT / "shadowrocket",
    ROOT / "quantumultx",
    ROOT / "egern",
    ROOT / "singbox",
]

KNOWN_FORMATS = {
    "meta", "meta-domain", "meta-ipcidr",
    "surge", "loon", "shadowrocket", "quantumultx", "egern", "singbox",
}


def fail(message):
    raise SystemExit(f"error: {message}")


def load_config():
    if not CONFIG_PATH.is_file():
        fail(f"config not found: {CONFIG_PATH.relative_to(ROOT)}")
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"config/categories.json is not valid JSON: {exc}")
    categories = config.get("categories")
    if not isinstance(categories, list) or not categories:
        fail("config/categories.json: 'categories' must be a non-empty list")
    seen = set()
    for entry in categories:
        name = entry.get("name")
        if not name or not isinstance(name, str):
            fail(f"config/categories.json: category without a name: {entry!r}")
        if name in seen:
            fail(f"config/categories.json: duplicate category name {name!r}")
        seen.add(name)
        formats = entry.get("formats")
        if not isinstance(formats, list) or not formats:
            fail(f"category {name!r}: 'formats' must be a non-empty list")
        unknown = set(formats) - KNOWN_FORMATS
        if unknown:
            fail(f"category {name!r}: unknown format(s) {sorted(unknown)}; "
                 f"known formats: {sorted(KNOWN_FORMATS)}")
        remote = entry.get("remote", [])
        if not isinstance(remote, list):
            fail(f"category {name!r}: 'remote' must be a list")
        for src in remote:
            if not isinstance(src, dict) or not str(src.get("url", "")).startswith(
                    ("https://", "http://")):
                fail(f"category {name!r}: remote source needs an http(s) 'url': {src!r}")
            if src.get("format", "classical") not in ("classical", "domainset"):
                fail(f"category {name!r}: remote format must be classical/domainset: {src!r}")
        if not (entry.get("geosite") or entry.get("geoip") or entry.get("custom")
                or remote):
            fail(f"category {name!r}: needs at least one of geosite/geoip/custom/remote")
    return sorted(categories, key=lambda e: e["name"])


def fetch(url):
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                text = resp.read().decode("utf-8", errors="replace")
            if text.strip():
                return text
            last = ValueError("empty response")
        except Exception as e:
            last = e
    raise last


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


def parse_custom(text, acc, source_name):
    """Parse a hand-written custom/<category>.list file into acc.

    Accepts classical lines (DOMAIN-SUFFIX/DOMAIN/DOMAIN-KEYWORD/IP-CIDR/
    IP-CIDR6, extra parameters such as no-resolve are ignored) and geosite
    lines (+.domain, full:domain, keyword:foo). Bad lines warn and skip.
    """
    added = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        upper = line.upper()
        handled = True
        if upper.startswith(("DOMAIN-SUFFIX,", "DOMAIN,", "DOMAIN-KEYWORD,",
                             "IP-CIDR,", "IP-CIDR6,")):
            kind, _, rest = line.partition(",")
            value = rest.split(",")[0].strip().lower()
            kind = kind.upper()
            if kind == "DOMAIN-SUFFIX":
                acc["suffix"].add(value)
            elif kind == "DOMAIN":
                acc["domain"].add(value)
            elif kind == "DOMAIN-KEYWORD":
                acc["keyword"].add(value)
            else:
                try:
                    net = ipaddress.ip_network(value, strict=False)
                except ValueError:
                    print(f"  warn: {source_name}:{lineno}: invalid CIDR {value!r}, skipped",
                          file=sys.stderr)
                    handled = False
                else:
                    acc["ip4" if net.version == 4 else "ip6"].add(str(net))
        elif line.startswith(("+.", "full:", "keyword:")):
            parse_geosite(line, acc)
        else:
            print(f"  warn: {source_name}:{lineno}: unrecognized line {line!r}, skipped",
                  file=sys.stderr)
            handled = False
        if handled:
            added += 1
    return added


def parse_remote(text, acc, fmt):
    """Parse a public remote rule list into acc. Returns (added, skipped).

    fmt 'classical': DOMAIN-SUFFIX/DOMAIN/DOMAIN-KEYWORD/IP-CIDR/IP-CIDR6
    lines (extra parameters such as no-resolve are ignored); plain and
    '+.' domain lines are also accepted. Other rule types that this
    multi-client model cannot represent (PROCESS-NAME, DOMAIN-WILDCARD,
    URL-REGEX, ...) are skipped and counted by type.
    fmt 'domainset': '+.example.com' suffix lines and plain exact domains
    (Sukka domainset / geosite text style).
    """
    added = 0
    skipped = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if fmt == "domainset":
            if line.startswith("+."):
                acc["suffix"].add(line[2:].lower())
            elif line.startswith("*.") and "*" not in line[2:]:
                acc["suffix"].add(line[2:].lower())
            elif "," not in line and " " not in line:
                acc["domain"].add(line.lower())
            else:
                skipped["domainset-other"] = skipped.get("domainset-other", 0) + 1
                continue
            added += 1
            continue
        kind, sep, rest = line.partition(",")
        kind = kind.strip().upper()
        if sep and kind in ("DOMAIN-SUFFIX", "DOMAIN", "DOMAIN-KEYWORD",
                            "IP-CIDR", "IP-CIDR6"):
            value = rest.split(",")[0].strip().lower()
            if kind == "DOMAIN-SUFFIX":
                acc["suffix"].add(value)
            elif kind == "DOMAIN":
                acc["domain"].add(value)
            elif kind == "DOMAIN-KEYWORD":
                acc["keyword"].add(value)
            else:
                try:
                    net = ipaddress.ip_network(value, strict=False)
                except ValueError:
                    skipped["invalid-cidr"] = skipped.get("invalid-cidr", 0) + 1
                    continue
                acc["ip4" if net.version == 4 else "ip6"].add(str(net))
            added += 1
        elif line.startswith("+."):
            acc["suffix"].add(line[2:].lower())
            added += 1
        elif sep:
            skipped[kind or "unknown"] = skipped.get(kind or "unknown", 0) + 1
        elif " " not in line:
            acc["domain"].add(line.lower())
            added += 1
        else:
            skipped["unrecognized"] = skipped.get("unrecognized", 0) + 1
    return added, skipped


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


def clean_generated():
    for directory in GENERATED_DIRS:
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if path.is_file() and path.suffix in (".list", ".yaml", ".json"):
                path.unlink()


def build_category(spec):
    name = spec["name"]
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

    for src in spec.get("remote", []):
        url = src["url"]
        label = src.get("label") or url
        try:
            added, skipped = parse_remote(fetch(url), acc,
                                          src.get("format", "classical"))
        except Exception as exc:  # keep going; empty check happens later
            print(f"  warn: fetch failed {url}: {exc}", file=sys.stderr)
            continue
        sources.append(label)
        if skipped:
            detail = ", ".join(f"{k} x{v}" for k, v in sorted(skipped.items()))
            print(f"  note: {name}: {label}: skipped {sum(skipped.values())} "
                  f"non-portable/bad lines ({detail})")

    # Hand-written overrides: the explicit 'custom' file from the config,
    # plus custom/<name>.list if it exists (same file is only read once).
    custom_paths = []
    if spec.get("custom"):
        custom_paths.append(ROOT / spec["custom"])
    auto_custom = CUSTOM_DIR / f"{name}.list"
    if auto_custom not in custom_paths:
        custom_paths.append(auto_custom)
    for path in custom_paths:
        if path.is_file():
            added = parse_custom(path.read_text(encoding="utf-8"), acc,
                                 str(path.relative_to(ROOT)))
            if added:
                sources.append(f"custom:{path.relative_to(ROOT)}")
        elif spec.get("custom") and path == ROOT / spec["custom"]:
            fail(f"category {name!r}: custom file not found: {spec['custom']}")

    rules = sorted_rules(acc)
    total = count(rules)
    if total == 0:
        fail(f"category {name!r} ended up empty "
             f"(sources tried: {', '.join(sources) or 'none'}); aborting "
             "so an empty rule set is never committed")
    if acc["regexp_skipped"]:
        print(f"  note: {name}: skipped {acc['regexp_skipped']} regexp entries (not portable)")

    formats = set(spec["formats"])
    classical = "\n".join(classical_lines(rules)) + "\n"
    if "meta" in formats:
        write(ROOT / "meta" / f"{name}.list", classical)
    if "meta-domain" in formats:
        domain_items = [f"+.{d}" for d in rules["suffix"]] + rules["domain"]
        if domain_items:
            write(ROOT / "meta" / "domain" / f"{name}.yaml",
                  yaml_payload(sorted(domain_items)))
    if "meta-ipcidr" in formats:
        ip_items = rules["ip4"] + rules["ip6"]
        if ip_items:
            write(ROOT / "meta" / "ipcidr" / f"{name}.yaml", yaml_payload(ip_items))
    if "singbox" in formats:
        write(ROOT / "singbox" / f"{name}.json", singbox_json(rules))
    for client in ("surge", "loon", "shadowrocket"):
        if client in formats:
            write(ROOT / client / f"{name}.list", classical)
    if "quantumultx" in formats:
        write(ROOT / "quantumultx" / f"{name}.list",
              "\n".join(quanx_lines(rules)) + "\n")
    if "egern" in formats:
        write(ROOT / "egern" / f"{name}.yaml", egern_yaml(rules))

    return total, sources


def main():
    categories = load_config()
    clean_generated()
    summary_categories = {}
    for spec in categories:
        total, sources = build_category(spec)
        summary_categories[spec["name"]] = {
            "description": spec.get("description", ""),
            "count": total,
            "sources": sources,
            "formats": spec["formats"],
        }
        print(f"{spec['name']}: {total} rules ({', '.join(sources)})")
    summary = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
        "total_rules": sum(v["count"] for v in summary_categories.values()),
        "categories": summary_categories,
    }
    write(ROOT / "summary.json",
          json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(f"done: {len(summary_categories)} categories, "
          f"{summary['total_rules']} rules total")


if __name__ == "__main__":
    main()
