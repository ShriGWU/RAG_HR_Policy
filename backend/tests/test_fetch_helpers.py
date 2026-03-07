from app.rag.ingest.fetch import _looks_like_shell_page, _parse_sitemap_urls


def test_parse_sitemap_urls_from_urlset() -> None:
    xml_text = """
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://example.com/handbook</loc></url>
      <url><loc>https://example.com/handbook/pto</loc></url>
    </urlset>
    """

    page_urls, sitemap_urls = _parse_sitemap_urls(xml_text)

    assert page_urls == [
        "https://example.com/handbook",
        "https://example.com/handbook/pto",
    ]
    assert sitemap_urls == []


def test_parse_sitemap_urls_from_sitemap_index() -> None:
    xml_text = """
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://example.com/sitemap-pages.xml</loc></sitemap>
    </sitemapindex>
    """

    page_urls, sitemap_urls = _parse_sitemap_urls(xml_text)

    assert page_urls == []
    assert sitemap_urls == ["https://example.com/sitemap-pages.xml"]


def test_looks_like_shell_page_for_notion_shell() -> None:
    html_text = """
    <html data-notion-html="web">
      <head><title>Notion</title></head>
      <body><div id="root"></div></body>
    </html>
    """

    assert _looks_like_shell_page(html_text, []) is True


def test_looks_like_shell_page_for_real_content() -> None:
    html_text = """
    <html>
      <head><title>Employee Handbook</title></head>
      <body>
        <h1>Time Off</h1>
        <p>This handbook explains paid time off, holidays, and leave benefits.</p>
        <a href="/handbook/pto">Read more</a>
      </body>
    </html>
    """

    assert _looks_like_shell_page(html_text, ["https://example.com/handbook/pto"]) is False
