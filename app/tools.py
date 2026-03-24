"""
Mock Tool Handlers + Registry Kayıtları
────────────────────────────────────────
Yeni araç eklemek için:
  1. Handler fonksiyonu yaz
  2. get_all_tools() listesine RegisteredTool olarak ekle
  3. Başka hiçbir dosyaya dokunma
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List
from app.schemas import RegisteredTool, ToolMetadata


# ── Handler'lar ────────────────────────────────────────────────────────────────

def weather_tool(location: str) -> Dict[str, Any]:
    mock = {
        "istanbul": {"temperature_c": 18, "condition": "Cloudy"},
        "ankara":   {"temperature_c": 15, "condition": "Sunny"},
        "izmir":    {"temperature_c": 22, "condition": "Windy"},
    }
    data = mock.get(location.lower(), {"temperature_c": 20, "condition": "Partly cloudy"})
    return {"tool": "weather_tool", "location": location, "result": data}


def math_tool(expression: str) -> Dict[str, Any]:
    import math, statistics
    safe_builtins = {
        "abs": abs, "round": round, "sum": sum, "min": min, "max": max,
        "math": math, "statistics": statistics,
    }
    try:
        result = eval(expression, {"__builtins__": {}}, safe_builtins)
        return {"tool": "math_tool", "expression": expression, "result": result}
    except Exception as e:
        return {"tool": "math_tool", "error": str(e)}


def web_search_tool(query: str) -> Dict[str, Any]:
    return {
        "tool": "web_search_tool",
        "query": query,
        "results": [
            f"Mock result 1 for '{query}'",
            f"Mock result 2 for '{query}'",
            f"Mock result 3 for '{query}'",
        ]
    }


def currency_tool(amount: float, from_currency: str, to_currency: str) -> Dict[str, Any]:
    rates = {
        ("USD", "TRY"): 38.5,  ("EUR", "TRY"): 42.0,
        ("BTC", "USD"): 90000, ("TRY", "USD"): 1 / 38.5,
        ("USD", "EUR"): 0.92,  ("EUR", "USD"): 1 / 0.92,
    }
    key = (from_currency.upper(), to_currency.upper())
    rate = rates.get(key)
    if rate is None:
        return {"tool": "currency_tool", "error": f"Unsupported pair: {key}"}
    return {
        "tool": "currency_tool",
        "from": f"{amount} {from_currency.upper()}",
        "to": f"{round(amount * rate, 4)} {to_currency.upper()}",
        "rate": rate,
    }


_EVENTS: List[Dict] = []

def calendar_tool(action: str, title: str = "", date: str = "", time: str = "") -> Dict[str, Any]:
    if action == "list":
        return {"tool": "calendar_tool", "events": _EVENTS}
    if action == "create":
        event = {"title": title, "date": date, "time": time}
        _EVENTS.append(event)
        return {"tool": "calendar_tool", "message": "Event created.", "event": event}
    return {"tool": "calendar_tool", "error": "Unknown action."}


def database_tool(query: str) -> Dict[str, Any]:
    rows = [
        {"id": 1, "name": "Ayşe",   "interest": "Python"},
        {"id": 2, "name": "Mehmet", "interest": "Data Science"},
        {"id": 3, "name": "Zeynep", "interest": "Machine Learning"},
    ]
    return {"tool": "database_tool", "query": query, "rows": rows}


def document_reader_tool(url: str) -> Dict[str, Any]:
    return {
        "tool": "document_reader_tool",
        "url": url,
        "content": f"[Mock] Content extracted from: {url}",
    }


def translation_tool(text: str, target_language: str):
    return {
        "tool": "translation_tool",
        "original": text,
        "target_language": target_language,
        "translated": f"[Mock Translation] {text} → {target_language}"
    }


def email_tool(to: str, subject: str, body: str) -> Dict[str, Any]:
    return {
        "tool": "email_tool",
        "status": "sent (simulation)",
        "to": to, "subject": subject, "body": body,
    }


def timer_tool(minutes: int, note: str) -> Dict[str, Any]:
    trigger = (datetime.now() + timedelta(minutes=minutes)).strftime("%H:%M:%S")
    return {
        "tool": "timer_tool",
        "status": "scheduled",
        "note": note,
        "trigger_at": trigger,
    }


# ── Registry Kayıtları ─────────────────────────────────────────────────────────

def get_all_tools() -> List[RegisteredTool]:
    return [
        RegisteredTool(
            metadata=ToolMetadata(
                name="weather_tool",
                description="Gets the current weather for a given city or location.",
                tags=["weather", "temperature", "forecast", "rain", "location", "hava", "sıcaklık"],
                input_schema={
                    "type": "object",
                    "properties": {"location": {"type": "string", "description": "City name"}},
                    "required": ["location"]
                },
                examples=["What is the weather in Istanbul?", "Is it raining in Ankara?", "İzmir hava durumu"]
            ),
            handler=weather_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="math_tool",
                description="Executes mathematical expressions and numeric calculations.",
                tags=["math", "calculation", "python", "equation", "arithmetic", "hesap"],
                input_schema={
                    "type": "object",
                    "properties": {"expression": {"type": "string", "description": "Python math expression"}},
                    "required": ["expression"]
                },
                examples=["Calculate 25 * 17", "Solve (5+3)*8", "100 + 250 * 3 hesapla","2+2 kaç eder?","matematik işlemi yap","bir sayının 3 katı","toplama işlemi yap","çıkarma işlemi yap","bölme işlemi yap","çarpma işlemi yap"]
            ),
            handler=math_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="web_search_tool",
                description="Searches the web for recent or general information.",
                tags=["web", "search", "internet", "news", "lookup", "ara"],
                input_schema={
                    "type": "object",
                    "properties": {"query": {"type": "string", "description": "Search query"}},
                    "required": ["query"]
                },
                examples=["Search latest AI news", "Find information about Paris"]
            ),
            handler=web_search_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="currency_tool",
                description="Converts between currencies and crypto using current exchange rates.",
                tags=["currency", "exchange", "forex", "crypto", "usd", "try", "eur", "btc", "döviz"],
                input_schema={
                    "type": "object",
                    "properties": {
                        "amount":        {"type": "number", "description": "Amount to convert"},
                        "from_currency": {"type": "string", "description": "Source currency, e.g. USD"},
                        "to_currency":   {"type": "string", "description": "Target currency, e.g. TRY"},
                    },
                    "required": ["amount", "from_currency", "to_currency"]
                },
                examples=["Convert 100 USD to TRY", "How much is 2 BTC in USD?", "500 EUR kaç TL"]
            ),
            handler=currency_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="calendar_tool",
                description="Create, update, or check calendar events, meetings, appointments, and reminders.",
                tags=["calendar", "meeting", "schedule", "event", "appointment","takvim","etkinlik", "toplantı", "randevu", "hatırlatma", "oluştur"],
                input_schema={
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["list", "create"]},
                        "title":  {"type": "string"},
                        "date":   {"type": "string"},
                        "time":   {"type": "string"},
                    },
                    "required": ["action"]
                },
                examples=["Create a meeting tomorrow at 3 PM", "List my calendar events","Schedule an appointment for Friday","Takvime etkinlik ekle","Bir randevu oluştur"]
            ),
            handler=calendar_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="database_tool",
                description="Runs queries against customer and product database records.",
                tags=["database", "sql", "customer", "query", "records", "veritabanı", "müşteri"],
                input_schema={
                    "type": "object",
                    "properties": {"query": {"type": "string", "description": "Natural language query"}},
                    "required": ["query"]
                },
                examples=["Show all customers", "List users interested in Python"]
            ),
            handler=database_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="document_reader_tool",
                description="Reads and extracts content from a PDF or TXT document at a given URL.",
                tags=["document", "pdf", "txt", "reader", "file", "url", "belge"],
                input_schema={
                    "type": "object",
                    "properties": {"url": {"type": "string", "description": "Document URL"}},
                    "required": ["url"]
                },
                examples=["Read this PDF: https://example.com/report.pdf", "Extract content from document URL"]
            ),
            handler=document_reader_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="translation_tool",
                description="Translates text into a specified target language.",
                tags=["translation", "translate", "language", "english", "turkish", "french", "çeviri"],
                input_schema={
                    "type": "object",
                    "properties": {
                        "text":            {"type": "string", "description": "Text to translate"},
                        "target_language": {"type": "string", "description": "Target language name"},
                    },
                    "required": ["text", "target_language"]
                },
                examples=["Translate 'hello' to Turkish", "Convert this sentence to French","Bunu İngilizceye çevir","Translate this to English","Türkçeye çevir","çeviri yap"]
            ),
            handler=translation_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="email_tool",
                description="Sends an email to a specified address (simulation).",
                tags=["email", "mail", "send", "message", "notification", "eposta", "gönder"],
                input_schema={
                    "type": "object",
                    "properties": {
                        "to":      {"type": "string", "description": "Recipient email"},
                        "subject": {"type": "string", "description": "Email subject"},
                        "body":    {"type": "string", "description": "Email body"},
                    },
                    "required": ["to", "subject", "body"]
                },
                examples=["Send an email to ahmet@example.com", "Mail meeting notes to team"]
            ),
            handler=email_tool
        ),
        RegisteredTool(
            metadata=ToolMetadata(
                name="timer_tool",
                description="Creates a reminder or timer that triggers after a specified number of minutes.",
                tags=["timer", "alarm", "reminder", "schedule", "minutes", "hatırlatıcı", "dakika"],
                input_schema={
                    "type": "object",
                    "properties": {
                        "minutes": {"type": "integer", "description": "Minutes from now"},
                        "note":    {"type": "string",  "description": "Reminder message"},
                    },
                    "required": ["minutes", "note"]
                },
                examples=["Remind me in 10 minutes", "Set a 30-minute timer for the oven", "15 dakikalık bir zamanlayıcı başlat","Hatırlatıcı kur","Zamanlayıcı oluştur"]
            ),
            handler=timer_tool
        ),
    ]
