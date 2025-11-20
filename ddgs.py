# ddgs.py (simple wrapper)
from duckduckgo_search import ddg as _ddg
results = ddg("your query here", max_results=5)
class DDGS:
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        return False
    def text(self, query, max_results=5):
        return _ddg(query, max_results=max_results)
