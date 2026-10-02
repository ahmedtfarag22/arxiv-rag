from arxiv_rag.fetch import parse_feed

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2409.01234v2</id>
    <updated>2024-09-05T10:00:00Z</updated>
    <published>2024-09-02T17:59:59Z</published>
    <title>A Study of
      Retrieval</title>
    <summary>  We study   retrieval.
    </summary>
    <author><name>Ada Lovelace</name></author>
    <author><name>Alan Turing</name></author>
    <link href="http://arxiv.org/abs/2409.01234v2" rel="alternate" type="text/html"/>
    <link title="pdf" href="http://arxiv.org/pdf/2409.01234v2" rel="related" type="application/pdf"/>
    <category term="cs.CL" scheme="http://arxiv.org/schemas/atom"/>
    <category term="cs.LG" scheme="http://arxiv.org/schemas/atom"/>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2409.09999v1</id>
    <updated>2024-09-03T00:00:00Z</updated>
    <published>2024-09-03T00:00:00Z</published>
    <title>No PDF link</title>
    <summary>Skipped.</summary>
    <author><name>Nobody</name></author>
  </entry>
</feed>"""


def test_parse_feed():
    [p] = parse_feed(FEED)  # the entry without a PDF link is skipped
    assert p.arxiv_id == "2409.01234"
    assert p.version == 2
    assert p.title == "A Study of Retrieval"
    assert p.abstract == "We study retrieval."
    assert p.authors == ["Ada Lovelace", "Alan Turing"]
    assert p.categories == ["cs.CL", "cs.LG"]
    assert p.pdf_url == "http://arxiv.org/pdf/2409.01234v2"
    assert p.published_at.year == 2024 and p.published_at.tzinfo is not None
