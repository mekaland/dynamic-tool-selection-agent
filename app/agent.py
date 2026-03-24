"""
Main Agent
──────────
İki aşamalı hibrit yaklaşım:

  Aşama 1 — Araç Bulma (API'siz, TF-IDF):
    Tool Search servisi hangi aracın kullanılacağını bulur.
    Bu adım hiç OpenAI API çağrısı yapmaz.

  Aşama 2 — Parametre Çıkarma (GPT function calling):
    Sadece seçilen araçların şemaları GPT'ye gönderilir.
    GPT kullanıcı metninden doğru parametreleri çıkarır.
    "Bursa", "New York", "falan şehir" hepsini halleder —
    hardcode regex yoktur.

Neden bu ayrım önemli?
  - Retrieval adımı deterministik ve API'siz → hızlı, ücretsiz
  - Parametre çıkarma adımı LLM tabanlı → genel, sağlam
"""

import json
from typing import Any, Dict, List
from openai import OpenAI
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from app.registry import ToolRegistry
from app.tool_search import ToolSearchService

console = Console()

# GPT'ye verilen sistem promptu — kasıtlı olarak araç tanımı içermez
SYSTEM_PROMPT = """You are a helpful assistant. You solve tasks using only the tools provided to you dynamically.

Rules:
- Only use tools that are explicitly provided to you.
- Extract parameters accurately from the user's request.
- After receiving tool results, give the user a clear and concise answer in the same language they used.
- If no tool is available, say so clearly."""


class MainAgent:
    def __init__(
        self,
        registry: ToolRegistry,
        tool_search: ToolSearchService,
        openai_client: OpenAI,
    ) -> None:
        self.registry = registry
        self.tool_search = tool_search
        self.client = openai_client

    # ── Public API ─────────────────────────────────────────────────────────────

    def handle_request(self, user_task: str) -> Dict[str, Any]:
        console.print(Panel(f"[bold]Görev:[/bold] {user_task}", style="blue"))

        # ── Aşama 1: TF-IDF ile araç bul (API çağrısı yok) ────────────────────
        console.print("\n[cyan]Aşama 1:[/cyan] Araç aranıyor (TF-IDF, API'siz)...")
        candidates = self.tool_search.search(user_task, top_k=3)

        self._print_candidates(candidates)

        if not candidates:
            msg = "Bu görev için sistemde uygun bir araç bulunamadı."
            console.print(Panel(f"[yellow]{msg}[/yellow]", title="Sonuç"))
            return {"status": "no_tool_found", "message": msg, "task": user_task}

        # ── Aşama 2: GPT ile parametre çıkar ve görevi çalıştır ────────────────
        console.print(f"\n[cyan]Aşama 2:[/cyan] GPT'ye {len(candidates)} araç şeması gönderiliyor...")
        result = self._run_with_gpt(user_task, candidates)

        console.print(Panel(str(result.get("answer", result)), title="[green]Agent Yanıtı[/green]", style="green"))
        return result

    # ── GPT Agentic Loop ───────────────────────────────────────────────────────

    def _run_with_gpt(self, user_task: str, candidates: List[Dict]) -> Dict[str, Any]:
        # Sadece seçilen araçların şemalarını GPT'ye ver
        openai_tools = [
            {
                "type": "function",
                "function": {
                    "name": c["tool_name"],
                    "description": c["description"],
                    "parameters": c["input_schema"],
                }
            }
            for c in candidates
        ]

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_task},
        ]

        for step in range(5):  # max 5 adım
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
            )
            msg = response.choices[0].message
            messages.append(msg.model_dump(exclude_unset=True))

            # Araç çağrısı yok → nihai yanıt
            if not msg.tool_calls:
                return {"status": "success", "answer": msg.content}

            # Araç çağrıları var → çalıştır
            for call in msg.tool_calls:
                tool_result = self._execute(call)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(tool_result, ensure_ascii=False),
                })

        return {"status": "success", "answer": "Maksimum adım sayısına ulaşıldı."}

    # ── Araç Çalıştırma ────────────────────────────────────────────────────────

    def _execute(self, tool_call) -> Any:
        name = tool_call.function.name
        try:
            args = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            args = {}

        console.print(f"  [magenta]→ Araç:[/magenta] [bold]{name}[/bold]  args={args}")

        tool = self.registry.get_tool(name)
        if not tool:
            return {"error": f"'{name}' aracı bulunamadı."}
        try:
            result = tool.handler(**args)
            console.print(f"  [dim]← Sonuç: {str(result)[:120]}[/dim]")
            return result
        except Exception as e:
            return {"error": str(e)}

    # ── Yardımcı: Aday tablosu ─────────────────────────────────────────────────

    def _print_candidates(self, candidates: List[Dict]) -> None:
        if not candidates:
            console.print("[yellow]  Hiç aday bulunamadı.[/yellow]")
            return
        table = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
        table.add_column("Araç",    style="green")
        table.add_column("Lexical", justify="right")
        table.add_column("Semantic",justify="right")
        table.add_column("Rerank",  justify="right")
        table.add_column("Final",   justify="right", style="bold yellow")
        for c in candidates:
            table.add_row(
                c["tool_name"],
                str(c["lexical_score"]),
                str(c["semantic_score"]),
                str(c["rerank_boost"]),
                str(c["final_score"]),
            )
        console.print(table)
