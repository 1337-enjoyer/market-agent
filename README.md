# Market Agent

Telegram-бот для автоматизации добавления товаров на маркетплейс: принимает
**текст, текстовый файл, PDF или ссылку на Google Drive**, извлекает товары
через LLM, догенерирует описания/метаданные, находит аномалии, уточняет у
пользователя спорные моменты и сохраняет результат **по категориям** на сервере.

Архитектура «агенты + скиллы» описана в [`docs/DESIGN.md`](docs/DESIGN.md).

---

## Возможности

- 📥 Вход: текст сообщения, `.txt/.csv/.md`, PDF (файл до 20 МБ или ссылка Google Drive).
- 🖼 PDF → JPG → GPT-4o (vision): распознавание товаров на страницах каталога.
- 🌐 Поддержка каталогов на китайском (перевод названий и описаний на русский).
- 🧠 Догенерация названий, описаний и (по запросу) характеристик.
- ⚠️ Детектор аномалий:
  - отсутствие цены — всегда уточняется у пользователя (цена не додумывается);
  - несколько вариантов на одну карточку (`parent_model`);
  - несколько товаров на одну карточку;
  - отсутствие названия/описания;
  - отсутствие метаданных (`MISSING_METADATA`) — можно сгенерировать или оставить пустыми.
- 📂 Категоризация товаров и группировка результата по категориям.
- 💾 Сохранение в SQLite + JSON-файлы на сервере, синхронизация БД после уточнений.
- 📥 Доступ к своим результатам через кнопку «Мои результаты».

---

## Стек

- Python 3.11+
- aiogram 3.x (Telegram Bot API, polling)
- OpenAI SDK → ProxyAPI (`gpt-4o`, `gpt-4o-mini`)
- PyMuPDF (PDF → JPG)
- aiosqlite (SQLite, async)
- gdown (скачивание с Google Drive)
- python-dotenv

---

## Структура проекта

```text
market-agent/
├── app/
│   ├── config.py                 # конфигурация из .env
│   ├── states.py                 # FSM-состояния
│   ├── agents/                   # агенты пайплайна
│   │   ├── base.py               # PipelineContext + контракт Agent
│   │   ├── extraction_agent.py   # вход -> items
│   │   ├── enrichment_agent.py   # догенерация описаний
│   │   ├── anomaly_agent.py      # разметка аномалий
│   │   ├── clarification_agent.py# очередь уточнений
│   │   ├── storage_agent.py      # категоризация + сохранение
│   │   └── pipeline.py           # оркестратор prepare/finalize
│   ├── skills/                   # переиспользуемые скиллы (реестр)
│   │   ├── registry.py
│   │   ├── extraction.py
│   │   ├── enrichment.py
│   │   ├── anomaly_detection.py
│   │   ├── categorization.py
│   │   ├── clarification.py
│   │   └── persistence.py
│   ├── db/database.py            # SQLite: init/save/replace/queries
│   ├── handlers/
│   │   ├── start.py              # /start, меню, fallback
│   │   └── pdf.py                # приём входа, уточнения, выгрузка
│   ├── keyboards/main.py         # клавиатуры
│   └── services/                 # низкоуровневые реализации
│       ├── downloader.py
│       ├── pdf_parser.py
│       ├── text_parser.py
│       ├── anomaly.py
│       └── enricher.py
├── docs/DESIGN.md                # дизайн агентов/скиллов и политики аномалий
├── storage/                      # (не в гите)
│   ├── raw/                      # временные файлы (удаляются)
│   ├── pages/                    # временные JPG (удаляются)
│   ├── processed/{job_id}/       # итоговые JSON по категориям
│   └── market.db                 # SQLite
├── .env.example
├── requirements.txt
└── run.py
```

---

## Установка

```bash
git clone <repo_url>
cd market-agent
python -m venv venv
source venv/Scripts/activate      # Windows (Git Bash)
# source venv/bin/activate        # Linux/macOS
pip install -r requirements.txt
```

Создай `.env` по образцу [`.env.example`](.env.example):

```
BOT_TOKEN=токен_от_BotFather
PROXYAPI_KEY=sk-ключ_от_ProxyAPI
API_BASE_URL=https://api.proxyapi.ru/openai/v1
```

Запуск:

```bash
python run.py
```

При старте создаётся `storage/market.db` и таблица `products`.

---

## Как пользоваться

1. `/start` → **📄 Загрузить** или **📂 Мои результаты**.
2. Пришли PDF, текстовый файл, ссылку Google Drive или текст с товарами.
3. Бот извлекает товары, догенерирует описания, размечает аномалии.
4. По аномалиям задаются уточнения (цена, название, варианты, мультитовар, метаданные).
5. После ответов результат сохраняется по категориям в `storage/processed/{job_id}/`
   и синхронизируется в SQLite.

---

## Формат результата

`storage/processed/{job_id}/{category}.json` — массив товаров одной категории:

```json
[
  {
    "model": "T08",
    "title_original": "节能水箱",
    "title_ru": "Энергосберегающий бачок",
    "description_ru": "Скрытый бачок для унитаза, подходит для полых стен.",
    "price_cny": 1160,
    "category": "сантехника",
    "product_type": "бачки",
    "variant": "单水箱",
    "parent_model": "T08",
    "attributes": {"тип": "скрытый", "монтаж": "в стену"},
    "anomalies": []
  }
]
```

В SQLite (`storage/market.db`, таблица `products`) — одна строка на товар;
варианты одной карточки связываются через `parent_id`.

---

## Транспорт и альтернативы

Базовый транспорт — личный чат с Telegram-ботом. Бизнес-логика отделена от
транспорта (см. `app/agents`), поэтому добавление канала/группы/HTTP — это
новый адаптер ввода-вывода без изменения пайплайна. Подробнее — в
[`docs/DESIGN.md`](docs/DESIGN.md).
