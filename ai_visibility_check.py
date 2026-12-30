#!/usr/bin/env python3
"""ai-visibility-check: see your website the way AI assistants do.

AI crawlers (GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot) generally do not run JavaScript.
If your content only appears after JavaScript runs, these assistants may see an almost empty page.
This tool fetches your pages without JavaScript and reports what they can actually read.

Usage:
  python3 ai_visibility_check.py example.com
  python3 ai_visibility_check.py example.com --pages / /pricing /about
  python3 ai_visibility_check.py example.com --json

No dependencies (Python 3.9+ standard library only). Read-only: it only sends normal GET requests.
"""
import argparse, json, re, sys, urllib.error, urllib.request

AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Googlebot", "Bingbot"]
UA = "Mozilla/5.0 (compatible; ai-visibility-check/1.0; +https://github.com/ryoosari/ai-visibility-check)"

def fetch(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25)
        return r.status, r.read(3_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        reason = getattr(e, "reason", e)
        return 0, f"CONNECTION_ERROR: {reason}"

def looks_like_html(text):
    return "<html" in text[:1000].lower() or "<!doctype html" in text[:200].lower()

def check_page(base, path):
    status, html = fetch(base + path)
    visible = re.sub(r"<script(?![^>]*ld\+json).*?</script>|<style.*?</style>|<noscript.*?</noscript>|<template.*?</template>", " ", html, flags=re.S | re.I)
    words = len(re.sub(r"<[^>]+>", " ", visible).split())
    ld_types = []
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", html, re.S | re.I):
        ld_types += re.findall(r'"@type"\s*:\s*"([^"]+)"', block)
    def meta(pattern):
        m = re.search(pattern, html, re.I | re.S)
        return m.group(1).strip() if m else ""
    return {
        "path": path, "status": status, "words": words,
        "title": meta(r"<title[^>]*>(.*?)</title>"),
        "description": meta(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)'),
        "canonical": meta(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']*)'),
        "structured_data": sorted(set(ld_types)),
        "noindex": bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex', html, re.I)),
    }

def robots_blocks(robots, bot):
    """True if robots.txt has a group for this bot (or *) that disallows the whole site."""
    groups, current = [], None
    for line in robots.splitlines():
        line = line.split("#")[0].strip()
        if not line or ":" not in line: continue
        k, v = [x.strip() for x in line.split(":", 1)]
        if k.lower() == "user-agent":
            if current is None or current["rules"]: current = {"agents": [], "rules": []}; groups.append(current)
            current["agents"].append(v.lower())
        elif current is not None and k.lower() in ("allow", "disallow"):
            current["rules"].append((k.lower(), v))
    def verdict(group): return any(k == "disallow" and v == "/" for k, v in group["rules"]) and not any(k == "allow" and v == "/" for k, v in group["rules"])
    specific = [g for g in groups if bot.lower() in g["agents"]]
    if specific: return any(verdict(g) for g in specific)
    star = [g for g in groups if "*" in g["agents"]]
    return any(verdict(g) for g in star)

def run(site, pages):
    base = site if site.startswith("http") else "https://" + site
    base = base.rstrip("/")
    st0, body0 = fetch(base + "/")
    if st0 == 0:
        msg = body0.replace("CONNECTION_ERROR: ", "")
        hint = " (macOS python.org Python: run 'Install Certificates.command' once)" if "CERTIFICATE" in msg.upper() else ""
        sys.exit(f"Could not connect to {base}: {msg}{hint}")
    results = [check_page(base, p) for p in pages]
    st, robots = fetch(base + "/robots.txt")
    robots_ok = st == 200 and not looks_like_html(robots) and "user-agent" in robots.lower()
    blocked = [b for b in AI_BOTS if robots_ok and robots_blocks(robots, b)]
    st, sitemap = fetch(base + "/sitemap.xml")
    sitemap_ok = st == 200 and ("<urlset" in sitemap or "<sitemapindex" in sitemap)
    st, llms = fetch(base + "/llms.txt")
    llms_ok = st == 200 and not looks_like_html(llms) and len(llms.strip()) > 50

    gaps = []
    for p in results:
        if p["status"] != 200: gaps.append(f"{p['path']}: HTTP {p['status']}")
        if p["words"] < 150: gaps.append(f"{p['path']}: only {p['words']} words readable without JavaScript")
        if p["noindex"]: gaps.append(f"{p['path']}: page is set to noindex")
        if not p["description"]: gaps.append(f"{p['path']}: no meta description")
        if not p["canonical"]: gaps.append(f"{p['path']}: no canonical URL")
        if not p["structured_data"]: gaps.append(f"{p['path']}: no structured data (JSON-LD)")
    if not robots_ok: gaps.append("robots.txt missing (or the server returns an HTML page instead)")
    if blocked: gaps.append("robots.txt blocks: " + ", ".join(blocked))
    if not sitemap_ok: gaps.append("sitemap.xml missing (or not real XML)")
    if not llms_ok: gaps.append("llms.txt missing (optional, a plain-text summary for AI)")

    n = len(results)
    score = (40 * sum(min(p["words"], 300) / 300 for p in results) / n
             + 15 * sum(bool(p["structured_data"]) for p in results) / n
             + 10 * sum(bool(p["description"] and p["canonical"]) for p in results) / n
             + 10 * (robots_ok and not blocked) + 10 * sitemap_ok + 15 * llms_ok)
    return {"site": base, "score": round(score), "pages": results, "robots_txt": robots_ok,
            "blocked_bots": blocked, "sitemap_xml": sitemap_ok, "llms_txt": llms_ok, "gaps": gaps}

def main():
    ap = argparse.ArgumentParser(description="See your website the way AI assistants do (no JavaScript).")
    ap.add_argument("site"); ap.add_argument("--pages", nargs="*", default=["/"]); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = run(a.site, a.pages)
    if a.json: print(json.dumps(r, indent=2)); return
    print(f"\n{r['site']}  AI visibility score: {r['score']}/100\n")
    for p in r["pages"]:
        print(f"  {p['path']:<20} HTTP {p['status']}  {p['words']:>5} words  structured data: {', '.join(p['structured_data']) or 'none'}")
    print(f"\n  robots.txt: {'yes' if r['robots_txt'] else 'no'}   sitemap.xml: {'yes' if r['sitemap_xml'] else 'no'}   llms.txt: {'yes' if r['llms_txt'] else 'no'}")
    if r["gaps"]:
        print("\n  What to fix:"); [print("   -", g) for g in r["gaps"]]
    else:
        print("\n  Nothing to fix. AI assistants can read this site.")
    print()

if __name__ == "__main__":
    main()
