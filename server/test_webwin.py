from email.message import Message
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from webwin import SOURCE, fetch_html, news_response


def story(slug, day, title=None):
    return (f'<a class="item" href="/new-flashes/{slug}"><h3>{title or slug}</h3>'
            '<strong class="category">Belastingen - Btw, Belastingen – Personenbelasting</strong>'
            f'<time datetime="{day}"></time></a>')


def listing(items, current=1, last=95):
    return (f'<div class="news-list">{items}</div><ul class="pagination">'
            f'<li class="active" data-num-page="{current}"><a>{current}</a></li>'
            f'<li data-num-page="{last}"><a aria-label="Last">»</a></li></ul>')


def detail(url, photo):
    return (f'<meta property="og:url" content="{url}"><meta property="og:type" content="article">'
            f'<meta property="og:image" content="{photo}">')


def request(query="", method="GET", origin=""):
    result = []
    def start_response(status, headers):
        result.extend((int(status[:3]), dict(headers)))
    body = news_response({"REQUEST_METHOD": method, "QUERY_STRING": query, "HTTP_ORIGIN": origin},
                         start_response, origins={"https://deleenheer.be"})
    return result[0], result[1], json.loads(b"".join(body))


class WebWinTests(unittest.TestCase):
    def test_detail_fetches_one_article_and_only_emits_editorial_html(self):
        url = SOURCE + "/voorbeeld"
        image = "https://repository.webwin.be/foto.jpg"
        source = (f'<html><head>{detail(url, image)}<meta property="og:title" content="Ons &amp; uw voorbeeld"></head>'
                  '<body><p>Geen artikel</p><article class="singleContent">'
                  '<time class="content-item-date" datetime="02-12-2026"></time><p>Broodkruimels</p>'
                  '<section id="content"><div class="WordSection1"><h2 class="txt-chapeau">Een <em>korte</em> inleiding.</h2>'
                  f'<img class="text-img" src="{image}"><p style="color: red">Een <strong>zin</strong> &amp; voorbeeld.</p>'
                  '<section><h3>Onderdeel</h3><ul><li>Eén</li></ul></section>'
                  '<p><a href="/informatie" onclick="voorbeeld">Bron</a> <a href="data:text/plain,tekst">Tekst</a></p>'
                  '<figure><img src="https://repository.webwin.be/grafiek.png" alt="Grafiek" onerror="voorbeeld">'
                  '<figcaption>Bijschrift</figcaption></figure><table><tr><th colspan="2">Kop</th></tr></table>'
                  '<div class="sharing-toolbox"><p>Deelknop</p></div><script>Verwijderd</script>'
                  '<form>Formulier</form><aside>Advertentie</aside></div></section><footer>Voet</footer></article></body></html>')
        with patch("webwin.fetch_html", return_value=source) as fetch:
            for _ in range(2):
                status, headers, result = request("artikel=voorbeeld")
                self.assertEqual((status, headers["Cache-Control"]), (200, "no-store"))
                self.assertEqual(set(result), {"title", "url", "date", "image", "intro", "body"})
                self.assertEqual((result["title"], result["url"], result["date"], result["image"], result["intro"]),
                                 ("Ons & uw voorbeeld", url, "2026-12-02", image, "Een korte inleiding."))
                expected = ('<p>Een <strong>zin</strong> &amp; voorbeeld.</p><h3>Onderdeel</h3><ul><li>Eén</li></ul>'
                            '<p><a href="https://www.webwin.be/informatie">Bron</a> Tekst</p>'
                            '<figure><img src="https://repository.webwin.be/grafiek.png" alt="Grafiek" loading="lazy" decoding="async">'
                            '<figcaption>Bijschrift</figcaption></figure><table><tr><th colspan="2">Kop</th></tr></table>')
                self.assertEqual(result["body"], expected)
        self.assertEqual([(c.args, c.kwargs) for c in fetch.call_args_list], [((url,), {})] * 2)

    def test_detail_rejects_bad_slug_mixed_queries_and_wrong_source_identity(self):
        with patch("webwin.fetch_html") as fetch:
            for query in ("artikel=", "artikel=../voorbeeld", "artikel=a%2Fb", "artikel=a&pagina=1",
                          "artikel=a&limiet=2", "artikel=a&artikel=b", "artikel=" + "a" * 251):
                with self.subTest(query=query):
                    self.assertEqual(request(query)[0], 400)
            fetch.assert_not_called()
            fetch.return_value = detail(SOURCE + "/ander", "")
            self.assertEqual(request("artikel=voorbeeld")[0], 502)
            fetch.side_effect = HTTPError(SOURCE + "/voorbeeld", 404, "Gone", {}, None)
            self.assertEqual(request("artikel=voorbeeld")[0], 404)

    def test_photo_preview_stops_reading_at_end_of_head(self):
        head = b"<html>\n<head>\n<title>Test</title>\n</HEAD>\n"
        with patch("webwin.build_opener") as opener:
            response = BytesIO(head + b"<body>" + b"x" * 30000)
            response.headers = Message()
            response.headers["Content-Type"] = "text/html; charset=utf-8"
            stream = opener.return_value.open.return_value.__enter__.return_value
            stream.headers = response.headers
            stream.readline.side_effect = response.readline
            self.assertEqual(fetch_html(SOURCE + "/voorbeeld", head_only=True), head.decode().rstrip())
            self.assertEqual(response.tell(), len(head))
            stream.read.assert_not_called()

    def test_homepage_fetches_only_two_current_articles_every_time(self):
        a, b = SOURCE + "/nieuw", SOURCE + "/tweede"
        image = "https://repository.webwin.be/repository/common/images/bureau.jpg?25"
        body = (story("ouder", "30-11-2026") + story("tweede", "01-12-2026") + story("nieuw", "02-12-2026", "Btw &amp; u")
                + story("gelijk", "01-12-2026") + story("nieuw", "02-12-2026", "Btw &amp; u"))
        data = {SOURCE: listing(body), a: detail(a, image), b: detail(b, "")}
        with patch("webwin.fetch_html", side_effect=lambda url, **_: data[url]) as fetch:
            for visit in (1, 2):
                status, headers, news = request("pagina=1&limiet=2", origin="https://deleenheer.be")
                self.assertEqual((status, headers["Cache-Control"], headers["Access-Control-Allow-Origin"]),
                                 (200, "no-store", "https://deleenheer.be"))
                self.assertEqual((news["page"], news["pages"]), (1, 95))
                self.assertEqual(news["articles"][0], {"url": a, "title": "Btw & u", "date": "2026-12-02",
                                                      "topic": "Btw · Personenbelasting", "image": image})
                self.assertEqual((news["articles"][1]["url"], news["articles"][1]["image"]), (b, None))
                self.assertCountEqual([c.args[0] for c in fetch.call_args_list], [SOURCE, a, b] * visit)
                for call in fetch.call_args_list:
                    self.assertEqual(call.kwargs, {} if call.args[0] == SOURCE else {"head_only": True})

    def test_archive_visits_only_requested_page_and_at_most_six_details(self):
        page = SOURCE + "/page/42"
        items = "".join(story(str(i), "02-12-2026") for i in range(7))
        data = {page: listing(items, current=42), **{f"{SOURCE}/{i}": detail(f"{SOURCE}/{i}", "") for i in range(6)}}
        with patch("webwin.fetch_html", side_effect=lambda url, **_: data[url]) as fetch:
            status, _, news = request("pagina=42")
        self.assertEqual((status, news["page"], len(news["articles"])), (200, 42, 6))
        self.assertCountEqual([c.args[0] for c in fetch.call_args_list], data)

    def test_input_validation_happens_before_fetching(self):
        with patch("webwin.fetch_html") as fetch:
            for query in ("pagina=0", "pagina=1&pagina=1", "limiet=7", "limiet=", "url=https://example.com", "pagina=-5"):
                with self.subTest(query=query):
                    status, headers, _ = request(query)
                    self.assertEqual((status, headers["Cache-Control"]), (400, "no-store"))
            self.assertEqual(request(method="POST")[0], 405)
            fetch.assert_not_called()

    def test_missing_or_untrusted_photo_never_hides_the_article(self):
        a, b = SOURCE + "/eerste", SOURCE + "/tweede"
        body = (story("eerste", "02-12-2026") + story("tweede", "01-12-2026")
                + '<a class="item" href="//example.com/artikel"><h3>Extern</h3></a>')
        def fetch(url, **_):
            if url == b:
                raise TimeoutError
            return {SOURCE: listing(body), a: detail(a, "https://example.com/image.jpg")}[url]
        with patch("webwin.fetch_html", side_effect=fetch):
            status, _, news = request()
        self.assertEqual((status, [item["image"] for item in news["articles"]]), (200, [None, None]))

    def test_invalid_page_and_upstream_outage(self):
        with patch("webwin.fetch_html", return_value=listing("", current=95)):
            self.assertEqual(request("pagina=96")[0], 404)
        for error in (TimeoutError(), HTTPError(SOURCE, 503, "Unavailable", {}, None)):
            with patch("webwin.fetch_html", side_effect=error):
                status, headers, _ = request(origin="https://example.com")
                self.assertEqual((status, headers["Cache-Control"]), (502, "no-store"))
                self.assertNotIn("Access-Control-Allow-Origin", headers)
