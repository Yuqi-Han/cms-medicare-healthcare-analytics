"""Exercise every view, local interactions and download bytes."""

from playwright.sync_api import sync_playwright
import os, sys, csv
from pipeline import SITE
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial

server = ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(SITE))
)
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME_BIN") or None)
    t = b.new_page()
    errors = []
    t.on("pageerror", lambda err: errors.append(str(err)))
    t.set_default_timeout(9000)
    t.goto(url)
    assert not errors, errors
    for w in [1440, 390]:
        t.set_viewport_size(dict(width=w, height=1020))
        assert t.locator("nav button").count() == 42
        for i in range(42):
            t.locator("nav button").nth(i).click()
            assert not errors and t.locator("article").count(), (i, errors)
            assert t.evaluate("document.body.scrollWidth<=innerWidth"), (w, i)
            if i == 0:
                assert "453.09" in t.inner_text("#view")
                if w == 1440 and "--capture" in sys.argv:
                    t.screenshot(path="overview.png")
            if i == 1:
                t.select_option("#right", "MA")
                t.select_option("#yr", "2019")
                t.select_option("#age", "<65")
                assert "2019" in t.inner_text("#resultLab")
            if i == 2:
                t.select_option("#trend", "ME")
                t.select_option("#measure", "er_1k")
                assert "11 results" in t.inner_text("#count")
            if i in (4,17):
                t.select_option("#filter","2019")
                assert "2019" in t.inner_text("#figure") and "2019" in t.inner_text("#result")
            if i == 8:
                t.select_option("#filter","CT")
                t.select_option("#period","2024")
                assert "14.57" in t.inner_text("#figure")
                t.select_option("#filter","MA")
                assert t.is_disabled("#period") and "MA" in t.inner_text("#figure")
                t.fill("#q","no-such-data")
                assert t.is_disabled("#export")
            if i == 28:
                t.select_option("#filter","CT")
                assert "CT" in t.inner_text("#figure")
            if i == 36:
                assert "53.32" in t.inner_text("#figure")
            if i == 21:
                t.select_option("#floor", "25000")
                assert "4 results" in t.inner_text("#count"), t.inner_text("#count")
            if i == 22:
                t.select_option("#filter", "CT")
                with t.expect_download() as info:
                    t.click("#export")
                with info.value.path().open(encoding="utf8") as f:
                    rs = list(csv.DictReader(f))
                    assert len(rs) == 25 and all(r["state"] == "CT" for r in rs)
                t.fill("#q", "070002")
                t.locator("td button").first.click()
                assert "070002" in t.inner_text("#details")
                t.keyboard.press("Escape")
            if i == 24:
                assert "17,592.71" in t.inner_text("#resultLab")
                t.select_option("#floor", "5000")
            if i == 29:
                t.select_option("#filter", "No match")
                assert "78 results" in t.inner_text("#count")
    t.locator("nav button").nth(35).click()
    links = t.locator("a[download]")
    assert links.count() == 53
    for a in links.all():
        name = a.get_attribute("href")
        resp = t.request.get(url + name)
        assert resp.ok and resp.body() == (SITE / name).read_bytes()
    for i in [0, 1, 15, 29, 40]:
        with t.expect_download() as info:
            links.nth(i).click()
        d = info.value
        assert d.path().read_bytes() == (SITE / d.suggested_filename).read_bytes()
    assert not errors, errors
    b.close()
