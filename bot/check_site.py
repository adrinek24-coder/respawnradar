"""Check static output after building Astro."""
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree

web = Path(__file__).resolve().parents[1] / "web"
dist = web / "dist"
urls = [node.text for file in dist.glob("sitemap-[0-9]*.xml")
        for node in ElementTree.parse(file).iterfind(".//{*}loc")]
pages = {urlsplit(url).path: url for url in urls}
assert pages and len(pages) == len(urls) and "/" not in pages
assert "/ /en/ 301" in (dist / "_redirects").read_text()
graph = {}
translations = {}
for path, url in pages.items():
    html = (dist / path.strip("/") / "index.html").read_text()
    assert re.findall('<link rel="canonical" href="([^"]+)"', html) == [url], path
    assert 'name="robots" content="noindex' not in html, path
    pairs = re.findall('hreflang="([^"]+)" href="([^"]+)"', html)
    assert len(dict(pairs)) == len(pairs), path
    translations[url] = dict(pairs)
    graph[path] = set(re.findall('<a[^>]* href="(/[^"#?]*)"', html))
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
    expected = {p.parent.name for p in posts.glob(f"*/{slug}.md")}
    assert translations[pages[path]].keys() - {"x-default"} == expected, path
print(f"{len(pages)} reachable canonical pages, {len(files)} posts")
