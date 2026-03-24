"""
run_demo.py — Hybrid Tool Selection Agent
Kullanım:
    python run_demo.py                  # 4 örnek senaryo
    python run_demo.py --interactive    # Serbest sorgu
    python run_demo.py --task "..."     # Tek görev
"""

import os
import sys
import argparse
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.rule import Rule

from app.registry import ToolRegistry
from app.tool_search import ToolSearchService
from app.agent import MainAgent
from app.tools import get_all_tools

load_dotenv()
console = Console()


def build_system() -> MainAgent:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        console.print("[red]OPENAI_API_KEY bulunamadı. .env dosyasını kontrol edin.[/red]")
        sys.exit(1)

    registry = ToolRegistry()
    for tool in get_all_tools():
        registry.register(tool)
    console.print(f"[green]✓ {len(registry.list_names())} araç yüklendi:[/green] {registry.list_names()}\n")

    for t in registry._tools.values():
        if t.metadata.name in {"math_tool", "translation_tool", "timer_tool"}:
           print("\nDEBUG:", t.metadata.name)
           print("tags:", t.metadata.tags)
           print("examples:",  t.metadata.examples)

    tool_search = ToolSearchService(registry)
    client = OpenAI(api_key=api_key)
    return MainAgent(registry, tool_search, client)


#Demo senaryoları

SCENARIOS = [
    {
        "title": "Senaryo 1 — Başarılı: Hava Durumu",
        "task": "Bursa'da bugün hava nasıl?",
    },
    {
        "title": "Senaryo 2 — Başarılı: Döviz Çevirme",
        "task": "250 Euro kaç Türk lirası yapar?",
    },
    {
        "title": "Senaryo 3 — Başarılı: Matematik İşlemi",
        "task": "245 ile 78'in toplamının 3 katı kaç eder?",
    },
    {
        "title": "Senaryo 4 — Başarılı: Web Arama",
        "task": "Yapay zeka agent mimarileri hakkında web'de kısa bir arama yap.",
    },
    {
        "title": "Senaryo 5 — Başarılı: Takvim Etkinliği",
        "task": "Yarın saat 14:00 için 'Toplantı' adlı bir takvim etkinliği oluştur.",
    },
    {
        "title": "Senaryo 6 — Başarılı: Veritabanı Sorgusu",
        "task": "Müşteri veritabanında son siparişleri getir.",
    },
    {
        "title": "Senaryo 7 — Başarılı: Doküman Okuma",
        "task": "Bu dokümanı oku: https://example.com/report.pdf",
    },
    {
        "title": "Senaryo 8 — Başarılı: Çeviri",
        "task": "Şunu İngilizceye çevir: Yarın toplantıya katılacağım.",
    },
    {
        "title": "Senaryo 9 — Başarılı: E-posta Gönderme",
        "task": "Zeynep'e (zeynep@example.com) toplantı hatırlatma e-postası gönder.",
    },
    {
        "title": "Senaryo 10 — Başarılı: Zamanlayıcı",
        "task": "15 dakikalık bir zamanlayıcı başlat.",
    },
    {
        "title": "Senaryo 11 — Başarısız: Uygun Araç Yok",
        "task": "Startup'ım için bir logo tasarla.",
    },
]


def run_scenarios(agent: MainAgent) -> None:
    for s in SCENARIOS:
        console.print()
        console.rule(f"[bold yellow]{s['title']}[/bold yellow]")
        agent.handle_request(s["task"])
        console.print()


def run_interactive(agent: MainAgent) -> None:
    console.rule("[bold cyan]İnteraktif Mod — çıkmak için 'q'[/bold cyan]")
    while True:
        try:
            task = input("\nGörev: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if task.lower() in {"q", "quit", "exit", "çık"}:
            break
        if task:
            agent.handle_request(task)



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interactive", "-i", action="store_true")
    parser.add_argument("--task", "-t", type=str)
    args = parser.parse_args()

    agent = build_system()

    if args.task:
        agent.handle_request(args.task)
    elif args.interactive:
        run_interactive(agent)
    else:
        run_scenarios(agent)
