import asyncio
import sys

from . import llm
from .config import headless, max_reviews
from .graph import graph


async def main() -> int:
    provider, model = llm.settings()  # falha cedo se a configuração estiver errada
    print(f"LLM: {provider} ({model or 'padrão'}) | revisões: {max_reviews()} | "
          f"headless: {headless()}")
    final = await graph.ainvoke({}, {"recursion_limit": 10 + 3 * max_reviews()})
    if not final["test_cases"]:
        print("Nenhum caso de teste encontrado para o JQL.")
        return 2
    return 0 if final["pass_rate"] == 100 else 1


sys.exit(asyncio.run(main()))
