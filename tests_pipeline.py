"""Testa o grafo inteiro com Jira, LLM e UI simulados (Playwright e Allure reais)."""
import asyncio
import json
from contextlib import asynccontextmanager

from qa_pipeline import llm, mcp_servers, review, validation
from qa_pipeline.graph import graph

SPEC = """```typescript
import { test, expect } from '../fixtures';
test('[AIT-1-TC01] soma', async () => { const one = 1; expect(one + %s).toBe(2); });
```"""


def test_policy(tmp_path):
    head = "import { test, expect } from '../fixtures';\n"
    good = "test('[AIT-1-TC01] a', async ({ page }) => { await expect(page).toHaveTitle('x'); });"

    def check(body, old=None):
        new = tmp_path / "new.spec.ts"
        new.write_text(head + body, encoding="utf-8")
        if old:
            (tmp_path / "old.spec.ts").write_text(head + old, encoding="utf-8")
        return validation.policy(new, ["AIT-1-TC01"], tmp_path / "old.spec.ts" if old else None)

    assert check(good, good) == []
    for bad in (
        good.replace("test(", "test.skip("),
        good.replace("test(", "test.fixme("),
        good.replace("{ await", "{ test.skip(); await"),
        good.replace("{ await", "{ test.info().skip(); await"),
        good.replace("{ await", "{ test['skip'](); await"),
        good.replace("{ await", "{ const t = test; await"),
        good.replace("{ await", "{ return; await"),
        good.replace("{ await", "{ if (page) await"),
        good.replace("await expect(page).toHaveTitle('x');", ""),
        "// " + good,
    ):
        assert check(bad), bad
    assert check(good.replace("'x'", "'y'"), good)


def test_flow(monkeypatch):
    async def jira(jql):
        return [{"key": "AIT-1", "summary": "s", "description": "d"}]

    async def ask(prompt):
        if prompt.startswith("Extraia"):
            return '[{"title": "soma", "steps": [], "expected": "2"}]'
        if prompt.startswith("Reproduza"):
            return '{"tool": "done"}'
        return SPEC % (1 if prompt.startswith("Corrija") else 0)

    @asynccontextmanager
    async def session(server):
        yield None

    async def call(s, tool, args):
        return "{}"

    monkeypatch.setenv("BASE_URL", "http://localhost")
    monkeypatch.setenv("MAX_REVIEWS", "1")
    for target, name, fake in ((mcp_servers, "search_jira", jira), (llm, "ask", ask),
                               (mcp_servers, "session", session), (mcp_servers, "call", call)):
        monkeypatch.setattr(target, name, fake)
    final = asyncio.run(graph.ainvoke({}))
    assert [h["pass_rate"] for h in final["history"]] == [0, 100]


def test_providers(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    for name, (_, key, default) in llm.PROVIDERS.items():
        monkeypatch.setenv("LLM_PROVIDER", name)
        monkeypatch.setenv(key, "x")
        assert llm.settings() == (name, default)


def test_jira_response_shapes(monkeypatch):
    issue = {"key": "AIT-2", "fields": {"summary": "s", "description": "d"}}
    pages = [{"data": {"isLast": False, "nextPageToken": "n", "issues": [issue]}},
             {"issues": [issue], "isLast": True}]
    sent = []

    @asynccontextmanager
    async def session(server):
        yield None

    async def call(s, tool, args):
        sent.append(args.get("nextPageToken"))
        return json.dumps(pages[len(sent) - 1])

    monkeypatch.setenv("JIRA_CLOUD_ID", "c")
    monkeypatch.setattr(mcp_servers, "session", session)
    monkeypatch.setattr(mcp_servers, "call", call)
    found = asyncio.run(mcp_servers.search_jira("x"))
    assert [i["description"] for i in found] == ["d", "d"] and sent == [None, "n"]


def test_start_url():
    base = "https://app.test/"
    assert review._start_url(base, "await page.goto('/large-form');") == base + "large-form"
    assert review._start_url(base, "await page.goto('https://outro.test/x');") == base


def test_review_survives_failures(monkeypatch):
    async def jira(jql):
        return [{"key": "AIT-1", "summary": "s", "description": "d"}]

    async def ask(prompt):
        if prompt.startswith("Extraia"):
            return '[{"title": "soma", "steps": [], "expected": "2"}]'
        if prompt.startswith("Corrija"):
            raise TimeoutError("LLM")
        return SPEC % 0

    @asynccontextmanager
    async def session(server):
        yield None

    async def call(s, tool, args):
        if args.get("url") and server_down:
            raise RuntimeError("navegador indisponível")
        return "{}"

    server_down = []
    monkeypatch.setenv("BASE_URL", "http://localhost")
    monkeypatch.setenv("MAX_REVIEWS", "1")
    real_explore = review._explore

    async def explore(*args):
        server_down.append(True)
        return await real_explore(*args)

    for target, name, fake in ((mcp_servers, "search_jira", jira), (llm, "ask", ask),
                               (mcp_servers, "session", session), (mcp_servers, "call", call),
                               (review, "_explore", explore)):
        monkeypatch.setattr(target, name, fake)
    final = asyncio.run(graph.ainvoke({}))
    assert final["message"].startswith("REPROVADO")
