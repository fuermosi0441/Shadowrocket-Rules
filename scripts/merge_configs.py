#!/usr/bin/env python3
"""Fetch and merge LingJingMaster (AI/proxy routing) and ddgksf2013 (ad-blocking) Shadowrocket configs."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import urllib.request
from pathlib import Path

LINGJING_URL = "https://raw.githubusercontent.com/LingJingMaster/Shadowrocket-Rules/refs/heads/main/Shadowrocket.conf"
DDGKSF_URL = "https://ddgksf2013.top/Profile/Shadowrocket.conf"

SECTION_RE = re.compile(r"^\[([A-Za-z0-9 _-]+)\]\s*$")


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; Shadowrocket-Rules-Merger/1.0)"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def parse_sections(content: str) -> dict[str, list[str]]:
    """Split an INI-style Shadowrocket config into ordered section line lists."""
    sections: dict[str, list[str]] = {}
    current = "_header"
    sections[current] = []
    for raw_line in content.splitlines():
        line = raw_line.rstrip("\r\n")
        m = SECTION_RE.match(line.strip())
        if m:
            current = m.group(1)
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return sections


def strip_empty_edges(lines: list[str]) -> list[str]:
    start = 0
    end = len(lines)
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return lines[start:end]


def dedup_preserve_order(lines: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            result.append(line)
            continue
        if stripped not in seen:
            seen.add(stripped)
            result.append(line)
    return result


def parse_csv_items(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def merge_general(
    lingjing_general: list[str], update_url: str | None
) -> list[str]:
    out: list[str] = []
    has_update_url = False
    for line in strip_empty_edges(lingjing_general):
        stripped = line.strip()
        if stripped.startswith("update-url"):
            has_update_url = True
            if update_url:
                out.append(f"update-url = {update_url}")
            else:
                out.append(line)
        else:
            out.append(line)
    if update_url and not has_update_url:
        out.insert(0, f"update-url = {update_url}")
    return out


def merge_proxy_groups(lingjing_pg: list[str]) -> list[str]:
    """Keep LingJingMaster's proxy groups and insert AdBlock & Singapore groups."""
    out: list[str] = []
    sg_line = (
        "🇸🇬 狮城节点 = url-test,url=http://www.gstatic.com/generate_204,"
        "interval=600,tolerance=0,timeout=5,"
        "policy-regex-filter=🇸🇬|SG|Singapore|singapore|新加坡|狮城|獅城|坡"
    )
    adblock_line = "🛑 广告拦截 = select,REJECT,DIRECT,🚀 节点选择"
    tiktok_line = "🎵 TikTok = select,🇯🇵 日本节点,🇸🇬 狮城节点,🇺🇸 美国节点,🚀 节点选择,PROXY,DIRECT"
    agedm_line = "🎬 AGE动漫 = select,🇭🇰 香港节点,🇸🇬 狮城节点,🇯🇵 日本节点,DIRECT,🚀 节点选择"

    for line in strip_empty_edges(lingjing_pg):
        stripped = line.strip()
        if stripped.startswith("🚀 节点选择 ="):
            # Include 🇸🇬 狮城节点 in main selector
            if "🇸🇬 狮城节点" not in line:
                line = line.replace("🇺🇸 美国节点,", "🇺🇸 美国节点,🇸🇬 狮城节点,")
            out.append(line)
            continue
        if stripped.startswith("🇺🇸 美国节点 ="):
            out.append(line)
            out.append(sg_line)
            continue
        if stripped.startswith("🌐 其他节点 ="):
            # Exclude Singapore keywords from fallback Other nodes
            if "新加坡" not in line:
                line = line.replace(
                    "沪美|美",
                    "沪美|美|🇸🇬|SG|Singapore|singapore|新加坡|狮城|獅城|坡",
                )
            out.append(line)
            continue
        if stripped.startswith("🧱 DNS 防泄露 ="):
            out.append(adblock_line)
            out.append("")
            out.append(line)
            continue
        if stripped.startswith("📹 油管视频 ="):
            out.append(line)
            out.append("")
            out.append(tiktok_line)
            out.append("")
            out.append(agedm_line)
            continue
        out.append(line)
    return out


def merge_rules(lingjing_rules: list[str], ddgksf_rules: list[str]) -> list[str]:
    """Merge rules: keep LingJingMaster order, place WeChat/BiliBili HTTPDNS whitelist before AdRules, and add AGE动漫 routing."""
    # Extract ddgksf rules that we want to merge
    ddg_quic_rules: list[str] = []
    ddg_ad_rules: list[str] = []
    ddg_extra_rules: list[str] = []

    for line in strip_empty_edges(ddgksf_rules):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "googlevideo.com" in s or "youtubei.googleapis.com" in s:
            ddg_quic_rules.append(s)
        elif "AdRules" in s or s.endswith(",REJECT") or s.endswith(", REJECT"):
            # Route AdRules through 🛑 广告拦截 group for flexible control
            if "AdRules" in s:
                url = s.split(",")[1].strip()
                ddg_ad_rules.append(f"RULE-SET,{url},🛑 广告拦截")
            else:
                ddg_ad_rules.append(s)
        elif "TikTok.list" in s:
            url = s.split(",")[1].strip()
            ddg_extra_rules.append(f"RULE-SET,{url},🎵 TikTok")
        elif "GoogleVoice.list" in s:
            url = s.split(",")[1].strip()
            ddg_extra_rules.append(f"RULE-SET,{url},🇺🇸 美国节点")

    # Rules from LingJingMaster that must precede AdRules so AdRules does not intercept WeChat DNS / local traffic
    pre_ad_rules: list[str] = []
    remaining_lj_rules: list[str] = []
    passed_local_block = False
    for line in strip_empty_edges(lingjing_rules):
        s = line.strip()
        if not passed_local_block:
            pre_ad_rules.append(line)
            if s.startswith("DOMAIN-SUFFIX,ip6.arpa"):
                passed_local_block = True
        else:
            remaining_lj_rules.append(line)

    merged: list[str] = []
    merged.append("# === YouTube 屏蔽 QUIC (来自 ddgksf2013) ===")
    merged.extend(ddg_quic_rules)
    merged.append("")
    merged.append("# === WebRTC / 微信 / 私有网络 & B站视频调度防误杀 (优先于 AdRules) ===")
    merged.extend(pre_ad_rules)
    merged.append("DOMAIN-SUFFIX,httpdns.bilivideo.com,🔒 国内服务")
    merged.append("")
    merged.append("# === 去广告规则 (来自 ddgksf2013) ===")
    merged.extend(ddg_ad_rules)
    merged.append("")
    merged.append("# === AGE动漫 专属分流 (避免走 GEOIP 代理查 DNS 与漏网兜底) ===")
    merged.append("DOMAIN-SUFFIX,wuzhoupai.com,DIRECT")
    merged.append("DOMAIN-SUFFIX,agedm.io,🎬 AGE动漫")
    merged.append("DOMAIN-SUFFIX,xzcs3zlph.com,🎬 AGE动漫")
    merged.append("DOMAIN-KEYWORD,agedm,🎬 AGE动漫")
    merged.append("DOMAIN-SUFFIX,toutiaoimg.com,🔒 国内服务")
    merged.append("DOMAIN-SUFFIX,bdxiguaimg.com,🔒 国内服务")
    merged.append("DOMAIN-SUFFIX,hdslb.com,🔒 国内服务")
    merged.append("DOMAIN-SUFFIX,cache123.com,🔒 国内服务")
    merged.append("")
    merged.append("# === 分流规则 (来自 LingJingMaster + 补充媒体分流) ===")

    inserted_extra = False
    for line in remaining_lj_rules:
        s = line.strip()
        if not inserted_extra and "YouTube.list" in s:
            merged.append(line)
            merged.extend(ddg_extra_rules)
            inserted_extra = True
            continue
        merged.append(line)

    if not inserted_extra and ddg_extra_rules:
        merged.extend(ddg_extra_rules)

    return dedup_preserve_order(merged)


def merge_host(lingjing_host: list[str], ddgksf_host: list[str]) -> list[str]:
    combined = strip_empty_edges(lingjing_host) + [""] + strip_empty_edges(ddgksf_host)
    return dedup_preserve_order(combined)


def merge_url_rewrite(
    lingjing_rewrite: list[str], ddgksf_rewrite: list[str]
) -> list[str]:
    combined = (
        strip_empty_edges(lingjing_rewrite) + [""] + strip_empty_edges(ddgksf_rewrite)
    )
    return dedup_preserve_order(combined)


def normalize_script_line(line: str) -> str:
    """Replace Script-Hub template placeholders in YouTube script with sensible JSON defaults."""
    if "{{{" not in line:
        return line
    replacements = {
        "{{{歌词翻译语言}}}": "zh-Hans",
        "{{{字幕翻译语言}}}": "zh-Hans",
        "{{{屏蔽上传按钮}}}": "true",
        "{{{屏蔽选段按钮}}}": "true",
        "{{{屏蔽Shorts按钮}}}": "false",
        "{{{启用调试模式}}}": "false",
    }
    for k, v in replacements.items():
        line = line.replace(k, v)
    return line


def merge_script(ddgksf_script: list[str]) -> list[str]:
    return [normalize_script_line(line) for line in strip_empty_edges(ddgksf_script)]


def merge_mitm(lingjing_mitm: list[str], ddgksf_mitm: list[str]) -> list[str]:
    hostnames: list[str] = []
    other_lines: list[str] = []

    for section in (lingjing_mitm, ddgksf_mitm):
        for line in strip_empty_edges(section):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith(("ca-passphrase", "ca-p12")):
                continue
            if s.startswith("hostname"):
                _, _, rhs = s.partition("=")
                for item in parse_csv_items(rhs):
                    if item not in hostnames:
                        hostnames.append(item)
            else:
                if s not in other_lines:
                    other_lines.append(s)

    out: list[str] = []
    if hostnames:
        out.append(f"hostname = {', '.join(hostnames)}")
    out.extend(other_lines)
    return out


# Portable OpenClash policies. Keep node credentials out of the generated profile.
def sync_policies(profile: str) -> str:
    additions = {
        "🤖 AI 服务": [
            "🇺🇸 美国节点",
            "🚀 节点选择",
            "🇯🇵 日本节点",
            "🇸🇬 狮城节点"
        ],
        "📹 油管视频": [
            "🚀 节点选择",
            "🇭🇰 香港节点",
            "🇯🇵 日本节点",
            "🇺🇸 美国节点"
        ],
        "🐱 代码托管": [
            "🚀 节点选择",
            "🇭🇰 香港节点",
            "🇸🇬 狮城节点",
            "🇺🇸 美国节点"
        ]
    }
    media = {
        "Netflix": "🎬 Netflix = select,🇸🇬 狮城节点,🇭🇰 香港节点,🇹🇼 台湾节点,🇯🇵 日本节点,🇺🇸 美国节点,🚀 节点选择,DIRECT,PROXY",
        "Disney": "🏰 Disney+ = select,🇸🇬 狮城节点,🇭🇰 香港节点,🇹🇼 台湾节点,🇯🇵 日本节点,🇺🇸 美国节点,🚀 节点选择,DIRECT,PROXY",
        "HBO": "📺 HBO Max = select,🇺🇸 美国节点,🇸🇬 狮城节点,🇭🇰 香港节点,🇹🇼 台湾节点,🇯🇵 日本节点,🚀 节点选择,DIRECT,PROXY,policy-regex-filter=🇭🇰|HK|Hong|hong|香港|深港|沪港|京港|港|🇹🇼|TW|TWN|Taiwan|Taipei|taiwan|台湾|台灣|台北|台中|新北|彰化|🇸🇬|SG|Singapore|singapore|新加坡|狮城|獅城|坡",
        "PrimeVideo": "📦 Prime Video = select,🇺🇸 美国节点,🇯🇵 日本节点,🇸🇬 狮城节点,🇭🇰 香港节点,🇹🇼 台湾节点,🚀 节点选择,DIRECT,PROXY",
        "Spotify": "🎵 Spotify = select,🇭🇰 香港节点,🇸🇬 狮城节点,🇹🇼 台湾节点,🇯🇵 日本节点,🇺🇸 美国节点,🚀 节点选择,DIRECT,PROXY",
        "AppleTV": "🍎 Apple TV = select,🇺🇸 美国节点,🇯🇵 日本节点,🇸🇬 狮城节点,🇭🇰 香港节点,🇹🇼 台湾节点,🚀 节点选择,DIRECT,PROXY"
    }
    explicit = [
        "DOMAIN-SUFFIX,schwab.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,schwab.com.cn,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,schwab.com.hk,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,schwab.co.uk,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,tdameritrade.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,thinkorswim.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,interactivebrokers.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,interactivebrokers.com.hk,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,interactivebrokers.com.sg,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,interactivebrokers.co.uk,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,ibkr.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,fidelity.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,etrade.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,robinhood.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,webull.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,tastytrade.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,tradestation.com,🇺🇸 美国券商",
        "DOMAIN-SUFFIX,no-mad-sub.one,DIRECT",
        "DOMAIN-SUFFIX,antigravity.google,🤖 AI 服务",
        "DOMAIN-SUFFIX,antigravity-pa.googleapis.com,🤖 AI 服务",
        "DOMAIN-SUFFIX,cloudcode-pa.googleapis.com,🤖 AI 服务",
        "DOMAIN-SUFFIX,daily-cloudcode-pa.sandbox.googleapis.com,🤖 AI 服务",
        "DOMAIN-KEYWORD,antigravity,🤖 AI 服务",
        "DOMAIN-SUFFIX,muse.ai,🤖 AI 服务",
        "DOMAIN-SUFFIX,muse.app,🤖 AI 服务",
        "DOMAIN-SUFFIX,grok.com,🤖 AI 服务",
        "DOMAIN-SUFFIX,grok.x.ai,🤖 AI 服务",
        "DOMAIN-SUFFIX,discomax.com,📺 HBO Max",
        "DOMAIN-SUFFIX,hbomax.eu,📺 HBO Max",
        "DOMAIN-SUFFIX,hboprod.com,📺 HBO Max",
        "DOMAIN-SUFFIX,hbolacontent.net,📺 HBO Max"
    ]
    groups, rest = profile.split("[Rule]\n", 1)
    rules, tail = rest.split("\n[Host]", 1)
    names = {line.split(" = ")[0] for line in media.values()}
    output = []
    for line in groups.rstrip().splitlines():
        name = line.partition(" = ")[0]
        if name in names:
            continue
        if name in additions:
            items = line.split(",")
            missing = [item for item in additions[name] if item not in items]
            idx = next((i for i, item in enumerate(items) if item in ("PROXY", "DIRECT", "REJECT")), len(items))
            items[idx:idx] = missing
            line = ",".join(items)
        output.append(line)
    if not any(line.startswith("🇺🇸 美国券商 =") for line in output):
        output.append("🇺🇸 美国券商 = select,🇭🇰 香港节点,🇸🇬 狮城节点,🇺🇸 美国节点,🚀 节点选择,DIRECT")
    output.extend(media.values())
    output.extend(["", "[Rule]", *explicit])
    for line in rules.split("\n"):
        if line in explicit:
            continue
        if line.startswith("RULE-SET,"):
            key = line.split(",")[1].split("/")[-1].removesuffix(".list")
            if key in media:
                line = line.split(",")[0] + "," + line.split(",")[1] + "," + media[key].split(" = ")[0]
        output.append(line)
    return "\n".join(output) + "\n[Host]" + tail


def build_merged_config(
    lingjing_text: str, ddgksf_text: str, update_url: str | None = None
) -> str:
    lj = parse_sections(lingjing_text)
    ddg = parse_sections(ddgksf_text)

    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    parts: list[str] = [
        "# Shadowrocket 融合配置（AI 分流 + 去广告）",
        "# 融合来源：",
        f"#   1. LingJingMaster (AI/谷歌/银行/开发分流 & DNS/WebRTC 防泄露): {LINGJING_URL}",
        f"#   2. ddgksf2013 (Cats-Team AdRules 去广告 & YouTube 去广告脚本): {DDGKSF_URL}",
        f"# 自动生成时间: {now_utc}",
        "# 使用说明：导入后添加自己的节点或订阅即可；如需 YouTube 去广告请开启 HTTPS 解密 (MITM)。",
        "",
        "[General]",
        *merge_general(lj.get("General", []), update_url),
        "",
        "[Proxy]",
        *strip_empty_edges(lj.get("Proxy", [])),
        "",
        "[Proxy Group]",
        *merge_proxy_groups(lj.get("Proxy Group", [])),
        "",
        "[Rule]",
        *merge_rules(lj.get("Rule", []), ddg.get("Rule", [])),
        "",
        "[Host]",
        *merge_host(lj.get("Host", []), ddg.get("Host", [])),
        "",
        "[URL Rewrite]",
        *merge_url_rewrite(lj.get("URL Rewrite", []), ddg.get("URL Rewrite", [])),
        "",
        "[Script]",
        *merge_script(ddg.get("Script", [])),
        "",
        "[MITM]",
        *merge_mitm(lj.get("MITM", []), ddg.get("MITM", [])),
        "",
    ]
    return sync_policies("\n".join(parts))


def refresh_online_rules(existing: str, upstream: str) -> str:
    """Only refresh unambiguous URLs inside [Rule], keeping local order and policies."""
    from urllib.parse import urlsplit

    def references(text):
        active = False
        for index, line in enumerate(text.splitlines(keepends=True)):
            if line.strip().startswith("["):
                active = line.strip() == "[Rule]"
            if not active or not line.startswith(("RULE-SET,", "DOMAIN-SET,")):
                continue
            kind, url, *_ = line.split(",")
            parts = urlsplit(url)
            if parts.scheme != "https" or parts.query or parts.fragment:
                continue
            path = parts.path.strip("/").split("/")
            owner = tuple(path[:2]) if parts.hostname == "raw.githubusercontent.com" else ()
            yield index, (kind, parts.netloc, owner, path[-1]), url

    urls = {}
    for _, key, url in references(upstream):
        urls.setdefault(key, set()).add(url)
    lines = existing.splitlines(keepends=True)
    for index, key, url in references(existing):
        options = urls.get(key, set())
        if len(options) == 1:
            lines[index] = lines[index].replace(url, next(iter(options)), 1)
    return "".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge Shadowrocket configs.")
    parser.add_argument(
        "-o",
        "--output",
        default="Shadowrocket.conf",
        help="Output path for merged Shadowrocket.conf",
    )
    parser.add_argument(
        "--update-url",
        default=os.environ.get("SHADOWROCKET_UPDATE_URL") or None,
        help="Optional remote raw URL for [General] update-url",
    )
    parser.add_argument(
        "--lingjing-file",
        help="Optional local file path instead of fetching LingJingMaster URL",
    )
    parser.add_argument(
        "--ddgksf-file",
        help="Optional local file path instead of fetching ddgksf2013 URL",
    )
    args = parser.parse_args()

    lingjing_text = (
        Path(args.lingjing_file).read_text(encoding="utf-8")
        if args.lingjing_file
        else fetch_text(LINGJING_URL)
    )
    ddgksf_text = (
        Path(args.ddgksf_file).read_text(encoding="utf-8")
        if args.ddgksf_file
        else fetch_text(DDGKSF_URL)
    )

    merged = build_merged_config(lingjing_text, ddgksf_text, update_url=args.update_url)
    output = Path(args.output)
    if output.is_file():
        merged = refresh_online_rules(output.read_text(encoding="utf-8"), merged)
    output.write_text(merged, encoding="utf-8")
    print(f"Generated {args.output} ({len(merged.splitlines())} lines)")


if __name__ == "__main__":
    main()
