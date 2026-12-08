"""sitebuilder_audit tests - fake fetcher, no network."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import sitebuilder_audit as sa  # noqa: E402


def resp(url, status=200, body="", headers=None):
    return {"url": url, "status": status, "headers": headers or {}, "body": body}


class Fake:
    def __init__(self, routes):
        self.routes = routes

    def __call__(self, url, timeout=20.0):
        if url in self.routes:
            r = self.routes[url]
            return resp(url, *r) if isinstance(r, tuple) else r
        return resp(url, 404, "")


FINGERPRINTS = {
    "wix": ("<html><script src='https://static.parastorage.com/x.js'></script>", {"x-wix-request-id": "1"}),
    "squarespace": ("<html><img src='https://static1.squarespace.com/a.png'><div class='sqs-block'>", {}),
    "webflow": ("<html data-wf-page='a' data-wf-site='b'><script src='https://assets.website-files.com/x.js'>", {}),
    "shopify": ("<html><div class='shopify-section'>", {"powered-by": "Shopify"}),
    "wordpress": ("<html><link href='/wp-content/a.css'>", {}),
}


def test_fingerprint_each_platform():
    for name, (html, headers) in FINGERPRINTS.items():
        fp = sa.fingerprint(headers, html)
        assert fp["platform"] == name, (name, fp)
        assert fp["confidence"] in {"high", "medium", "low"}


def test_fingerprint_unknown_and_ambiguous():
    assert sa.fingerprint({}, "<html>plain</html>")["platform"] == "unknown"
    fp = sa.fingerprint({}, "<html>static1.squarespace.com parastorage.com</html>")
    assert fp["platform"] == "ambiguous"
    assert fp["confidence"] == "low"


def test_detect_reports_platform_and_canonical_host():
    html = "<html><head><link rel='canonical' href='https://shop.example/'></head>" \
           "<script src='https://static.parastorage.com/x.js'></script></html>"
    fake = Fake({"https://shop.example/": resp("https://shop.example/", 200, html, {"x-wix-request-id": "1"})})
    env = sa.detect("shop.example", fetch_fn=fake)
    sig = {s["id"]: s["value"] for s in env["signals"]}
    assert sig["platform.detected"] == "wix"
    assert sig["platform.canonical_host"] == "https://shop.example"
    assert sig["platform.has_canonical"] == 1
    assert env["findings"] == []


def test_detect_unknown_adds_a_finding():
    fake = Fake({"https://plain.example/": resp("https://plain.example/", 200, "<html>x</html>")})
    env = sa.detect("https://plain.example", fetch_fn=fake)
    assert env["summary"]["platform"] == "unknown"
    assert env["findings"][0]["id"] == "platform.unknown"


def test_detect_unreachable_is_an_error_envelope():
    def boom(url, timeout=20.0):
        raise sa.FetchError("dns failure")
    env = sa.detect("https://nope.invalid", fetch_fn=boom)
    assert env["ok"] is False
    assert "dns failure" in env["error"]["message"]


def test_pages_robots_and_sitemap_index():
    fake = Fake({
        "https://shop.example/robots.txt": resp("", 200,
            "User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /\nSitemap: https://shop.example/sitemap.xml\n"),
        "https://shop.example/sitemap.xml": resp("", 200,
            "<sitemapindex><sitemap><loc>https://shop.example/sm-1.xml</loc></sitemap>"
            "<sitemap><loc>https://shop.example/sm-2.xml</loc></sitemap></sitemapindex>"),
        "https://shop.example/sm-1.xml": resp("", 200,
            "<urlset><url><loc>https://shop.example/a</loc></url><url><loc>https://shop.example/b</loc></url></urlset>"),
    })
    env = sa.pages("https://shop.example", fetch_fn=fake)
    sig = {s["id"]: s["value"] for s in env["signals"]}
    assert sig["pages.ai_crawlers_blocked"] == 1
    assert sig["pages.sitemap_is_index"] == 1
    assert sig["pages.sitemap_entries"] == 2
    assert sig["pages.sample_child_urls"] == 2
    assert any(f["id"] == "pages.ai_crawlers_blocked" for f in env["findings"])


def test_pages_without_sitemap_reports_missing():
    fake = Fake({"https://shop.example/robots.txt": resp("", 200, "User-agent: *\nAllow: /\n")})
    env = sa.pages("https://shop.example", fetch_fn=fake)
    assert "sitemap" in env["completeness"]["missing"]
    assert any(f["id"] == "pages.no_sitemap" for f in env["findings"])


def _gsc(path, rows=25000, zeros=120):
    lines = ["Query,Clicks,Impressions,CTR,Position"]
    for i in range(rows):
        c = 0 if i >= rows - zeros else max(rows - i, 1)
        lines.append(f"q{i},{c},{c * 20},0.05,8.0")
    path.write_text("\n".join(lines) + "\n")


def test_check_detects_capped_gsc_and_missing_exports(tmp_path):
    (tmp_path / "products.csv").write_text("Handle,Title\nmug,Mug\n")
    _gsc(tmp_path / "gsc-queries.csv")
    env = sa.check(str(tmp_path))
    sig = {s["id"]: s["value"] for s in env["signals"]}
    assert sig["intake.products"] == 1
    assert sig["intake.gsc_exports"] == 1
    assert any(f["id"] == "intake.gsc_capped" for f in env["findings"])
    assert "orders" in env["completeness"]["missing"]
    assert env["summary"]["gsc"][0]["capped"] is True


def test_check_reads_the_standard_gsc_folder_name(tmp_path):
    folder = tmp_path / "example.com-Performance-on-Search-2026-12-01"
    folder.mkdir()
    _gsc(folder / "Queries.csv", rows=500, zeros=0)
    env = sa.check(str(tmp_path))
    assert env["summary"]["gsc"][0]["rows"] == 500
    assert env["summary"]["gsc"][0]["capped"] is False


def test_check_missing_workspace():
    env = sa.check("/definitely/not/here")
    assert env["ok"] is False
    assert env["error"]["hint"]


def test_report_renders(tmp_path):
    env = sa.detect("https://plain.example", fetch_fn=Fake(
        {"https://plain.example/": resp("https://plain.example/", 200, "<html>x</html>")}))
    path = tmp_path / "env.json"
    path.write_text(json.dumps(env))
    md = sa.report(str(path))
    assert "# Sitebuilder audit - detect" in md
    assert "platform.unknown" in md


def test_cli_version(capsys):
    assert sa.main(["--version"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["toolkit"] == "doddle-sitebuilder-audit"
