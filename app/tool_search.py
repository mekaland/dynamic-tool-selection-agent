"""
Tool Search — Hybrid Retrieval Engine
──────────────────────────────────────
GPT'nin TF-IDF tabanlı hybrid retrieval motoru.
Hiç API key gerektirmez, tamamen lokalde çalışır.

4 katman:
  1. Tag / metadata scoring
  2. TF-IDF + cosine similarity (semantic benzeri)
  3. Domain keyword rerank boost
  4. Confidence threshold — düşük skorlu araçlar elenir
"""

import re
from typing import Any, Dict, List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.registry import ToolRegistry

CONFIDENCE_THRESHOLD = 0.20

W_LEXICAL  = 0.35
W_SEMANTIC = 0.50
W_RERANK   = 0.15

DOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "weather_tool":         ["weather", "rain", "temperature", "forecast", "hava", "sıcaklık", "yağmur"],
    "math_tool":            ["calculate", "solve", "math", "hesapla", "kaç", "toplam", "çarp", "böl", "işlem", "hesap", "toplama", "çıkarma", "çarpma", "bölme", "topla", "çıkar"],
    "web_search_tool":      ["search", "internet", "web", "latest", "news", "ara", "bul", "güncel"],
    "currency_tool":        ["usd", "euro", "eur", "try", "btc", "eth", "convert", "kaç tl", "döviz", "kripto", "kur", "currency", "exchange", "forex", "crypto", "turk lirası", "dolar"],
    "calendar_tool":        ["meeting", "calendar", "event", "schedule", "toplantı", "takvim", "randevu", "oluştur", "saat", "etkinlik"],
    "database_tool":        ["sql", "database", "customer", "müşteri", "veritabanı", "kayıt", "tablo"],
    "document_reader_tool": ["pdf", "txt", "document", "read", "belge", "doküman", "dosya", "url"],
    "translation_tool":     ["translate", "translation", "çevir", "çeviri", "language", "dil", "ingilizce", "english", "turkce", "türkçe", "almanca", "fransızca", "ispanyolca"],
    "email_tool":           ["email", "mail", "send", "eposta", "e-posta", "gönder", "mesaj"],
    "timer_tool":           ["timer", "alarm", "remind", "hatırlat", "dakika", "minute", "minutes", "süre", "başlat", "durdur", "zamanlayıcı", "alarm", "hatırlatıcı"],
}


class ToolSearchService:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry
        self.vectorizer = TfidfVectorizer()   # english stopwords kaldırıldı
        self._build_index()

    def _normalize_text(self, text: str) -> str:
        text = text.lower()

        replacements = {
            "türk lirası": "try",
            "turk lirası": "try",
            "tl": "try",
            "euro": "eur",
            "dolar": "usd",

            # Türkçe ek / varyasyon normalize
            "toplamının": "toplam",
            "toplami": "toplam",
            "toplamı": "toplam",
            "katı": "çarp",
            "katı kaç": "çarp kaç",
            "ingilizceye": "ingilizce",
            "ingilizceye çevir": "ingilizce çevir",
            "türkçeye": "türkçe",
            "turkceye": "turkce",
            "dakikalık": "dakika",
            "dakikalik": "dakika",
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text

    def _build_index(self) -> None:
        self.tools = self.registry.list_tools()
        documents = []

        for tool in self.tools:
            m = tool.metadata
            text = " ".join([
                m.name.replace("_", " "),
                m.description,
                " ".join(m.tags),
                " ".join(m.examples),
            ])
            documents.append(self._normalize_text(text))

        self.doc_vectors = self.vectorizer.fit_transform(documents)

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_lower = self._normalize_text(query)
        query_vector = self.vectorizer.transform([query_lower])
        semantic_scores = cosine_similarity(query_vector, self.doc_vectors)[0]

        ranked = []
        for idx, tool in enumerate(self.tools):
            lexical = self._lexical_score(query_lower, tool.metadata)
            semantic = float(semantic_scores[idx])
            rerank = self._rerank_boost(query_lower, tool.metadata.name)

            final = W_LEXICAL * lexical + W_SEMANTIC * semantic + W_RERANK * rerank

            ranked.append({
                "tool_name": tool.metadata.name,
                "description": tool.metadata.description,
                "input_schema": tool.metadata.input_schema,
                "tags": tool.metadata.tags,
                "lexical_score": round(lexical, 4),
                "semantic_score": round(semantic, 4),
                "rerank_boost": round(rerank, 4),
                "final_score": round(final, 4),
            })

        ranked.sort(key=lambda x: x["final_score"], reverse=True)
        above_threshold = [r for r in ranked if r["final_score"] >= CONFIDENCE_THRESHOLD]
        return above_threshold[:top_k]

    def _lexical_score(self, query: str, metadata) -> float:
        score = 0.0
        tokens = set(re.findall(r"\w+", query))

        for tag in metadata.tags:
            tag_norm = self._normalize_text(tag)
            if tag_norm in tokens or tag_norm in query:
                score += 0.25

        tool_words = set(self._normalize_text(metadata.name).replace("_", " ").split())
        if tool_words & tokens:
            score += 0.4

        desc_tokens = set(re.findall(r"\w+", self._normalize_text(metadata.description)))
        overlap = len(tokens & desc_tokens)
        score += min(overlap * 0.05, 0.3)

        return min(score, 1.0)

    def _rerank_boost(self, query: str, tool_name: str) -> float:
        keywords = DOMAIN_KEYWORDS.get(tool_name, [])
        matches = 0

        for kw in keywords:
            kw_norm = self._normalize_text(kw)
            if kw_norm in query:
                matches += 1

        # hard boosts
        if tool_name == "math_tool" and any(x in query for x in ["toplam", "çarp", "böl", "hesap", "işlem"]):
            matches += 2

        if tool_name == "translation_tool" and any(x in query for x in ["çevir", "ingilizce", "türkçe", "turkce"]):
            matches += 2

        if tool_name == "timer_tool" and any(x in query for x in ["zamanlayıcı", "dakika", "timer", "hatırlat"]):
            matches += 2

        if tool_name == "email_tool" and any(x in query for x in ["e-posta", "eposta", "mail", "gönder"]):
            matches += 2

        return min(matches * 0.20, 1.0)
