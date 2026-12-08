#!/usr/bin/env python3
"""sitebuilder-audit - deterministic evidence for Wix sites.

Stdlib only. Fingerprints the platform from public HTML/headers, inventories the
sitemap, and gates intake exports. It never changes a live site.

Commands::

    sitebuilder_audit detect <url>        # platform fingerprint + canonical host
    sitebuilder_audit pages  <url>        # robots.txt + sitemap inventory
    sitebuilder_audit check  <workspace>  # intake exports + GSC row cap
    sitebuilder_audit report <envelope.json>
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

TOOLKIT_VERSION = "0.1.0"
ENVELOPE_VERSION = "doddle-sitebuilder-envelope-v1"
USER_AGENT = "Mozilla/5.0 (compatible; doddle-sitebuilder-audit/0.1; +https://github.com/DoddleHQ)"

# Fingerprints are heuristics: a marker match is evidence, not proof. Confirm with the
# platform's own MCP/API when it is configured.
PLATFORMS: Dict[str, Dict[str, Any]] = {
    "wix": {
        "markers": ("parastorage.com", "wixstatic.com", "wix-code", "wix-image", "wix-warmup-data"),
        "headers": ("x-wix-request-id",),
    },
    "squarespace": {
        "markers": ("static1.squarespace.com", "squarespace-cdn.com", "static.squarespace.com",
                    "squarespace_context", "sqs-block"),
        "headers": ("x-served-by",),
    },
    "webflow": {
        "markers": ("assets.website-files.com", "data-wf-page", "data-wf-site", "webflow.js",
                    "d3e54v103j8qbb.cloudfront.net"),
        "headers": ("x-wf-page-id",),
    },
    "shopify": {
        "markers": ("cdn.shopify.com", "shopify-section", "myshopify.com"),
        "headers": ("powered-by",),
    },
    "wordpress": {
        "markers": ("wp-content", "wp-includes", "wp-json"),
        "headers": ("x-powered-by",),
    },
}

AI_CRAWLERS = (
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
    "PerplexityBot", "Google-Extended", "CCBot", "Bytespider", "Amazonbot",
    "Applebot-Extended", "meta-externalagent",
)
GSC_PAT = re.compile(r"(search console|gsc|sas_2026)", re.I)
GSC_DIR_PAT = re.compile(r"(performance-on-search)", re.I)
GBP_PAT = re.compile(r"(gmb|gbp|google business)", re.I)

Response = Dict[str, Any]
Fetch = Callable[[str], Response]


class FetchError(Exception):
    """The request could not be made at all (DNS, TLS, timeout)."""


# --------------------------------------------------------------------------- io

def fetch(url: str, timeout: float = 20.0) -> Response:
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT,
                      "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"url": resp.geturl(), "status": resp.status,
                    "headers": {k.lower(): v for k, v in resp.headers.items()},
                    "body": resp.read(5_000_000).decode("utf-8", "replace")}
    except urllib.error.HTTPError as exc:
        return {"url": url, "status": exc.code,
                "headers": {k.lower(): v for k, v in (exc.headers or {}).items()},
                "body": exc.read(2_000_000).decode("utf-8", "replace") if exc.fp else ""}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchError(str(exc)) from exc


def _base(url: str) -> str:
    if not re.match(r"https?://", url):
        url = "https://" + url
    import urllib.parse
    parts = urllib.parse.urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


# --------------------------------------------------------------------------- envelope

def _signal(sid: str, value: Any, cls: str = "deterministic", **detail: Any) -> Dict[str, Any]:
    out = {"id": sid, "value": value, "class": cls}
    if detail:
        out["detail"] = detail
    return out


def _finding(fid: str, severity: str, title: str, detail: str) -> Dict[str, Any]:
    return {"id": fid, "severity": severity, "title": title, "detail": detail}


def _envelope(command: str, target: str, *, signals: List[Dict[str, Any]],
              findings: Optional[List[Dict[str, Any]]] = None,
              missing: Optional[List[str]] = None,
              notes: Optional[List[str]] = None,
              summary: Optional[Dict[str, Any]] = None,
              ok: bool = True, error: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    missing = missing or []
    total = len(signals) + len(missing)
    return {
        "ok": ok, "command": command, "target": target,
        "toolkit": "doddle-sitebuilder-audit", "toolkit_version": TOOLKIT_VERSION,
        "envelope_version": ENVELOPE_VERSION, "generated_at": _now(),
        "evidence": {"stamp": "CURRENT" if ok else "PARTIAL",
                     "source": "public site HTML, headers, robots.txt and sitemap.xml",
                     "notes": notes or []},
        "completeness": {"signals": f"{len(signals)}/{total}", "missing": missing},
        "signals": signals, "findings": findings or [], "summary": summary or {},
        "error": error,
    }


def _error(command: str, target: str, message: str, hint: str) -> Dict[str, Any]:
    return _envelope(command, target, signals=[], ok=False,
                     error={"message": message, "hint": hint})


# --------------------------------------------------------------------------- detect

def fingerprint(headers: Dict[str, str], body: str) -> Dict[str, Any]:
    low = body.lower()
    scores: Dict[str, int] = {}
    matched: Dict[str, List[str]] = {}
    for name, spec in PLATFORMS.items():
        hits = [m for m in spec["markers"] if m in low]
        for h in spec["headers"]:
            if h in headers:
                hits.append(f"header:{h}")
                if name == "shopify" and "shopify" not in headers.get("powered-by", "").lower():
                    hits.remove(f"header:{h}")
        if hits:
            scores[name] = len(hits)
            matched[name] = hits
    best = max(scores, key=scores.get) if scores else "unknown"
    if not scores:
        return {"platform": "unknown", "confidence": "none", "markers": []}
    top = scores[best]
    tied = [n for n, s in scores.items() if s == top]
    confidence = "high" if top >= 2 or any(m.startswith("header:") for m in matched.get(best, [])) else "medium"
    if len(tied) > 1:
        confidence = "low"
    return {"platform": best if len(tied) == 1 else "ambiguous", "confidence": confidence,
            "markers": matched.get(best, []), "candidates": {n: matched[n] for n in tied}}


def detect(url: str, fetch_fn: Fetch = fetch) -> Dict[str, Any]:
    base = _base(url)
    try:
        r = fetch_fn(base + "/")
    except FetchError as exc:
        return _error("detect", url, f"could not reach {base}: {exc}", "check the URL and network access")
    if r["status"] >= 400:
        return _error("detect", url, f"HTTP {r['status']} from {base}/", "check the site URL is public")
    fp = fingerprint(r["headers"], r["body"])
    canonical = ""
    m = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', r["body"], re.I)
    if m:
        canonical = m.group(1)
    signals = [
        _signal("platform.detected", fp["platform"], cls="heuristic",
                confidence=fp["confidence"], markers=fp["markers"]),
        _signal("platform.canonical_host", _base(r["url"])),
        _signal("platform.has_canonical", 1 if canonical else 0, detail={"canonical": canonical}),
        _signal("platform.server", r["headers"].get("server", "")),
        _signal("platform.cdn", r["headers"].get("cdn", "") or r["headers"].get("x-cdn", "")),
    ]
    findings: List[Dict[str, Any]] = []
    if fp["platform"] == "unknown":
        findings.append(_finding("platform.unknown", "high", "Platform not recognised",
                                 "No known marker matched - load the platform manifest by hand or use the MCP the client names."))
    if fp["platform"] == "ambiguous":
        findings.append(_finding("platform.ambiguous", "medium", "Several platform fingerprints match",
                                 f"Candidates: {', '.join(fp['candidates'])} - confirm with the client's MCP or admin login."))
    return _envelope("detect", url, signals=signals, findings=findings,
                     notes=["Fingerprints are heuristics from public HTML and headers; confirm with the platform MCP when configured."],
                     summary={"platform": fp["platform"], "confidence": fp["confidence"]})


# --------------------------------------------------------------------------- pages

def parse_robots(text: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    groups: List[Dict[str, Any]] = []
    sitemaps: List[str] = []
    current: Optional[Dict[str, Any]] = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            if current is None or current["rules"]:
                current = {"agents": [], "rules": []}
                groups.append(current)
            current["agents"].append(val.lower())
        elif key in {"allow", "disallow"} and current is not None:
            current["rules"].append((key == "allow", val))
        elif key == "sitemap":
            sitemaps.append(val)
    return groups, sitemaps


def _blocked(groups: List[Dict[str, Any]], agent: str, path: str = "/") -> Optional[bool]:
    wanted = agent.lower()
    group = next((g for g in groups if wanted in g["agents"]), None) or \
            next((g for g in groups if "*" in g["agents"]), None)
    if group is None:
        return None
    best_len, best_allow = -1, True
    for allow, rule in group["rules"]:
        if rule and path.startswith(rule) and len(rule) > best_len:
            best_len, best_allow = len(rule), allow
    return None if best_len == -1 else not best_allow


def pages(url: str, fetch_fn: Fetch = fetch) -> Dict[str, Any]:
    base = _base(url)
    signals: List[Dict[str, Any]] = []
    findings: List[Dict[str, Any]] = []
    missing: List[str] = []

    robots = fetch_fn(base + "/robots.txt")
    if robots["status"] == 200:
        groups, sitemaps = parse_robots(robots["body"])
        blocked = [a for a in AI_CRAWLERS if _blocked(groups, a, "/") is True]
        signals.append(_signal("pages.robots_present", 1))
        signals.append(_signal("pages.ai_crawlers_blocked", len(blocked), detail={"crawlers": blocked}))
        signals.append(_signal("pages.robots_sitemaps", len(sitemaps), detail={"sitemaps": sitemaps[:5]}))
        if blocked:
            findings.append(_finding("pages.ai_crawlers_blocked", "medium", "AI crawlers blocked",
                                     f"Blocked: {', '.join(blocked)} - AI answer engines cannot read the site."))
    else:
        missing.append("robots_txt")
        sitemaps = []

    sitemap_url = sitemaps[0] if sitemaps else base + "/sitemap.xml"
    sm = fetch_fn(sitemap_url)
    if sm["status"] == 200:
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sm["body"])
        is_index = "<sitemapindex" in sm["body"]
        signals.append(_signal("pages.sitemap", sitemap_url))
        signals.append(_signal("pages.sitemap_is_index", 1 if is_index else 0))
        signals.append(_signal("pages.sitemap_entries", len(locs)))
        if is_index:
            sample = fetch_fn(locs[0]) if locs else {"status": 404, "body": ""}
            if sample["status"] == 200:
                kids = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sample["body"])
                signals.append(_signal("pages.sample_child_urls", len(kids),
                                       detail={"child": locs[0]}))
    else:
        missing.append("sitemap")
        findings.append(_finding("pages.no_sitemap", "medium", "No sitemap found",
                                 f"{sitemap_url} did not return XML - crawling depends on internal links alone."))

    return _envelope("pages", url, signals=signals, findings=findings, missing=missing)


# --------------------------------------------------------------------------- check

def _num(value: Any) -> float:
    try:
        return float(str(value).replace("%", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return 0.0


def _gsc_file(path: Path) -> Dict[str, Any]:
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "Clicks" not in reader.fieldnames:
            return {"file": path.name, "rows": 0, "error": "not a GSC Performance export"}
        rows = list(reader)
    clicks = [_num(r.get("Clicks")) for r in rows]
    dates = [r.get("Date", "") for r in rows if r.get("Date")]
    with_clicks = [1 if c >= 1 else 0 for c in clicks]
    first_zero = with_clicks.index(0) if 0 in with_clicks else len(with_clicks)
    monotone = all(a >= b for a, b in zip(with_clicks, with_clicks[1:]))
    capped = len(rows) >= 25000 and monotone and first_zero < len(rows)
    return {"file": path.name, "rows": len(rows),
            "queries": len({r.get("Query", "") for r in rows if r.get("Query")}),
            "pages": len({r.get("Page", "") for r in rows if r.get("Page")}),
            "date_min": min(dates) if dates else None, "date_max": max(dates) if dates else None,
            "clicks_total": round(sum(clicks)), "capped": capped,
            "implication": ("clicks complete; impressions truncated; CTR is an upper bound"
                            if capped else "no row cap detected")}


EXPORTS = {
    "products": ("products", ".csv"),
    "orders": ("orders", ".csv"),
    "customers": ("customers", ".csv"),
    "pages": ("pages", ".csv"),
    "redirects": ("redirect", ".csv"),
    "analytics": ("analytics", ".csv"),
    "theme": ("theme", ".zip"),
}


def check(workspace: str) -> Dict[str, Any]:
    root = Path(workspace)
    if not root.exists():
        return _error("check", workspace, f"workspace not found: {workspace}",
                      "create the folder and drop the exports in")
    files = [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    found: Dict[str, List[str]] = {}
    for key, (needle, suffix) in EXPORTS.items():
        found[key] = [str(p.relative_to(root)) for p in files
                      if p.suffix.lower() == suffix and needle in p.name.lower()]
    gsc_paths = [p for p in files if p.suffix.lower() == ".csv"
                 and (GSC_PAT.search(p.name) or GSC_DIR_PAT.search(p.parent.name))]
    gsc = [_gsc_file(p) for p in gsc_paths]
    gbp = [str(p.relative_to(root)) for p in files
           if GBP_PAT.search(p.name) and p.suffix.lower() in {".csv", ".xlsx", ".json"}]
    missing = [k for k, v in found.items() if not v] + \
              ([] if gsc else ["gsc_export"]) + ([] if gbp else ["gbp_export"])
    signals = [_signal(f"intake.{k}", len(v)) for k, v in found.items()] + [
        _signal("intake.gsc_exports", len(gsc)),
        _signal("intake.gbp_exports", len(gbp)),
        _signal("intake.files_scanned", len(files)),
    ]
    findings: List[Dict[str, Any]] = []
    for g in gsc:
        if g.get("capped"):
            findings.append(_finding("intake.gsc_capped", "high", "GSC export is row-capped",
                                     f"{g['file']}: {g['rows']} rows - {g['implication']}."))
    for key in ("products", "orders"):
        if not found[key]:
            findings.append(_finding(f"intake.{key}", "medium", f"No {key} export",
                                     f"Drop a {key} CSV into {workspace} (platform admin export)."))
    return _envelope("check", workspace, signals=signals, findings=findings, missing=missing,
                     summary={"gsc": gsc, "gbp": gbp, "found": {k: v[:3] for k, v in found.items()}},
                     notes=["Exports are user-supplied; this command reads files, it does not call a platform API."])


# --------------------------------------------------------------------------- report

def report(envelope_path: str) -> str:
    data = json.loads(Path(envelope_path).read_text(encoding="utf-8"))
    lines = [f"# Sitebuilder audit - {data.get('command', '?')}", "",
             f"**Target:** {data.get('target', '?')}", ""]
    comp = data.get("completeness", {})
    lines.append(f"**Evidence:** {data.get('evidence', {}).get('stamp', '?')} · signals {comp.get('signals', '?')}")
    if comp.get("missing"):
        lines.append(f"**Not measured:** {', '.join(comp['missing'])}")
    lines += ["", "## Signals", "", "| Signal | Value | Class |", "|---|---|---|"]
    for s in data.get("signals", []):
        lines.append(f"| `{s['id']}` | {str(s['value'])[:80]} | {s['class']} |")
    findings = data.get("findings", [])
    lines += ["", "## Findings", ""]
    if findings:
        lines += ["| Severity | Finding | Detail |", "|---|---|---|"]
        for f in findings:
            lines.append(f"| {f['severity']} | `{f['id']}` {f['title']} | {f['detail']} |")
    else:
        lines.append("No findings.")
    if data.get("error"):
        lines += ["", f"**Error:** {data['error']['message']}", f"**Hint:** {data['error']['hint']}"]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- cli

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sitebuilder_audit",
                                description="Deterministic evidence for Wix sites")
    p.add_argument("--version", action="store_true")
    sub = p.add_subparsers(dest="subcommand")
    for name, helptext, fn in (
        ("detect", "platform fingerprint + canonical host", lambda a: detect(a.target)),
        ("pages", "robots.txt + sitemap inventory", lambda a: pages(a.target)),
        ("check", "intake exports + GSC row cap", lambda a: check(a.target)),
    ):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("target")
        sp.set_defaults(func=fn)
    sp = sub.add_parser("report", help="render an envelope as markdown")
    sp.add_argument("target")
    sp.add_argument("--out")
    sp.set_defaults(func=lambda a: _report_cmd(a.target, a.out))
    return p


def _report_cmd(path: str, out: Optional[str]) -> Dict[str, Any]:
    text = report(path)
    if out:
        Path(out).write_text(text, encoding="utf-8")
    return {"ok": True, "command": "report", "target": path,
            "toolkit_version": TOOLKIT_VERSION, "markdown": text, "written": out or "inline"}


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.version:
        print(json.dumps({"toolkit": "doddle-sitebuilder-audit", "toolkit_version": TOOLKIT_VERSION,
                          "envelope_version": ENVELOPE_VERSION, "python": sys.version.split()[0]}, indent=2))
        return 0
    if not getattr(args, "func", None):
        build_parser().print_help()
        return 0
    result = args.func(args)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
