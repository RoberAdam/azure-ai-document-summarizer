import types

import docsum.pipeline as pipeline
from docsum.config import load_settings


class _Client:
    class chat:
        class completions:
            @staticmethod
            def create(**kwargs):
                text = "## Summary\nOrder 10265 was shipped on 2016-08-12. Total 1176.0.\n\n## Key points\n- Order 10265\n- Total 1176.0"
                return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))])


def test_pipeline_end_to_end_with_fake_model(monkeypatch):
    monkeypatch.setattr(pipeline, "get_openai_client", lambda settings: (_Client(), "fake-model"))
    result = pipeline.run_pipeline("data/samples/order.txt", "English", load_settings())
    assert result["summary"].startswith("## Summary") and result["chunks"] == 1
    assert sum(c.max_score for c in result["checks"]) == 40
