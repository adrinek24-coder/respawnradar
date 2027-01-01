"""Check static output after building Astro."""
from pathlib import Path
import json
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree

web = Path(__file__).resolve().parents[1] / "web"
dist = web / "dist"
index = ElementTree.parse(dist / "sitemap-index.xml")
urls = []
languages = set()
for loc in index.iterfind(".//{*}loc"):
    target = urlsplit(loc.text)
    match = re.fullmatch(r"/sitemap-(en|pl|de)-[0-9]+[.]xml", target.path)
    assert match, loc.text
    lang = match[1]
    languages.add(lang)
    entries = [node.text for node in ElementTree.parse(dist / target.path[1:]).iterfind(".//{*}loc")]
    assert entries and all(url.startswith(f"{target.scheme}://{target.netloc}/{lang}/") for url in entries)
    urls.extend(entries)
assert languages == {"en", "pl", "de"}
pages = {urlsplit(url).path: url for url in urls}
assert pages and len(pages) == len(urls) and "/" not in pages
redirects = {}
for line in (dist / "_redirects").read_text().splitlines():
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    source, target, status = line.split()
    assert source not in redirects and status == "301", line
    assert target in pages and source not in pages, line
    assert not (dist / source.strip("/") / "index.html").exists() or source == "/", line
    redirects[source] = target
assert redirects["/"] == "/en/"
for source, target in redirects.items():
    if source.startswith("/en/"):
        assert target.startswith("/en/") and redirects[source.rstrip("/")] == target, source
        assert redirects[source.rstrip("/") + "/"] == target, source
# Cloudflare Pages falls back to the root redirect for missing URLs without this file.
error_page = (dist / "404.html").read_text()
assert 'content="noindex"' in error_page and 'http-equiv="refresh"' not in error_page
assert (dist / 'favicon.svg').is_file()
graph = {}
translations = {}
for path, url in pages.items():
    html = (dist / path.strip("/") / "index.html").read_text()
    assert re.findall('<link rel="canonical" href="([^"]+)"', html) == [url], path
    assert 'name="robots" content="noindex' not in html, path
    assert len(re.findall(r'<h1\b', html)) == 1, path
    pairs = re.findall('hreflang="([^"]+)" href="([^"]+)"', html)
    assert len(dict(pairs)) == len(pairs), path
    translations[url] = dict(pairs)
    if '/topics/' in path or '/page/' in path:
        assert translations[url].get(path.split('/')[1]) == url, path
    if path in ('/en/', '/pl/', '/de/'):
        links = re.findall(r'<a\s[^>]*href="(/[^"]+/\d{4}-\d{2}-\d{2}-[^"]+/)"', html)
        assert links and len(links) == len(set(links)), path
        assert not re.search(r'<img[^>]+src="/favicon.svg"', html), path
    if path.endswith('/about/'):
        assert 'id="adrian"' in html
    graph[path] = set(re.findall(r'<a\s[^>]*?href="(/[^"#?]*)(?:[?#][^"]*)?"', html))
    assert graph[path] <= pages.keys(), (path, graph[path] - pages.keys())
for url, langs in translations.items():
    for code, other in langs.items():
        assert translations[other] == langs, (url, other)
        assert urlsplit(other).path.startswith('/' + ('en' if code == 'x-default' else code) + '/')
seen = set()
queue = ['/en/', '/pl/', '/de/']
while queue:
    path = queue.pop()
    if path not in seen:
        seen.add(path)
        queue.extend(graph[path] - seen)
assert seen == pages.keys(), pages.keys() - seen
posts = web / "src/content/posts"
files = list(posts.glob("*/*.md"))
for post in files:
    slug = post.stem
    path = f"/{post.parent.name}/{slug}/"
    html = (dist / path.strip("/") / "index.html").read_text()
    assert f'href="/{post.parent.name}/about/#adrian"' in html
    ids = re.findall(r' id="([^"]+)"', html)
    for anchor in set(re.findall(r'href="#([^"]+)"', html)):
        assert ids.count(anchor) == 1, (path, anchor)
    scripts = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
    assert len(scripts) == 1, path
    nodes = {item["@type"]: item for item in json.loads(scripts[0])["@graph"]}
    article = nodes["Article"]
    assert article["mainEntityOfPage"] == pages[path] and article["inLanguage"] == post.parent.name, path
    assert article["dateModified"] >= article["datePublished"], path
    assert article["author"]["url"] == pages[f"/{post.parent.name}/about/"] + "#adrian", path
    crumbs = nodes["BreadcrumbList"]["itemListElement"]
    assert crumbs[-1]["item"] == pages[path], path
    for i, crumb in enumerate(crumbs, 1):
        assert crumb["position"] == i and crumb["item"] in translations, path
    expected = {p.parent.name for p in posts.glob(f"*/{slug}.md")}
    assert translations[pages[path]].keys() - {"x-default"} == expected, path
# Shared steps must have identical storage keys on the guide and the tracker.
tracker = "/en/gta-6-checklist/"
assert tracker in graph["/en/"] and tracker in graph["/en/topics/gta-6/"]
tool = (dist / tracker.strip("/") / "index.html").read_text()
tasks = re.findall(r'data-task="([^"]+)"', tool)
assert len(tasks) == len(set(tasks)) == 20
for key in {task.split("/")[0] for task in tasks}:
    assert f'id="{key}"' in tool
    guides = [p for p in graph[tracker] if f'href="{tracker}#{key}"' in
              (dist / p.strip("/") / "index.html").read_text()]
    assert len(guides) == 1, key
    if key in {"repairs", "reynolds"}:
        guide = (dist / guides[0].strip("/") / "index.html").read_text()
        assert re.findall(r'data-task="([^"]+)"', guide) == [
            t for t in tasks if t.startswith(key + "/")
        ], key
print(f"{len(pages)} reachable canonical pages, {len(files)} posts")
