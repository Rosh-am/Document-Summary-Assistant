from app.pipeline import readability, summarize


def test_summary_has_content():
    text = (
        "Artificial intelligence helps organizations process documents quickly. "
        "Document systems can extract information from large collections. "
        "Good summaries preserve the main ideas while reducing reading time. "
        "Clear key points help readers understand important decisions."
    )
    summary, points, keywords = summarize(text, "Medium")
    assert summary
    assert points
    assert keywords


def test_readability_range():
    score = readability("This is a simple sentence. This is another simple sentence.", 2, 10)
    assert 0 <= score <= 100
