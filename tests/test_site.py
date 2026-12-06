"""Browser tests for the four pages (headless Chromium via Playwright).

Run:  pytest tests/test_site.py
Screenshots of every page (desktop and phone) are written to
test-results/screenshots/ for a visual check.
"""
from __future__ import annotations

import csv
import re

import pytest

from conftest import ROOT, SCREENSHOTS

PAGES = ["index.html", "map.html", "database.html", "about.html"]


def data_rows():
    with (ROOT / "data.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def wait_for_table(page):
    page.wait_for_selector("#csv-table tbody tr")
    page.wait_for_selector(".dataTables_info")


def table_total(page) -> int:
    info = page.locator(".dataTables_info").inner_text()
    m = re.search(r"of ([\d,]+) entries", info)
    assert m, info
    return int(m.group(1).replace(",", ""))


def wait_for_map(page):
    page.wait_for_function("document.getElementById('map').dataset.loaded !== undefined")


# ---------------------------------------------------------------- all pages

@pytest.mark.parametrize("path", PAGES)
def test_page_loads_cleanly(probe, path):
    page = probe.goto(path)
    if path == "database.html":
        wait_for_table(page)
    if path == "map.html":
        wait_for_map(page)
    page.wait_for_timeout(300)
    probe.assert_clean()


@pytest.mark.parametrize("path", PAGES)
def test_navbar_and_footer(probe, path):
    page = probe.goto(path)
    links = page.locator(".site-nav a")
    assert links.count() == 4
    active = page.locator(".site-nav a.active")
    assert active.count() == 1
    assert active.get_attribute("href") == path
    assert "CC BY-SA 4.0" in page.locator(".site-footer").inner_text()


@pytest.mark.parametrize("path", PAGES)
def test_screenshots_and_no_sideways_scroll_on_phone(mobile_probe, path):
    page = mobile_probe.goto(path)
    if path == "database.html":
        wait_for_table(page)
    if path == "map.html":
        wait_for_map(page)
    page.wait_for_timeout(300)
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SCREENSHOTS / f"{path[:-5]}-phone.png"), full_page=True)
    if path != "database.html":  # the table itself scrolls sideways inside its box
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 1, f"{path} is {overflow}px wider than the phone screen"
    mobile_probe.assert_clean()


@pytest.mark.parametrize("path", PAGES)
def test_desktop_screenshots(probe, path):
    page = probe.goto(path)
    if path == "database.html":
        wait_for_table(page)
    if path == "map.html":
        wait_for_map(page)
    page.wait_for_timeout(300)
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SCREENSHOTS / f"{path[:-5]}-desktop.png"))


# ---------------------------------------------------------------- home

def test_home_stats_match_data(probe):
    page = probe.goto("index.html")
    page.wait_for_selector("#stats .stat-value")
    stats = page.locator("#stats").inner_text()
    rows = data_rows()
    assert f"{len(rows)}\nprojects" in stats
    assert f"{len({r['Country'] for r in rows})}\ncountries" in stats


# ---------------------------------------------------------------- database

def test_table_has_every_row(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    assert table_total(page) == len(data_rows())


def test_table_hides_internal_columns(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    headers = page.locator("#csv-table thead th").all_inner_texts()
    for hidden in ["Figure", "Latitude", "Longitude", "Comments"]:
        assert hidden not in headers
    assert not any(h.startswith("Ref_") for h in headers)
    assert "Capture width ratio (%)" in headers


def test_table_search(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    page.fill(".dataTables_filter input", "Mutriku")
    assert page.locator("#csv-table tbody tr").count() == 1
    assert "Mutriku" in page.locator("#csv-table tbody tr").inner_text()


def test_table_search_from_url(probe):
    page = probe.goto("database.html?search=OBREC")
    wait_for_table(page)
    assert page.locator("#csv-table tbody tr").count() == 1


@pytest.mark.parametrize("column", ["Technology", "Phase", "Country", "Type of breakwater"])
def test_table_filters(probe, column):
    page = probe.goto("database.html")
    wait_for_table(page)
    rows = data_rows()
    value = sorted({v.strip() for r in rows for v in r[column].split(";") if v.strip()})[0]
    expected = sum(1 for r in rows if value in [v.strip() for v in r[column].split(";")])
    page.select_option(f'select[data-column="{column}"]', value)
    page.select_option(".dataTables_length select", "100")
    assert page.locator("#csv-table tbody tr").count() == expected
    page.click("#reset-filters")
    assert table_total(page) == len(rows)


def test_numeric_sort_of_capacity(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    page.select_option(".dataTables_length select", "100")
    headers = page.locator("#csv-table thead th").all_inner_texts()
    col = headers.index("Installed capacity (kW)") + 1
    page.locator("#csv-table thead th").nth(col - 1).click()  # ascending
    values = page.locator(f"#csv-table tbody td:nth-child({col})").all_inner_texts()
    numbers = [float(v) for v in values if re.fullmatch(r"[\d.]+", v)]
    assert numbers == sorted(numbers), values


def test_paper_links_are_safe_external_links(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    links = page.locator("#csv-table td.papers a")
    assert links.count() > 0
    for i in range(links.count()):
        a = links.nth(i)
        assert re.match(r"https?://", a.get_attribute("href"))
        assert a.get_attribute("target") == "_blank"
        assert "noopener" in a.get_attribute("rel")
        assert "onclick" not in (a.evaluate("e => e.outerHTML"))


def test_map_links_from_table(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    href = page.locator("#csv-table a.map-link").first.get_attribute("href")
    assert href.startswith("map.html?site=")


def test_row_click_opens_details_with_photo_and_credit(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    row = next(r for r in data_rows() if r["Figure credit"] not in ("", "Unknown"))
    page.fill(".dataTables_filter input", row["Name"])
    page.locator("#csv-table tbody tr").first.locator("td").nth(0).click()
    modal = page.locator("#modal")
    modal.wait_for(state="visible")
    assert page.locator("#modal-title").inner_text() == row["Name"]
    assert row["Figure credit"] in modal.inner_text()
    assert "PTO" in modal.inner_text()
    page.wait_for_function("() => { const i = document.querySelector('#modal img'); return i && i.complete && i.naturalWidth > 0; }")
    page.keyboard.press("Escape")
    modal.wait_for(state="hidden")


def test_links_in_rows_do_not_open_details(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    with page.expect_navigation():
        page.locator("#csv-table a.map-link").first.click()
    assert "map.html?site=" in page.url


def test_phone_table_shows_key_columns_only(mobile_probe):
    page = mobile_probe.goto("database.html")
    wait_for_table(page)
    visible = [t for t in page.locator("#csv-table thead th:visible").all_inner_texts()]
    assert [v.strip() for v in visible] == ["Name", "Technology", "Country", "Phase"]


@pytest.mark.parametrize("path, fixed", [("index.html", False), ("database.html", False), ("about.html", False), ("map.html", True)])
def test_footer_fixed_only_on_map(probe, path, fixed):
    page = probe.goto(path)
    position = page.locator(".site-footer").evaluate("e => getComputedStyle(e).position")
    assert (position == "fixed") == fixed
    assert "Photos belong to their respective owners" in page.locator(".site-footer").inner_text()


def test_csv_download(probe):
    page = probe.goto("database.html")
    wait_for_table(page)
    link = page.locator("a[download]")
    assert link.get_attribute("href") == "data.csv"
    resp = page.request.get(f"{probe.base_url}/data.csv")
    assert resp.ok


def test_values_are_escaped(probe, tmp_path):
    """A '<' in the data must show as text, not become HTML."""
    page = probe.page
    csv_text = (ROOT / "data.csv").read_text(encoding="utf-8").replace(
        "Mutriku;OWC", "Mutriku <b>bold</b>;OWC", 1
    )
    page.route("**/data.csv*", lambda route: route.fulfill(body=csv_text, content_type="text/csv"))
    probe.goto("database.html")
    wait_for_table(page)
    assert page.locator("#csv-table tbody b").count() == 0
    page.fill(".dataTables_filter input", "bold")
    assert page.locator("#csv-table tbody tr").count() == 1


# ---------------------------------------------------------------- map

def test_map_has_a_marker_per_project(probe):
    page = probe.goto("map.html")
    wait_for_map(page)
    assert int(page.locator("#map").get_attribute("data-loaded")) == len(data_rows())


def test_map_marker_click_opens_popup_with_photo(probe):
    page = probe.goto("map.html")
    wait_for_map(page)
    # Zoom to one project so its marker is not overlapped, then click it.
    pixel = page.evaluate(
        """() => {
            const f = jsonSource_WECintegratedBreakwaters_2.getFeatures()
                .find(f => f.get('_name') === 'Pico-OWC');
            const c = f.getGeometry().getCoordinates();
            map.getView().setCenter(c); map.getView().setZoom(10); map.renderSync();
            return map.getPixelFromCoordinate(c);
        }"""
    )
    box = page.locator("#map").bounding_box()
    page.mouse.click(box["x"] + pixel[0], box["y"] + pixel[1])
    popup = page.locator("#popup-content")
    popup.wait_for(state="visible")
    assert "Pico-OWC" in popup.inner_text()
    img = popup.locator("img")
    img.wait_for()
    page.wait_for_function("img => img.complete && img.naturalWidth > 0", arg=img.element_handle())
    probe.assert_clean()


def test_every_project_photo_loads(probe):
    """Opens each project via the deep link and checks its photo really loads."""
    page = probe.page
    for row in data_rows():
        if not row["Figure"]:
            continue
        probe.goto(f"map.html?site={row['Name']}")
        wait_for_map(page)
        img = page.locator("#popup-content img")
        img.wait_for()
        ok = page.evaluate(
            "img => new Promise(r => img.complete ? r(img.naturalWidth > 0)"
            " : (img.onload = () => r(true), img.onerror = () => r(false)))",
            img.element_handle(),
        )
        assert ok, f"Photo for {row['Name']} ({row['Figure']}) did not load"
    probe.assert_clean()


def test_map_deep_link_opens_popup(probe):
    page = probe.goto("map.html?site=Mutriku")
    wait_for_map(page)
    popup = page.locator("#popup-content")
    popup.wait_for(state="visible")
    assert "Mutriku" in popup.inner_text()
    assert popup.locator('a[href="database.html?search=Mutriku"]').count() == 1


def test_map_filter(probe):
    page = probe.goto("map.html")
    wait_for_map(page)
    rows = data_rows()
    existing = sum(1 for r in rows if r["Phase"] == "Existing")
    page.select_option('.wec-filter select[data-column="Phase"]', "Existing")
    assert page.locator(".wec-count").inner_text() == f"Showing {existing} of {len(rows)}"
    hidden = page.evaluate(
        "jsonSource_WECintegratedBreakwaters_2.getFeatures().filter(f => f.get('_hidden')).length"
    )
    assert hidden == len(rows) - existing


def test_map_attribution_visible(probe):
    page = probe.goto("map.html")
    wait_for_map(page)
    attribution = page.locator(".bottom-attribution")
    assert "Esri" in attribution.inner_text()
    box = attribution.bounding_box()
    footer = page.locator(".site-footer").bounding_box()
    assert box["y"] + box["height"] <= footer["y"] + 1, "Attribution is hidden behind the footer"


def test_map_has_no_extra_tools(probe):
    """Title box, info box, measuring tool and place search were removed."""
    page = probe.goto("map.html")
    wait_for_map(page)
    for sel in [".top-left-title", "#abstract", ".measure-control", ".ol-geocoder"]:
        assert page.locator(sel).count() == 0, sel


def test_map_popup_shows_photo_credit(probe):
    rows = {r["Name"]: r for r in data_rows()}
    credited = [n for n, r in rows.items() if r["Figure credit"] not in ("", "Unknown")]
    uncredited = [n for n, r in rows.items() if r["Figure credit"] == "Unknown"]
    page = probe.page
    for name in credited[:2]:
        probe.goto(f"map.html?site={name}")
        wait_for_map(page)
        credit = page.locator("#popup-content .photo-credit")
        credit.wait_for()
        assert rows[name]["Figure credit"] in credit.inner_text()
    if uncredited:
        probe.goto(f"map.html?site={uncredited[0]}")
        wait_for_map(page)
        page.locator("#popup-content img").wait_for()
        assert page.locator("#popup-content .photo-credit").count() == 0


# ---------------------------------------------------------------- about

def test_about_form_uses_embeddable_url(probe):
    page = probe.goto("about.html")
    src = page.locator("iframe").get_attribute("src")
    assert src.startswith("https://docs.google.com/forms/") and "embedded=true" in src
