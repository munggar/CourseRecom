import asyncio

from app import ai_explainer
from app.config import settings


def test_gemini_api_key_is_sent_in_header_not_request_url(monkeypatch):
    calls = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {'candidates': [{'content': {'parts': [{'text': 'Alasan rekomendasi.'}]}}]}

    class Client:
        def __init__(self, timeout):
            calls['timeout'] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def post(self, url, headers, json):
            calls.update({'url': url, 'headers': headers, 'payload': json})
            return Response()

    monkeypatch.setattr(settings, 'gemini_api_key', 'test-secret-key')
    monkeypatch.setattr(ai_explainer.httpx, 'AsyncClient', Client)
    result = asyncio.run(ai_explainer.generate_explanation('Analitika Data', 'Kecerdasan Bisnis', 'A'))

    assert result == 'Alasan rekomendasi.'
    assert calls['url'].endswith(':generateContent')
    assert 'key=' not in calls['url']
    assert calls['headers']['x-goog-api-key'] == 'test-secret-key'
    assert calls['timeout'].read == 15
