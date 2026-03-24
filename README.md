# Dynamic Tool Selection Agent — Hybrid Architecture

## Temel Fikir

Bu prototip iki farklı yaklaşımın güçlü yanlarını birleştirir:

| Aşama | Yöntem | Neden? |
|-------|--------|--------|
| Araç bulma | TF-IDF + hybrid retrieval | API gerektirmez, hızlı, deterministik |
| Parametre çıkarma | GPT function calling | Regex yok, esnek, dil bağımsız |

### Neden bu ayrım önemli?

Naif çözümler iki uca düşer:
- **Sadece TF-IDF**: 
- Tool bulunur ama parametre çıkarma zayıf
- `"Bursa'nın havası"` → şehir adı regex ile çıkarılmaya çalışılır
- Kırılgan sistem
- **Sadece GPT**:
- Parametre çıkarma çok iyi
- Ama tüm tool şemaları prompt'a eklenir
- Token maliyeti artar
- Model odak kaybeder


Bu mimari her adımda doğru aracı kullanır.

- Tool seçimi → deterministic retrieval
- Parametre çıkarma → LLM
---

# 🧠 Zero-Knowledge Agent Design

Main Agent başlangıçta sistemde hangi araçların olduğunu bilmez.

- Tool şemaları system prompt’a gömülmez
- Her istekte sadece Tool Search tarafından seçilen araçlar GPT’ye verilir

### Avantajlar

- Prompt şişmesi yok
- Yanlış tool çağrısı azalır
- Sistem ölçeklenebilir

## Mimari


```
Kullanıcı
   │
   ▼
Main Agent
   │
   ├─► Aşama 1: Tool Search (TF-IDF, API'siz)
   │       │  ① Tag / metadata scoring
   │       │  ② TF-IDF cosine similarity
   │       │  ③ Domain keyword rerank boost
   │       │  ④ Confidence threshold
   │       └─► 1-3 araç adayı seçilir
   │
   └─► Aşama 2: GPT (sadece seçilen araçların şeması verilir)
           │  Function calling ile parametreler çıkarılır
           │  Araç çalıştırılır
           └─► Kullanıcıya yanıt
```

---

## False Positive Önleme

Sadece semantic search yeterli değildir.

Bu sistem çok katmanlı filtreleme uygular:

| Katman | Yöntem |
|--------|--------|
| Tag scoring | Sorgu token'ları araç tag'leriyle eşleşiyor mu? |
| TF-IDF cosine | İsim + açıklama + örnekler üzerinden benzerlik |
| Rerank boost | Domain keyword haritası (her araç için özel tetikleyici kelimeler) |
| Threshold | Eşik altı skorlar elenir, yanlış araç zorla çağrılmaz |

---

# 🧩 Hybrid Retrieval Geliştirmesi

TF-IDF tek başına yeterli değildir.

Bu nedenle bazı güçlü intent’ler için **rule-based boost** uygulanır:

- Matematik işlemleri → `math_tool`
- Çeviri → `translation_tool`
- Zamanlayıcı → `timer_tool`
- E-posta → `email_tool`

### Sonuç:
- False negative azalır
- Kritik tool’lar kaçmaz

---

# 🧩 Hybrid Retrieval Geliştirmesi

TF-IDF tek başına yeterli değildir.

Bu nedenle bazı güçlü intent’ler için **rule-based boost** uygulanır:

- Matematik işlemleri → `math_tool`
- Çeviri → `translation_tool`
- Zamanlayıcı → `timer_tool`
- E-posta → `email_tool`

### Sonuç:
- False negative azalır
- Kritik tool’lar kaçmaz

---

## Genişletilebilirlik

Yeni araç eklemek için **sadece** `app/tools.py` dosyasına ekle:

```python
def my_new_tool(param: str) -> dict:
    return {"result": f"done: {param}"}

# get_all_tools() listesine ekle:
RegisteredTool(
    metadata=ToolMetadata(
        name="my_new_tool",
        description="Does something useful.",
        tags=["tag1", "tag2"],
        input_schema={
            "type": "object",
            "properties": {"param": {"type": "string"}},
            "required": ["param"]
        },
        examples=["Do something with X"]
    ),
    handler=my_new_tool
)
```

**Başka hiçbir dosyaya dokunma gerekmez.** Tool Search indexi otomatik yenilenir.

---

## Kurulum

```bash
python -m venv hybrid
source hybrid/bin/activate      
pip install -r requirements.txt

# .env dosyası oluştur:
echo "OPENAI_API_KEY=sk-..." > .env

# Çalıştır:
python run_demo.py                        # 11 örnek senaryo
python run_demo.py --interactive          # serbest sorgu
python run_demo.py --task "500 USD TL"   # tek görev
```

---

## Dosya Yapısı

```
hybrid-tool-agent/
├── run_demo.py          # Giriş noktası
├── requirements.txt
├── .env                 # OPENAI_API_KEY buraya
└── app/
    ├── schemas.py       # Pydantic veri modelleri
    ├── registry.py      # Araç kayıt sistemi
    ├── tools.py         # 10 mock araç (buraya ekle, başka yere dokunma)
    ├── tool_search.py   # TF-IDF hybrid retrieval motoru
    └── agent.py         # Ana agent (2 aşamalı hibrit)
```

---

## Örnek Çıktılar

### Başarılı — Hava Durumu

```
Görev: Bursa'da bugün hava nasıl?

Aşama 1: Araç aranıyor (TF-IDF, API'siz)...
  weather_tool   lexical=0.65  semantic=0.41  rerank=0.50  final=0.60  ✓

Aşama 2: GPT'ye 1 araç şeması gönderiliyor...
  → Araç: weather_tool  args={"location": "Bursa"}
  ← {"temperature_c": 20, "condition": "Partly cloudy"}

Bursa'da bugün hava parçalı bulutlu, sıcaklık yaklaşık 20°C.
```

### Başarısız — Araç Yok

```
Görev: Startup'ım için bir logo tasarla.

Aşama 1: Araç aranıyor (TF-IDF, API'siz)...
  Hiç aday bulunamadı (threshold altında).

Bu görev için sistemde uygun bir araç bulunamadı.
```

---

## Teknik Notlar

- **Retrieval**: `scikit-learn` TF-IDF + cosine similarity — offline, deterministik
- **Parametre çıkarma**: `gpt-4o` function calling — genel, dil bağımsız
- **Araçlar**: Mock implementasyonlar, gerçek API bağlantısı yok
- **Yeni araç**: Sadece `app/tools.py` → `get_all_tools()` listesine ekle

> **Production notu:** Retrieval adımı ilerleyen süreçte embedding tabanlı semantic search (ChromaDB, Pinecone) veya cross-encoder reranker ile yükseltilebilir. Mevcut TF-IDF motoru bilerek sade tutulmuştur — açıklanabilir, test edilebilir ve API bağımlılığı yoktur.
