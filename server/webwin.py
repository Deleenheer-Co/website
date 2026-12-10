"""Read a public WebWin listing or one requested article on demand."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html import escape
from html.parser import HTMLParser
from http import HTTPStatus
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ORIGINS = {"https://deleenheer-co.github.io", "https://deleenheer.be", "https://www.deleenheer.be"}
SOURCE = "https://www.webwin.be/new-flashes"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
ARTICLE_URL = re.compile(re.escape(SOURCE) + "/" + SLUG)


class Listing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = self.current = self.last = self.page = 0
        self.pagination = False
        self.url = self.field = ""
        self.articles = {}

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        classes = (attrs.get("class") or "").split()
        if tag == "ul" and "pagination" in classes:
            self.pagination = True
        if self.pagination and tag == "li":
            self.page = int(attrs.get("data-num-page") or "0")
            if "active" in classes:
                self.current = self.page
        if self.pagination and tag == "a" and attrs.get("aria-label") == "Last":
            self.last = self.page
        if tag == "div" and (self.depth or "news-list" in classes):
            self.depth += 1
        if not self.depth:
            return
        if tag == "a" and "item" in classes:
            url = urljoin(SOURCE, attrs.get("href") or "")
            if ARTICLE_URL.fullmatch(url):
                self.url = url
                self.text = {"h3": [], "strong": []}
                self.date = self.field = ""
        elif self.url:
            if tag == "h3" or (tag == "strong" and "category" in classes):
                self.field = tag
            elif tag == "time":
                self.date = attrs.get("datetime") or ""

    def handle_data(self, data):
        if self.field:
            self.text[self.field].append(data)

    def handle_endtag(self, tag):
        if tag == "ul":
            self.pagination = False
        if tag == "div" and self.depth:
            self.depth -= 1
        if tag == self.field:
            self.field = ""
        if tag == "a" and self.url:
            title = " ".join("".join(self.text["h3"]).split())
            if not title:
                raise ValueError("WebWin-artikel zonder titel")
            day = datetime.strptime(self.date, "%d-%m-%Y").date().isoformat()
            category = " ".join("".join(self.text["strong"]).split())
            topics = [re.sub(r"^Belastingen\s*[-–]\s*", "", value.strip()) for value in category.split(",")]
            self.articles.setdefault(self.url, {"title": title, "url": self.url, "date": day,
                                                "topic": " · ".join(filter(None, topics))})
            self.url = self.field = ""


class OpenGraph(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.head_finished = False

    def handle_starttag(self, tag, attributes):
        if tag == "meta" and not self.head_finished:
            attrs = dict(attributes)
            self.meta.setdefault(attrs.get("property"), attrs.get("content") or "")

    def handle_endtag(self, tag):
        if tag == "head":
            self.head_finished = True

    def is_article(self, url):
        return self.meta.get("og:type") == "article" and self.meta.get("og:url") == url


def safe_url(base, raw, *, image=False):
    if not raw or "\\" in raw or any(ord(char) < 32 for char in raw):
        return None
    try:
        url = urljoin(base, raw.strip())
        parts = urlsplit(url)
        if parts.scheme not in {"https", "http"} or not parts.hostname or parts.username is not None or parts.password is not None:
            return None
        if image and (parts.scheme != "https" or parts.netloc not in {"www.webwin.be", "repository.webwin.be"}):
            return None
        return url
    except ValueError:
        return None


class Detail(OpenGraph):
    void = set("area base br col embed hr img input link meta param source track wbr".split())
    editorial = set("p h2 h3 h4 h5 h6 ul ol li dl dt dd b strong i em u s sub sup small blockquote pre code figure figcaption "
                    "table caption thead tbody tfoot tr th td a br hr".split())
    skip = set("script style iframe form button select textarea svg math object template nav aside footer noscript "
               "noembed audio video canvas title".split())
    widget = re.compile(r"(?:^|[-_])(?:shar(?:e|ing)|widget|newsletter|social|related|advertisement|addthis|disqus)(?:$|[-_])", re.I)

    def __init__(self, url):
        super().__init__()
        self.url = url
        self.stack = []
        self.date = self.hero = ""
        self.intro, self.body = [], []
        self.has_body_text = False

    def handle_starttag(self, tag, attributes):
        super().handle_starttag(tag, attributes)
        attrs = dict(attributes)
        classes = (attrs.get("class") or "").split()
        if not self.stack:
            if tag == "article" and "singleContent" in classes:
                self.stack.append((tag, "article", ""))
            return
        mode = self.stack[-1][1]
        emitted = ""
        if (tag in self.skip or "hidden" in attrs or attrs.get("aria-hidden") == "true"
                or any(self.widget.search(name) for name in [tag, *classes, attrs.get("id") or ""])):
            mode = "skip"
        elif mode == "article":
            if tag == "time" and "content-item-date" in classes:
                self.date = datetime.strptime(attrs.get("datetime") or "", "%d-%m-%Y").date().isoformat()
            if tag == "section" and attrs.get("id") == "content":
                mode = "body"
        elif mode == "body":
            if "txt-chapeau" in classes:
                mode = "intro"
            elif tag == "img" and "text-img" in classes:
                self.hero = attrs.get("src") or ""
            elif tag == "img":
                image = safe_url(self.url, attrs.get("src"), image=True)
                alt = escape(attrs.get("alt") or "")
                if image and image != safe_url(self.url, self.meta.get("og:image") or self.hero, image=True):
                    self.body.append(f'<img src="{escape(image)}" alt="{alt}" loading="lazy" decoding="async">')
                    self.has_body_text = True
                elif not image and alt:
                    self.body.append(alt)
            elif tag in self.editorial:
                attr = ""
                emitted = tag
                if tag == "a":
                    href = safe_url(self.url, attrs.get("href"))
                    if href:
                        attr = f' href="{escape(href, quote=True)}"'
                    else:
                        emitted = ""
                elif tag in {"td", "th"}:
                    for name in ("colspan", "rowspan"):
                        value = attrs.get(name) or ""
                        if re.fullmatch(r"[1-9][0-9]?", value):
                            attr += f' {name}="{value}"'
                if emitted:
                    self.body.append(f"<{emitted}{attr}>")
        elif mode == "intro" and tag == "br":
            self.intro.append(" ")
        if tag not in self.void:
            if len(self.stack) >= 100:
                raise ValueError("Ongeldige artikelstructuur")
            self.stack.append((tag, mode, emitted))

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for _, _, emitted in reversed(self.stack[i:]):
                    if emitted:
                        self.body.append(f"</{emitted}>")
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.stack and self.stack[-1][1] == "intro":
            self.intro.append(data)
        elif self.stack and self.stack[-1][1] == "body":
            self.body.append(escape(data, quote=False))
            if data.strip():
                self.has_body_text = True

    def result(self):
        title = self.meta.get("og:title", "").strip()
        if not self.is_article(self.url) or not title or not self.date or not self.has_body_text:
            raise ValueError("Ongeldig WebWin-artikel")
        return {"title": title, "url": self.url, "date": self.date,
                "image": safe_url(self.url, self.meta.get("og:image") or self.hero, image=True),
                "intro": " ".join("".join(self.intro).split()), "body": "".join(self.body).strip()}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch_html(url, *, head_only=False):
    request = Request(url, headers={"User-Agent": "DeLeenheer/1.0 (+https://www.deleenheer.be/)",
                                    "Accept": "text/html", "Cache-Control": "no-cache"})
    with build_opener(NoRedirect).open(request, timeout=6) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Onverwacht WebWin-bestand")
        if head_only:
            data = bytearray()
            while len(data) < 64 * 1024:
                line = response.readline(min(2048, 64 * 1024 - len(data)))
                if not line:
                    break
                start = max(0, len(data) - 8)
                data.extend(line)
                end = re.search(rb"</head\s*>", data[start:], re.I)
                if end:
                    return data[:start + end.end()].decode("utf-8")
            raise ValueError("Onvolledige HTML-kop")
        limit = 1024 * 1024
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("WebWin-pagina is te groot")
        return data.decode("utf-8")


def article_image(url):
    try:
        page = OpenGraph()
        page.feed(fetch_html(url, head_only=True))
        page.close()
        if page.is_article(url):
            return safe_url(url, page.meta.get("og:image"), image=True)
    except (OSError, ValueError, HTTPException):
        pass
    return None


def news_response(environ, start_response, *, origins=ORIGINS):
    headers = [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), ("Vary", "Origin")]
    origin = environ.get("HTTP_ORIGIN")
    if origin and origin in origins:
        headers.append(("Access-Control-Allow-Origin", origin))

    def respond(status, **data):
        start_response(f"{status} {HTTPStatus(status).phrase}", headers)
        return [json.dumps(data, ensure_ascii=False).encode("utf-8")]

    if environ.get("REQUEST_METHOD") != "GET":
        headers.append(("Allow", "GET"))
        return respond(405, error="Gebruik GET voor het sectornieuws.")
    try:
        params = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True, strict_parsing=True, max_num_fields=2)
        if params.keys() - {"artikel", "pagina", "limiet"} or any(len(values) != 1 for values in params.values()):
            raise ValueError
        slug = params.get("artikel", [None])[0]
        if slug is not None and (len(params) != 1 or len(slug) > 250 or not re.fullmatch(SLUG, slug)):
            raise ValueError
        page = params.get("pagina", ["1"])[0]
        limit = params.get("limiet", ["6"])[0]
        if not re.fullmatch(r"[1-9][0-9]{0,3}", page) or not re.fullmatch(r"[1-6]", limit):
            raise ValueError
        page, limit = int(page), int(limit)
    except ValueError:
        return respond(400, error="Ongeldig artikel of ongeldige paginering.")

    try:
        if slug is not None:
            article = Detail(f"{SOURCE}/{slug}")
            article.feed(fetch_html(article.url))
            article.close()
            return respond(200, **article.result())
        listing = Listing()
        listing.feed(fetch_html(SOURCE if page == 1 else f"{SOURCE}/page/{page}"))
        listing.close()
        if listing.last and page > listing.last:
            return respond(404, error="Deze nieuwspagina bestaat niet.")
        if listing.current != page or listing.last < page or not listing.articles:
            raise ValueError("Ongeldig nieuwsoverzicht")
    except HTTPError as error:
        if error.code == 404:
            return respond(404, error="Deze nieuwspagina bestaat niet.")
        return respond(502, error="Het sectornieuws is tijdelijk niet bereikbaar.")
    except (OSError, ValueError, HTTPException):
        return respond(502, error="Het sectornieuws is tijdelijk niet bereikbaar.")

    visible = sorted(listing.articles.values(), key=lambda item: item["date"], reverse=True)[:limit]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for article, image in zip(visible, pool.map(article_image, (item["url"] for item in visible))):
            article["image"] = image
    return respond(200, page=page, pages=listing.last, articles=visible)
