"""Offline check: stub Claude client, no API key needed."""
from pathlib import Path
from types import SimpleNamespace
import digest


class StubClient:
    def __init__(self):
        self.messages = self
    def parse(self, **kw):
        out = digest.Batch(items=[
            digest.Item(id=1, summary="B summary", category="tools", relevance=5, sentiment="positive"),
            digest.Item(id=0, summary="A summary", category="news", relevance=2, sentiment="neutral"),
            digest.Item(id=9, summary="hallucinated", category="x", relevance=5, sentiment="neutral"),
        ])
        return SimpleNamespace(parsed_output=out)


def test_analyse_and_write(tmp_path=Path("test_out")):
    items = [{"title": "A", "link": "http://a", "published": "", "text": "a"},
             {"title": "B", "link": "http://b", "published": "", "text": "b"}]
    rows = digest.analyse(StubClient(), items, "AI")
    assert [r["title"] for r in rows] == ["B", "A"]  # sorted by relevance, bad id dropped
    digest.write_outputs(rows, tmp_path)
    assert "B summary" in (tmp_path / "digest.csv").read_text(encoding="utf-8")
    assert "★★★★★" in (tmp_path / "digest.html").read_text(encoding="utf-8")


if __name__ == "__main__":
    test_analyse_and_write()
    print("ok")
