"""Check static output after building Astro."""
from pathlib import Path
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
    expected = {p.parent.name for p in posts.glob(f"*/{slug}.md")}
    assert translations[pages[path]].keys() - {"x-default"} == expected, path
print(f"{len(pages)} reachable canonical pages, {len(files)} posts")
