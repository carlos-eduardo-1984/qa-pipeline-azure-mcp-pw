"""Sessões MCP: Azure DevOps (stdio local) e Playwright (stdio local)."""

import base64
import html
import json
import re
from contextlib import asynccontextmanager
from urllib.parse import unquote, urlparse

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

from .config import ROOT, env, headless

MAX_ITEMS = 1000
BATCH_SIZE = 200  # limite da API de work items


def azure_names() -> tuple[str, str]:
    """Organização e projeto, aceitando nomes simples ou URLs do Azure DevOps."""
    def parts(value: str) -> list[str]:
        value = value.strip().strip("\"'")
        url = urlparse(value)
        if not url.scheme:
            return [p for p in value.split("/") if p]
        found = [unquote(p) for p in url.path.split("/") if p]
        host = url.hostname or ""
        if host.endswith(".visualstudio.com"):  # formato antigo: org no domínio
            found.insert(0, host.split(".")[0])
        return found

    org = parts(env("ORG_ID"))
    project = parts(env("AZURE_DEVOPS_PROJECT"))
    if not org or not project:
        raise RuntimeError("Defina ORG_ID e AZURE_DEVOPS_PROJECT no .env")
    # Num URL .../org/projeto, a organização é o 1.º segmento e o projeto o último.
    names = org[0], unquote(project[-1])
    for name in names:
        if ":" in name:
            raise RuntimeError(f"Nome inválido no .env: {name!r}")
    if re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", names[0]):
        raise RuntimeError("ORG_ID tem um GUID; use o nome da organização (dev.azure.com/<nome>).")
    return names


def server_params(server: str) -> StdioServerParameters:
    if server == "azure-devops":
        cli = ROOT / "node_modules" / "@azure-devops" / "mcp" / "dist" / "index.js"
        # O servidor espera o PAT em base64 no formato "email:token" (o email pode ser vazio).
        pat = base64.b64encode(f":{env('AZURE_DEVOPS_PAT')}".encode()).decode()
        return StdioServerParameters(
            command="node",
            args=[str(cli), azure_names()[0],
                  "--authentication", "pat", "--domains", "work-items"],
            env={**get_default_environment(), "PERSONAL_ACCESS_TOKEN": pat},
        )
    cli = ROOT / "node_modules" / "@playwright" / "mcp" / "cli.js"
    return StdioServerParameters(
        command="node",
        args=[str(cli), "--isolated", *(["--headless"] if headless() else [])],
    )


@asynccontextmanager
async def session(server: str):
    """Uma única sessão por nó, para o navegador manter o estado entre chamadas."""
    async with stdio_client(server_params(server)) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            await client.initialize()
            yield client


async def call(s: ClientSession, tool: str, args: dict) -> str:
    result = await s.call_tool(tool, args)
    text = "\n".join(
        c.text for c in result.content if getattr(c, "type", "") == "text"
    )
    if getattr(result, "isError", False) or getattr(result, "is_error", False):
        raise RuntimeError(f"MCP {tool}: {text[:500]}")
    return text


def parse_json(raw: str):
    """Remove os delimitadores <<nonce>> que o MCP do Azure DevOps põe à volta dos dados."""
    wrapped = re.match(r"\s*<<([0-9a-f]+)>>[^\n]*\n(.*)\n<</\1>>\s*$", raw, re.DOTALL)
    try:
        return json.loads(wrapped[2] if wrapped else raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Resposta inesperada do Azure DevOps MCP: {raw[:500]}") from exc


def html_to_text(value: str) -> str:
    """Os campos de texto do Azure DevOps vêm em HTML."""
    value = re.sub(r"(?i)</t[dh]>", " | ", value or "")
    value = re.sub(r"(?i)<li[^>]*>", "- ", value)
    value = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|h[1-6])>", "\n", value)
    value = html.unescape(re.sub(r"<[^>]+>", "", value)).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n\n", value).strip()


async def search_work_items() -> list[dict]:
    """Work items do projeto AZURE_DEVOPS_PROJECT com a tag AZURE_DEVOPS_TAG (por omissão, test-ui)."""
    project = azure_names()[1]
    tag = env("AZURE_DEVOPS_TAG", "test-ui").replace("'", "''")
    wiql = ("SELECT [System.Id] FROM WorkItems "
            "WHERE [System.TeamProject] = @project "
            f"AND [System.Tags] CONTAINS '{tag}' "
            "ORDER BY [System.Id]")

    async with session("azure-devops") as s:
        data = parse_json(await call(s, "wit_query", {
            "action": "wiql", "project": project, "wiql": wiql, "top": MAX_ITEMS}))
        ids = [item["id"] for item in data.get("workItems", [])]
        if len(ids) >= MAX_ITEMS:
            raise RuntimeError(f"A consulta atingiu {MAX_ITEMS} itens; refine a tag.")

        print(f"{len(ids)} work items com a tag '{tag}' no projeto {project}")
        issues: list[dict] = []
        for start in range(0, len(ids), BATCH_SIZE):
            items = parse_json(await call(s, "wit_work_item", {
                "action": "get_batch", "project": project,
                "ids": ids[start:start + BATCH_SIZE],
                "fields": ["System.Title", "System.Description",
                           "Microsoft.VSTS.Common.AcceptanceCriteria"],
            }))
            for item in items:
                fields = item.get("fields", {})
                description = html_to_text(fields.get("System.Description", ""))
                criteria = html_to_text(fields.get("Microsoft.VSTS.Common.AcceptanceCriteria", ""))
                if criteria:
                    description += f"\n\nAcceptance criteria\n{criteria}"
                issues.append({
                    "key": str(item["id"]),
                    "summary": fields.get("System.Title", ""),
                    "description": description.strip(),
                })
        return issues


async def search_jira(jql: str = "") -> list[dict]:
    """Compatibilidade com os nós existentes; o JQL é ignorado."""
    return await search_work_items()