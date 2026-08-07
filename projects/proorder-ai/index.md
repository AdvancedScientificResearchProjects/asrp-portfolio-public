# ProOrder.ai — taking order-entry accuracy from ~70% to 90–100%: AI order entry into Business Central / ProOrder.ai — точность ввода заказов с ~70% до 90–100%: ИИ-ввод заказов в Business Central

**Delivered by:** ASRP · **For:** Osnova GmbH · **Role:** #1 contributor during the productionization window — extraction and matching accuracy, item-resolution engine, production rollout · **Engagement type:** Product · **Domain:** Order-entry automation for Microsoft Dynamics 365 Business Central
**Реализовано:** ASRP · **Для:** Osnova GmbH · **Роль:** контрибьютор №1 в окне продуктивизации — точность извлечения и сопоставления, движок разрешения артикулов, вывод в продакшн · **Тип сотрудничества:** Продукт · **Домен:** Автоматизация ввода заказов в Microsoft Dynamics 365 Business Central

## Quick Navigation / Быстрая навигация

**EN:**

| Section | Description |
| --- | --- |
| [1. Executive summary](#1-executive-summary--краткое-резюме) | What this agent is and what it does |
| [2. Positioning and the problem](#2-positioning-and-the-problem--позиционирование-и-проблема) | The task it removes |
| [3. What was built](#3-what-was-built--что-было-реализовано) | The delivered components |
| [4. Architecture](#4-architecture--архитектура) | The email → ERP order pipeline |
| [5. Engineering deep-dives](#5-engineering-deep-dives--инженерные-разборы) | Hard problems and solutions |
| [6. Technology stack](#6-technology-stack--технологический-стек) | What it's built on |
| [7. Data and interfaces](#7-data-and-interfaces--данные-и-интерфейсы) | The extraction schema and the Business Central API |
| [8. Reliability and operational safety](#8-reliability-and-operational-safety--надёжность-и-безопасность-эксплуатации) | EnvironmentPolicy, escalation, retries |
| [9. Metrics](#9-metrics--метрики) | Measured figures |
| [10. Known limitations](#10-known-limitations--известные-ограничения) | Boundaries of the current implementation |
| [11. Status and roadmap](#11-status-and-roadmap--статус-и-планы) | Current state |
| [12. What ASRP delivered](#12-what-asrp-delivered--что-реализовал-asrp) | Scope of responsibility |
| [13. See it and try it](#13-see-it-and-try-it--посмотреть-и-попробовать) | How it runs |

**RU:**

| Раздел | Описание |
| --- | --- |
| [Краткое резюме](#1-executive-summary--краткое-резюме) | Что это за агент и что он делает |
| [Позиционирование и проблема](#2-positioning-and-the-problem--позиционирование-и-проблема) | Какую задачу он снимает |
| [Что было реализовано](#3-what-was-built--что-было-реализовано) | Поставленные компоненты |
| [Архитектура](#4-architecture--архитектура) | Пайплайн письмо → заказ в ERP |
| [Инженерные разборы](#5-engineering-deep-dives--инженерные-разборы) | Сложные задачи и решения |
| [Технологический стек](#6-technology-stack--технологический-стек) | На чём построено |
| [Данные и интерфейсы](#7-data-and-interfaces--данные-и-интерфейсы) | Схема извлечения и API Business Central |
| [Надёжность и безопасность эксплуатации](#8-reliability-and-operational-safety--надёжность-и-безопасность-эксплуатации) | EnvironmentPolicy, эскалация, повторы |
| [Метрики](#9-metrics--метрики) | Измеренные показатели |
| [Известные ограничения](#10-known-limitations--известные-ограничения) | Границы текущей реализации |
| [Статус и планы](#11-status-and-roadmap--статус-и-планы) | Текущее состояние |
| [Что реализовал ASRP](#12-what-asrp-delivered--что-реализовал-asrp) | Объём ответственности |
| [Посмотреть и попробовать](#13-see-it-and-try-it--посмотреть-и-попробовать) | Как это запускается |

---

## 1. Executive summary / Краткое резюме

**EN:**

**ProOrder.ai is an agent that turns customers' PDF orders into verified sales orders in Microsoft Dynamics 365 Business Central without a single manual retype.** It sits on a shared order-intake mailbox, reads inbound emails and attachments (almost always a German-language PDF), extracts a structured order from them, matches the customer and every line item against the real ERP catalog, creates a sales order, attaches the source document to the order it created, and sends the responsible employee a German-language status email: what was created, what was created partially, and exactly which field or item number blocked the rest.

The difficulty here isn't "calling an LLM on a PDF." The difficulty is everything in between: order tables where a product line wraps across several visual rows; customer item numbers that don't match the manufacturer's internal item numbers; a Business Central catalog where the same customer reference can point to both an active and a blocked record at once — and the import API gives you no way to say which one you meant. The system's core principle: **the source of truth for what an order line actually is, is the ERP catalog — not the model.** Claude reads the customer's document; it never decides which ERP record is the real one.

ASRP led the productionization and accuracy-improvement window: diagnostics that uncovered the real causes of failures on live orders; a three-tier customer-matching cascade; a four-stage item-resolution pipeline; a root-cause investigation of "blocked" item records taken all the way into the Business Central API itself; and a safe-debugging mode against real customer data. The measured outcome: end-to-end accuracy — the share of orders processed correctly in full — went from roughly **70% to 90–100%**.

**RU:**

**ProOrder.ai — агент, который превращает PDF-заказы клиентов в проверенные заказы в Microsoft Dynamics 365 Business Central без единого ручного перепечатывания.** Он сидит на общем почтовом ящике заказов, читает входящие письма и вложения (почти всегда — немецкоязычный PDF), извлекает из них структурированный заказ, сопоставляет клиента и каждую товарную строку с реальным каталогом ERP, создаёт заказ на продажу, прикладывает исходный документ к созданному заказу и отправляет ответственному сотруднику статусное письмо на немецком: что создано, что создано частично и какое конкретно поле или артикул заблокировал остальное.

Сложность здесь не в том, чтобы «вызвать LLM на PDF». Сложность — во всём, что находится между: таблицы заказов, где строки товара переносятся через несколько визуальных строк; номера артикулов клиента, не совпадающие с внутренними номерами позиций производителя; каталог Business Central, где одна и та же клиентская ссылка может указывать одновременно на действующую и на заблокированную запись — а API импорта не даёт способа сказать, какую именно вы имели в виду. Ключевой принцип системы: **источник истины о том, что представляет собой строка заказа, — каталог ERP, а не модель.** Claude читает документ клиента; он никогда не решает, какая запись в ERP настоящая.

ASRP вела окно продуктивизации и повышения точности: диагностику, выявившую реальные причины сбоев на живых заказах; трёхуровневый каскад сопоставления клиента; четырёхступенчатое разрешение артикулов; разбор корневой причины «заблокированных» позиций в самом API Business Central; и режим безопасной отладки на реальных клиентских данных. Измеримый результат: сквозная точность — доля заказов, обработанных корректно целиком — выросла примерно с **70% до 90–100%**.

## 2. Positioning and the problem / Позиционирование и проблема

**EN:**

**Thesis.** Order entry is high-volume, low-margin clerical work that is nonetheless business-critical: a mistyped item number or quantity turns into a wrong shipment. ProOrder.ai is an unattended agent that removes this work entirely, while committing to **escalate to a human rather than guess** whenever the data doesn't line up.

**The world before.** A sales-support employee would open the email, read the PDF, manually look up every customer item number in Business Central, identify the customer's account, key in the order line by line, re-attach the document, and write the reply. Slow, repetitive, and error-prone.

**What turned out to be the real problem.** The naive "LLM extracts, we write to the ERP" approach worked right up until it hit reality: on repeated runs of **the exact same PDF**, the error didn't show up every time. That's the classic signature of LLM extraction without domain rules, and it set the methodology for the whole effort: since extraction is non-deterministic, a fix isn't validated by a single run but by running one document dozens or hundreds of times in a row.

**The task.** Read the order automatically, match the customer and every line against the real catalog, create the order only when the data validates, and — critically — **fail loudly and legibly** instead of silently creating a wrong order.

**RU:**

**Тезис.** Ввод заказов — высокообъёмная, низкомаржинальная канцелярская работа, которая при этом критична для бизнеса: ошибочно введённый номер артикула или количество превращается в неправильную отгрузку. ProOrder.ai — агент без присмотра, который снимает эту работу целиком, при этом обязуясь **эскалировать на человека, а не угадывать**, когда данные не сходятся.

**Мир до.** Сотрудник службы поддержки продаж открывал письмо, читал PDF, вручную искал каждый клиентский номер артикула в Business Central, определял счёт клиента, вбивал заказ построчно, заново прикладывал документ и писал ответ. Медленно, монотонно и подвержено ошибкам.

**Что оказалось настоящей проблемой.** Наивный подход «LLM извлекает — мы пишем в ERP» работал ровно до столкновения с реальностью: при повторных прогонах **одного и того же PDF** ошибка проявлялась не всегда. Это типичная сигнатура LLM-экстракции без доменных правил, и она задала методологию всей работы: раз извлечение недетерминировано, исправление проверяется не одним запуском, а прогоном одного документа десятки и сотни раз подряд.

**Задача.** Прочитать заказ автоматически, сопоставить клиента и каждую строку с реальным каталогом, создавать заказ только когда данные валидируются, и — критично — **явно и разборчиво сообщать о сбое** вместо тихого создания неверного заказа.

## 3. What was built / Что было реализовано

**EN:**

- **Unattended mail intake** — a scheduled cycle pulls new emails from the shared mailbox, deduplicates them, and filters out the platform's own domain, system notifications, and auto-replies. Each attachment is an independent order unit: one email with three PDFs can produce three orders and one combined reply.
- **Classification** — a cheap LLM filter screens out anything that isn't a *new order* before the expensive extraction step runs.
- **Extraction from the raw PDF** — the document goes to Claude directly as a base64 `document` block, with no pre-OCR, `temperature=0`, and a strict output JSON schema.
- **Normalization** — units of measure, item numbers, tax IDs, and dates are brought to canonical form before any catalog lookup happens.
- **Three-tier customer-resolution cascade** — VAT ID → postal code + country (fuzzy) → fuzzy name across the whole country.
- **Four-stage item resolution** — exact match → code variants → "smart LIKE" on the core identifier with scoring → fallback from a blocked record to an unblocked one.
- **Sales-order creation in Business Central** — with a duplicate check and targeted recovery from a blocked-item error.
- **Attaching the source document** to the created order as proof.
- **Closed-loop replies** — a combined German-language status email: created / partially created / failed, naming the field or item number that blocked each line.
- **`EnvironmentPolicy`** — a single environment flag that freezes all side effects; a mode for debugging against live production data with no write access.

**RU:**

- **Приём почты без присмотра** — планируемый цикл забирает новые письма из общего почтового ящика, дедуплицирует их, отфильтровывает собственный домен, служебные уведомления и автоответы. Каждое вложение — независимая единица заказа: одно письмо с тремя PDF может дать три заказа и один сводный ответ.
- **Классификация** — дешёвый LLM-фильтр отсекает всё, что не является *новым заказом*, до того как запускается дорогое извлечение.
- **Извлечение из сырого PDF** — документ уходит в Claude напрямую как base64-блок `document`, без предварительного OCR, с `temperature=0` и строгой JSON-схемой на выходе.
- **Нормализация** — единицы измерения, номера артикулов, налоговые идентификаторы и даты приводятся к каноническому виду до любого обращения к каталогу.
- **Трёхуровневый каскад разрешения клиента** — НДС → индекс + страна (fuzzy) → нечёткое имя по всей стране.
- **Четырёхступенчатое разрешение артикулов** — точное совпадение → вариации кода → «умный LIKE» по основному идентификатору со скорингом → fallback с заблокированной записи на неблокированную.
- **Создание заказа в Business Central** — с проверкой на дубликат и целенаправленным восстановлением при ошибке заблокированной позиции.
- **Прикрепление исходного документа** к созданному заказу как подтверждения.
- **Замкнутый цикл ответов** — сводное статусное письмо на немецком: создано / создано частично / не удалось, с указанием поля или артикула, который заблокировал каждую строку.
- **`EnvironmentPolicy`** — один флаг окружения, замораживающий все побочные эффекты; режим для отладки на боевых данных без права записи.

## 4. Architecture / Архитектура

**EN:**

The backbone is a single stateful pipeline: **email → PDF → classification → extraction → normalization and validation → customer resolution → item resolution → Business Central order → document attachment and reply.** Everything else is layers of defense wrapped around the two matching steps, where all the real complexity lives.

```mermaid
graph TD
    MAIL["Shared order-intake mailbox"] --> POLL["Polling scheduler<br/>dedup · sender filters"]
    POLL --> PDF["Attachment: PDF / DOCX / email body"]
    PDF --> CLS{"Is this a new order?<br/>(Claude classification)"}
    CLS -->|no| SKIP["Mark processed, skip"]
    CLS -->|yes| EXT["Extraction<br/>raw PDF → Claude → strict JSON<br/>temperature=0 · max_tokens=8192"]
    EXT --> NORM["Normalization<br/>units (QM→M2) · item numbers · dates · VAT"]
    NORM --> VAL{"Required-field<br/>validation"}
    VAL -->|failed| REPLY
    VAL -->|passed| CUST["Customer resolution<br/>1 VAT → 2 postcode+country (fuzzy ≥75)<br/>→ 3 name by country (fuzzy ≥70)"]
    CUST --> ITEM["Item resolution<br/>1 exact → 2 code variants<br/>→ 3 smart LIKE on core-id<br/>→ 4 blocked → unblocked"]
    ITEM --> POL{"EnvironmentPolicy"}
    POL -->|dev: read-only| OUT["DEV_VALIDATED<br/>result written to out/*.json,<br/>no ERP write performed"]
    POL -->|prod| BC["Create sales order<br/>Business Central (OData)"]
    BC -->|"Gesperrt" error| REC["Find unblocked counterpart<br/>by itemNo · retry exactly once"]
    REC --> BC
    BC --> ATT["Attach source document<br/>to the created order"]
    ATT --> REPLY["Combined German-language<br/>status reply"]
```

| Component | Responsibility |
| --- | --- |
| **Scheduler** | Fixed-interval mail-polling loop, deduplication, watermark, queue lifecycle |
| **Order orchestrator** | The full per-email / per-attachment pipeline; owns the customer- and item-resolution engines |
| **Extraction layer** | Classification and extraction via Claude; the prompt as the specification of domain rules |
| **Business Central client** | OAuth client-credentials, retries, typed calls to customers / itemReferences / salesOrders / order import / attachment upload |
| **`EnvironmentPolicy`** | The single point deciding whether side effects are allowed in the current environment |
| **Local queue** | Email status, retry counter, scheduler watermark |

**RU:**

Костяк — одна последовательность с состоянием: **письмо → PDF → классификация → извлечение → нормализация и валидация → разрешение клиента → разрешение артикулов → заказ в Business Central → прикрепление документа и ответ.** Всё остальное — это слои защиты вокруг двух шагов сопоставления, где и живёт вся реальная сложность.

```mermaid
graph TD
    MAIL["Общий почтовый ящик заказов"] --> POLL["Планировщик опроса<br/>дедупликация · фильтры отправителей"]
    POLL --> PDF["Вложение: PDF / DOCX / тело письма"]
    PDF --> CLS{"Это новый заказ?<br/>(классификация Claude)"}
    CLS -->|нет| SKIP["Пометить обработанным, пропустить"]
    CLS -->|да| EXT["Извлечение<br/>сырой PDF → Claude → строгий JSON<br/>temperature=0 · max_tokens=8192"]
    EXT --> NORM["Нормализация<br/>единицы (QM→M2) · артикулы · даты · НДС"]
    NORM --> VAL{"Валидация<br/>обязательных полей"}
    VAL -->|не прошло| REPLY
    VAL -->|прошло| CUST["Разрешение клиента<br/>1 НДС → 2 индекс+страна (fuzzy ≥75)<br/>→ 3 имя по стране (fuzzy ≥70)"]
    CUST --> ITEM["Разрешение артикулов<br/>1 точное → 2 вариации кода<br/>→ 3 smart LIKE по core-id<br/>→ 4 blocked → unblocked"]
    ITEM --> POL{"EnvironmentPolicy"}
    POL -->|dev: read-only| OUT["DEV_VALIDATED<br/>результат в out/*.json,<br/>запись в ERP не выполняется"]
    POL -->|prod| BC["Создание заказа на продажу<br/>Business Central (OData)"]
    BC -->|ошибка «Gesperrt»| REC["Найти неблокированный аналог<br/>по itemNo · повтор ровно один раз"]
    REC --> BC
    BC --> ATT["Прикрепить исходный документ<br/>к созданному заказу"]
    ATT --> REPLY["Сводный статусный ответ<br/>на немецком"]
```

| Компонент | Зона ответственности |
| --- | --- |
| **Планировщик** | Цикл опроса почты с фиксированным интервалом, дедупликация, watermark, жизненный цикл очереди |
| **Оркестратор заказов** | Весь конвейер на письмо / на вложение; владеет движками разрешения клиента и артикулов |
| **Слой извлечения** | Классификация и извлечение через Claude; промпт как спецификация доменных правил |
| **Клиент Business Central** | OAuth client-credentials, повторы, типизированные вызовы к customers / itemReferences / salesOrders / импорту заказов / загрузке вложений |
| **`EnvironmentPolicy`** | Единая точка, определяющая, разрешены ли побочные эффекты в текущем окружении |
| **Локальная очередь** | Статус письма, счётчик повторов, watermark планировщика |

## 5. Engineering deep-dives / Инженерные разборы

### 5.1 Raw PDF into the model instead of pre-OCR / Сырой PDF в модель вместо предварительного OCR

**EN:**

**The problem.** Orders are laid out for humans, not parsers: a product description wraps across several visual lines, quantity/price/unit sit in columns physically offset from the description they belong to, numbers use German formatting (`50.000,00` is fifty thousand), and different customers use completely different conventions.

**The key idea.** Converting the PDF to text ahead of time (OCR or text-layer extraction) **flattens the table's geometry** — exactly the structure the rules for stitching wrapped lines and matching quantity to item depend on. Everything you do afterward with regexes is an attempt to reconstruct information you yourself already threw away.

**The mechanism.** The PDF is base64-encoded and passed to Claude (`claude-sonnet-4-5`) directly as a `document`-type content block, with `temperature=0` and `max_tokens=8192`. Text extraction (PyMuPDF) is kept only as a branch for DOCX/DOC and the email body. The decision was confirmed cross-project — the same conclusion was independently reproduced on an adjacent product.

**Why not per-sender templates?** A template per customer survives neither layout drift nor the arrival of a new customer. A vision-capable model generalizes across formats, and deterministic guarantees are restored **further downstream** — through validation and catalog matching, not through blind trust in extraction.

**RU:**

**Проблема.** Заказы свёрстаны для людей, а не для парсеров: описание товара переносится на несколько визуальных строк, количество/цена/единица стоят в колонках, физически смещённых от описания, к которому относятся, числа в немецком формате (`50.000,00` — это пятьдесят тысяч), а разные клиенты используют совершенно разные соглашения.

**Ключевая идея.** Предварительное преобразование PDF в текст (OCR или извлечение текстового слоя) **уплощает геометрию таблицы** — ровно ту структуру, от которой зависят правила связывания перенесённых строк и сопоставления количества с позицией. Всё, что вы после этого делаете регулярками, — попытка восстановить информацию, которую вы сами же и выбросили.

**Механизм.** PDF кодируется в base64 и передаётся в Claude (`claude-sonnet-4-5`) напрямую как content-блок типа `document`, с `temperature=0` и `max_tokens=8192`. Извлечение текста (PyMuPDF) оставлено только как ветка для DOCX/DOC и тела письма. Решение подтвердилось кросс-проектно — тот же вывод независимо воспроизвёлся на соседнем продукте.

**Почему не шаблоны на каждого отправителя?** Шаблон-на-клиента не переживает ни дрейф вёрстки, ни появление нового клиента. Модель со зрением обобщается по форматам, а детерминированные гарантии восстанавливаются **ниже по потоку** — валидацией и сопоставлением с каталогом, а не слепым доверием к извлечению.

### 5.2 A three-tier customer-matching cascade (and how a false positive was killed) / Трёхуровневый каскад сопоставления клиента (и как убили ложное срабатывание)

**EN:**

**The problem.** Order addresses are inconsistent and often carry the *shipping* postcode rather than the billing one; VAT numbers are sometimes garbled or missing; company names carry legal-form suffixes. A mismatched customer is nearly as dangerous as a wrong item number: the order goes onto someone else's account.

**The mechanism.** A cascade with graceful degradation:

1. **By VAT number** — the strongest signal, checked first.
2. **By postcode + country** — a single match is taken directly; multiple matches are resolved first by exact name, then by fuzzy name (`fuzz.ratio`, threshold **≥ 75**).
3. **By name within the country** — exact, then fuzzy (threshold **≥ 70**), otherwise a clean miss and escalation.

**Three non-obvious details, each of which cost debugging time:**

- **Fall-through, not `None`.** If tier 2 finds candidates but none clears the threshold, the cascade **falls through to tier 3** instead of returning "customer not found." An earlier version broke the chain at the first failed tier and lost customers that tier 3 would have found.
- **`fuzz.ratio`, not `token_sort_ratio`.** Word order in these company names is meaningful; token sorting blurs exactly the information that distinguishes similar legal entities.
- **Stripping legal suffixes before comparison.** A representative case from the logs (names anonymized): "Musterwerke GmbH" against "Wemus GmbH" scored ~72 — almost entirely from the shared "GmbH." After stripping the suffix, the score drops to ~53 and the false match disappears. The threshold alone didn't catch this error: the shared suffix systematically inflated the score for every pair at once.

**Why two different thresholds?** A postcode match already contributes its own signal, so within that group the bar is set higher (75) than for a bare name match across the whole country (70). And a match below the threshold returns **no customer**, not a plausible-but-wrong one: a false-positive customer is worse than an explicit escalation.

A simplified illustration of the cascade's shape (**pseudocode, not verbatim source**):

```python
# Illustration of the logic, not a source excerpt.
def resolve_customer(extracted, bc):
    if extracted.vat_id:                                  # 1. VAT
        if hit := bc.customers(vatRegistrationNo=extracted.vat_id):
            return hit

    bucket = bc.customers(postCode=extracted.zip,         # 2. postcode + country
                          country=extracted.country)
    if len(bucket) == 1:
        return bucket[0]
    if bucket:
        if hit := exact_name(bucket, extracted.name):
            return hit
        if hit := fuzzy_name(bucket, extracted.name, threshold=75):
            return hit
        # IMPORTANT: do not return None — fall through to tier 3

    country = bc.customers(country=extracted.country)     # 3. name by country
    return (exact_name(country, extracted.name)
            or fuzzy_name(country, extracted.name, threshold=70))

def fuzzy_name(candidates, name, threshold):
    # word order matters -> ratio, not token_sort_ratio
    # legal-form suffixes are stripped: otherwise a shared "GmbH"
    # alone scores ~72 for two unrelated companies
    target = strip_legal_suffix(name)
    best = max(candidates, key=lambda c: fuzz.ratio(target,
                                                    strip_legal_suffix(c.name)))
    return best if fuzz.ratio(...) >= threshold else None
```

**RU:**

**Проблема.** Адреса в заказах непоследовательны и часто несут индекс *доставки*, а не индекс выставления счёта; номера НДС бывают искажены или отсутствуют; названия компаний несут суффиксы организационно-правовой формы. Неверно сопоставленный клиент почти так же опасен, как неверный артикул: заказ уходит на чужой счёт.

**Механизм.** Каскад с постепенной деградацией:

1. **По номеру НДС** — самый сильный сигнал, проверяется первым.
2. **По индексу + стране** — единственное совпадение берётся напрямую; несколько совпадений разрешаются сначала точным именем, затем нечётким (`fuzz.ratio`, порог **≥ 75**).
3. **По имени в пределах страны** — точное, затем нечёткое (порог **≥ 70**), иначе — чистый отказ и эскалация.

**Три неочевидные детали, каждая из которых стоила отладки:**

- **Fall-through, а не `None`.** Если уровень 2 нашёл кандидатов, но ни один не добрал до порога, каскад **проваливается на уровень 3**, а не возвращает «клиент не найден». Ранняя версия обрывала цепочку на первом непрошедшем уровне и теряла клиентов, которых уровень 3 нашёл бы.
- **`fuzz.ratio`, а не `token_sort_ratio`.** Порядок слов в названиях этих компаний значим; сортировка токенов размывает именно ту информацию, которая отличает похожие юрлица.
- **Срезание юридических суффиксов перед сравнением.** Показательный случай из логов (названия изменены): «Musterwerke GmbH» против «Wemus GmbH» давали ~72 балла — почти целиком за счёт общего «GmbH». После срезания суффикса скор падает до ~53, и ложное совпадение исчезает. Порог сам по себе эту ошибку не ловил: общий суффикс систематически поднимал скор у всех пар сразу.

**Почему два разных порога?** Совпадение по индексу уже вносит собственный сигнал, поэтому внутри этой группы планка выше (75), чем у голого совпадения по имени по всей стране (70). И совпадение ниже порога возвращает **отсутствие клиента**, а не правдоподобного-но-неверного: ложноположительный клиент хуже, чем явная эскалация.

Упрощённая иллюстрация формы каскада (**псевдокод, не дословный код**):

```python
# Иллюстрация логики, не фрагмент исходника.
def resolve_customer(extracted, bc):
    if extracted.vat_id:                                  # 1. НДС
        if hit := bc.customers(vatRegistrationNo=extracted.vat_id):
            return hit

    bucket = bc.customers(postCode=extracted.zip,         # 2. индекс + страна
                          country=extracted.country)
    if len(bucket) == 1:
        return bucket[0]
    if bucket:
        if hit := exact_name(bucket, extracted.name):
            return hit
        if hit := fuzzy_name(bucket, extracted.name, threshold=75):
            return hit
        # ВАЖНО: не return None — проваливаемся на уровень 3

    country = bc.customers(country=extracted.country)     # 3. имя по стране
    return (exact_name(country, extracted.name)
            or fuzzy_name(country, extracted.name, threshold=70))

def fuzzy_name(candidates, name, threshold):
    # порядок слов значим -> ratio, а не token_sort_ratio
    # суффиксы правовой формы срезаются: иначе общий «GmbH»
    # сам по себе даёт ~72 балла двум несвязанным компаниям
    target = strip_legal_suffix(name)
    best = max(candidates, key=lambda c: fuzz.ratio(target,
                                                    strip_legal_suffix(c.name)))
    return best if fuzz.ratio(...) >= threshold else None
```

### 5.3 Four-stage item resolution, and a root cause found inside the ERP API itself / Четырёхступенчатое разрешение артикулов и корневая причина в самом API ERP

**EN:**

**The problem.** Customers order by *their own* item number — a customer reference like `PVC6447`. Business Central stores such references tied to the customer, and over time the same reference can end up existing on two records: an active one and a **blocked** one (retired from use, "Gesperrt = Ja"). What the business saw as a symptom: "the system is picking the wrong item," and the order fails with a German validation error.

**The resolution mechanism.** Four stages, each favoring an unblocked record:

1. **Exact match** — item number, secondary-number field, whitespace-stripped forms. Unblocked records are accepted; blocked ones are remembered.
2. **Code variants** — hyphens and spaces are inserted at letter↔digit boundaries (`PVC6447` → `PVC-6447`, `PVC 6447`), so purely formatting differences don't read as "not found."
3. **"Smart LIKE" on the core ID** — an uppercase core identifier with separators stripped (length ≥ 4) goes into a `contains(...)` query; each candidate's "core" is re-checked for equality against the original, and candidates are ranked with explicit scoring: **+200** for an unblocked record, **−100** for a blocked one, **+100** for an exact match.
4. **Blocked → unblocked fallback** — search for an unblocked "sibling" reference sharing the same internal `itemNo`.

**The root cause found beneath the symptom.** Rather than patching the symptom locally, the investigation traced the problem all the way to the Business Central API itself. The order-line import endpoint accepts **only `itemReferenceNo`** (the customer reference) and **does not accept `itemNo`** (the internal item number). That means: even when the pipeline **correctly** identifies the active record, it has no way to physically tell the ERP "use this specific record." When two records share the same reference, **Business Central re-resolves it itself at write time and picks the old, blocked one**, failing the entire order with `Gesperrt must be equal to 'Nein'`.

Two conclusions followed from this and shaped the design: (1) the problem can't be solved on the read side alone, because the ERP re-resolves the reference at write time; (2) therefore, a write-time blocked-item error has to be treated as a **recoverable structured signal**, not a hard failure — the pipeline parses the problematic reference out of the German error text, finds an unblocked counterpart by `itemNo`, substitutes it, and retries creation **exactly once**.

The limitation sits inside the Business Central API itself, not in the product's own code — a local workaround, however careful, doesn't make it any smaller. So it was taken up with the Business Central side directly, as a question about the import endpoint's contract, rather than being silently absorbed as a permanent workaround: the recovery path above is what keeps orders flowing while the underlying constraint is discussed with the vendor.

**Escalation, not a guess.** If only blocked references exist and there's no unblocked counterpart, the order is not created. The reply names the specific item and states that the reference needs to be unblocked in Business Central.

**RU:**

**Проблема.** Клиенты заказывают по *своему* номеру артикула — клиентской ссылке вроде `PVC6447`. Business Central хранит такие ссылки привязанными к клиенту, и со временем одна и та же ссылка может существовать в двух записях: действующей и **заблокированной** (выведенной из обращения, «Gesperrt = Ja»). Симптом, который видел бизнес: «система подставляет не тот артикул» и заказ падает с немецкой ошибкой валидации.

**Механизм разрешения.** Четыре ступени, каждая отдаёт предпочтение неблокированной записи:

1. **Точное совпадение** — номер артикула, поле дополнительного номера, формы без пробелов. Неблокированные принимаются, заблокированные запоминаются.
2. **Вариации кода** — дефисы и пробелы вставляются на границах буква↔цифра (`PVC6447` → `PVC-6447`, `PVC 6447`), чтобы чисто форматные различия не читались как «не найдено».
3. **«Умный LIKE» по core-id** — очищенный от разделителей верхнерегистровый основной идентификатор (длиной ≥ 4) идёт в запрос `contains(...)`; «ядро» каждого кандидата повторно проверяется на равенство исходному, а кандидаты ранжируются явным скорингом: **+200** за неблокированную запись, **−100** за заблокированную, **+100** за точное совпадение.
4. **Fallback blocked → unblocked** — поиск неблокированной «родственной» ссылки с тем же внутренним `itemNo`.

**Корневая причина, найденная под симптомом.** Вместо того чтобы пропатчить симптом у себя, разбор дошёл до API самой Business Central. Эндпоинт импорта строк заказа принимает **только `itemReferenceNo`** (клиентскую ссылку) и **не принимает `itemNo`** (внутренний номер позиции). Это значит: даже когда конвейер **правильно** определил действующую позицию, он физически не может сказать ERP «используй именно эту запись». При двух записях с одной и той же ссылкой **Business Central сам заново разрешает её при записи и выбирает старую заблокированную**, роняя весь заказ с ошибкой `Gesperrt must be equal to 'Nein'`.

Из этого следуют два вывода, определившие дизайн: (1) задачу невозможно решить только на стороне чтения, потому что ERP переразрешает ссылку на стороне записи; (2) значит, ошибка записи о заблокированной позиции должна трактоваться как **восстановимый структурированный сигнал**, а не как жёсткий отказ — конвейер разбирает проблемную ссылку из немецкого текста ошибки, находит неблокированный аналог по `itemNo`, подставляет его и повторяет создание **ровно один раз**.

Ограничение находится не в коде продукта, а в самом API Business Central — локальный обход, каким бы аккуратным он ни был, не делает его меньше. Поэтому вопрос был вынесен на сторону Business Central напрямую — как вопрос о контракте эндпоинта импорта, а не молча принят как постоянный обходной путь: описанное выше восстановление держит поток заказов, пока само ограничение обсуждается с вендором.

**Эскалация, а не догадка.** Если существуют только заблокированные ссылки и неблокированного аналога нет — заказ не создаётся. В ответе называется конкретный артикул и указывается, что ссылку нужно разблокировать в Business Central.

### 5.4 Unit normalization as a separate step / Нормализация единиц как отдельный шаг

**EN:**

Units in customer documents are written every which way: `qm`, `QM2`, `Quadratmeter`, `Stück`, `St`. The ERP catalog only knows canonical codes. The mapping is pulled out into an explicit table rather than left to the model — the same principle as everywhere else: deterministic things should be decided deterministically.

```python
# Illustration of the table's shape, not a verbatim source excerpt.
unit_mappings = {
    "qm": "M2", "mq": "M2", "sq": "M2", "m²": "M2", "m2": "M2",
    "m": "LFM", "lm": "LFM", "meter": "LFM", "laufmeter": "LFM",
    "rollen": "ROL", "rolle": "ROL", "roll": "ROL",
    "stk": "STK",
}
```

On top of that: `QM → M2` conversion within line items, and parsing multi-line tables for customers whose orders wrap a single item across several visual rows.

**RU:**

Единицы в документах клиентов записаны как угодно: `qm`, `QM2`, `Quadratmeter`, `Stück`, `St`. Каталог ERP знает только канонические коды. Отображение вынесено в явную таблицу, а не отдано модели — по тому же принципу, что и всё остальное: детерминированные вещи должны решаться детерминированно.

```python
# Иллюстрация формы таблицы, не дословный фрагмент исходника.
unit_mappings = {
    "qm": "M2", "mq": "M2", "sq": "M2", "m²": "M2", "m2": "M2",
    "m": "LFM", "lm": "LFM", "meter": "LFM", "laufmeter": "LFM",
    "rollen": "ROL", "rolle": "ROL", "roll": "ROL",
    "stk": "STK",
}
```

Плюс к этому — конверсия `QM → M2` в товарных строках и разбор многострочных таблиц у клиентов, чьи заказы переносят одну товарную позицию через несколько визуальных строк.

## 6. Technology stack / Технологический стек

**EN:**

| Layer | Choice |
| --- | --- |
| Language / runtime | Python 3.12 |
| Extraction and classification | Anthropic Claude (`claude-sonnet-4-5`), raw PDF as a `document` block, `temperature=0`, `max_tokens=8192` |
| Document processing | PyMuPDF, `python-docx`, `antiword`, HTML→Markdown — for non-PDF paths only |
| Mail intake | Microsoft Graph API (shared mailbox, incremental watermark polling, attachments, forwarding) |
| ERP | Microsoft Dynamics 365 Business Central, OData v4 via the CosmoConsult industry extension; OAuth 2.0 client-credentials |
| Fuzzy matching | `fuzzywuzzy` + `python-Levenshtein` |
| Local state | SQLite — email queue and scheduler watermark |
| Packaging and deployment | Docker (multi-stage image), self-restarting container on a Linux VM |

**RU:**

| Слой | Выбор |
| --- | --- |
| Язык / среда | Python 3.12 |
| Извлечение и классификация | Anthropic Claude (`claude-sonnet-4-5`), сырой PDF как `document`-блок, `temperature=0`, `max_tokens=8192` |
| Обработка документов | PyMuPDF, `python-docx`, `antiword`, HTML→Markdown — только для не-PDF путей |
| Приём почты | Microsoft Graph API (общий ящик, инкрементальный опрос по watermark, вложения, пересылка) |
| ERP | Microsoft Dynamics 365 Business Central, OData v4 через отраслевое расширение CosmoConsult; OAuth 2.0 client-credentials |
| Нечёткое сопоставление | `fuzzywuzzy` + `python-Levenshtein` |
| Локальное состояние | SQLite — очередь писем и watermark планировщика |
| Упаковка и деплой | Docker (multi-stage образ), self-restarting контейнер на Linux VM |

## 7. Data and interfaces / Данные и интерфейсы

**EN:**

**Input.** Messages from the shared mailbox; attachments are PDF (the primary path), DOCX, DOC, with the email body as a fallback. Image attachments (logos, signatures) are filtered out so they aren't counted as failed orders.

**Extraction schema (abridged).** Customer, counterparty, shipping address, order number and dates, line items (item number, secondary number, description, price, a list of quantities with units, dimensions, color, type, amount), currency, and net / VAT / gross totals. Quantity is always a list: a line can legitimately state one item in several units, and choosing the unit is left to downstream code, not the model.

**Business Central.** Typed calls to `customers`, `itemReferences` (filtered by reference number and reference type, with a blocked flag), `salesOrders` (duplicate check by external document number + customer), the order-import endpoint, and attachment upload. **The item reference is the linchpin:** it maps the customer number to the internal `itemNo`, and carries the order unit and the blocked flag.

**Output.** A sales order in Business Central with the source document attached, plus a combined German-language status reply. Business Central is the system of record; local storage is deliberately minimal.

**RU:**

**Вход.** Сообщения из общего почтового ящика; вложения — PDF (основной путь), DOCX, DOC, с запасным вариантом в виде тела письма. Вложения-изображения (логотипы, подписи) отфильтровываются, чтобы не считаться сбойными заказами.

**Схема извлечения (сокращённо).** Клиент, контрагент, адрес доставки, номер и даты заказа, товарные строки (номер артикула, дополнительный номер, описание, цена, список количеств с единицами, размеры, цвет, тип, сумма), валюта и итоги netto / НДС / брутто. Количество — всегда список: строка вполне законно может указывать одну позицию в нескольких единицах, и выбор единицы делает код ниже по потоку, а не модель.

**Business Central.** Типизированные вызовы к `customers`, `itemReferences` (фильтр по номеру ссылки и типу ссылки, с флагом блокировки), `salesOrders` (проверка дубликата по внешнему номеру документа + клиенту), эндпоинту импорта заказов и загрузке вложений. **Ссылка на артикул — это и есть связующее звено:** она отображает клиентский номер на внутренний `itemNo`, несёт единицу заказа и флаг блокировки.

**Выход.** Заказ на продажу в Business Central с приложенным исходным документом плюс сводный статусный ответ на немецком. Business Central — система учёта; локальное хранение намеренно минимально.

## 8. Reliability and operational safety / Надёжность и безопасность эксплуатации

**EN:**

**`EnvironmentPolicy` — how debugging against live data happened without writing anything.** A single `environment` flag freezes **all** side effects at once. In `dev`, the system is entirely read-only: the whole pipeline runs — extraction, customer matching, item resolution, payload assembly — and instead of writing to Business Central it finishes with a `DEV_VALIDATED` status, saving the result to `out/dev_mapped_order_*.json`.

This isn't a convenience, it's a requirement: the customer had a hard constraint of "no new orders" during the evaluation period. Without such a mode, there would have been two options: either debug on synthetic data (and fail to reproduce the exact defects that needed fixing), or risk creating a real order in the live ERP. A single flag instead of scattered `if debug:` checks throughout the code means it can't be accidentally forgotten in one spot.

Other guarantees:

- **Idempotent intake** — deduplication by message ID and a last-run-time watermark: a restart doesn't create orders twice.
- **Duplicate protection** — before creation, the system checks for an existing order with the same external document number and the same customer.
- **Bounded retries** — a per-email retry counter; once exhausted, the email goes to a terminal state with a failure reply instead of looping forever.
- **Targeted, not blind, retry** — the blocked-item retry only fires on the recognized error, only after finding a specific unblocked counterpart, and only once.
- **Legible failure** — every failure path returns a human-readable reason in German; an unresolvable order goes quickly to manual review.
- **Attachment isolation** — one bad document doesn't sink the others in the same email.

**RU:**

**`EnvironmentPolicy` — как отлаживались на боевых данных, ничего не записывая.** Один флаг `environment` замораживает **все** побочные эффекты сразу. В `dev` система полностью read-only: пайплайн проходит целиком — извлечение, сопоставление клиента, разрешение артикулов, сборка payload — и вместо записи в Business Central завершается статусом `DEV_VALIDATED`, сохраняя результат в `out/dev_mapped_order_*.json`.

Это не удобство, а требование: у заказчика было прямое ограничение «не создавать новых заказов» на время оценки. Без такого режима вариантов оставалось два — либо отлаживать на синтетических данных (и не воспроизвести именно те дефекты, которые и надо было чинить), либо рисковать созданием реального заказа в живой ERP. Один флаг вместо россыпи `if debug:` по коду означает, что случайно забыть его в одном месте нельзя.

Остальные гарантии:

- **Идемпотентный приём** — дедупликация по id сообщения и watermark по времени последнего прогона: перезапуск не создаёт заказы дважды.
- **Защита от дубликата** — перед созданием проверяется наличие заказа с тем же внешним номером документа и тем же клиентом.
- **Ограниченные повторы** — счётчик повторов на письмо; при исчерпании письмо уходит в терминальное состояние с ответом о сбое, а не зацикливается.
- **Целенаправленный, а не слепой повтор** — повтор при заблокированной позиции срабатывает только на распознанной ошибке, только после нахождения конкретного неблокированного аналога, и только один раз.
- **Разборчивый отказ** — каждый путь отказа даёт понятную человеку причину на немецком; неразрешимый заказ быстро уходит на ручную проверку.
- **Изоляция по вложениям** — один плохой документ не топит остальные в том же письме.

## 9. Metrics / Метрики

**EN:**

| Metric | Value | Type |
| --- | --- | --- |
| End-to-end accuracy (share of orders processed correctly in full) | **~70% → 90–100%** | measured |
| Intensity of the productionization window | 72 hours of work over 11 days (December 2025); 22 commits in that same December period; 47 test emails; 51 attachments | measured |
| Contribution to the project | #1 contributor — 28 of 28 commits (100%) during the productionization window, PR #18–#22 | measured |
| Extraction determinism | `temperature=0`, strict JSON-only schema | measured (configuration) |

**On the accuracy figure.** Accuracy here means the share of incoming orders that pass the whole pipeline correctly — extracted, matched against the ERP catalog, and created as the right sales order. The productionization window took that from roughly 70% to 90–100%, and the gains came from the cascades and domain rules above rather than from a single change. One representative example: on documents from one recurring customer the model confused the roles of the parties (who is the buyer, who is the counterparty); a domain rule added directly to the extraction prompt removed that failure class, verified by 100 runs of the same document. This is the core of the methodology: non-deterministic extraction can't be validated by a single run.

**Infrastructure.** Deployment is Docker save / SCP / load onto a bare VM. A static IP turned out to be not a luxury but a hard requirement: the customer's server dropped connections from non-static addresses. Total: VPN (€63) + static IP (€125) = €188/month.

**RU:**

| Метрика | Значение | Тип |
| --- | --- | --- |
| Сквозная точность (доля заказов, обработанных корректно целиком) | **~70% → 90–100%** | измерено |
| Интенсивность окна продуктивизации | 72 часа работы за 11 дней (декабрь 2025); 22 коммита за этот же декабрьский период; 47 тестовых писем; 51 вложение | измерено |
| Вклад в проект | контрибьютор №1 — 28 из 28 коммитов (100%) за окно продуктивизации, PR #18–#22 | измерено |
| Детерминированность извлечения | `temperature=0`, строгая JSON-only схема | измерено (конфигурация) |

**Про точность.** Под точностью здесь понимается доля входящих заказов, проходящих весь пайплайн корректно: извлечены, сопоставлены с каталогом ERP и созданы верным заказом на продажу. За окно продуктивизации она выросла примерно с 70% до 90–100%, и этот рост дали каскады и доменные правила выше, а не одно изменение. Показательный пример: на документах одного постоянного клиента модель путала роли сторон (кто покупатель, кто контрагент); доменное правило, добавленное прямо в промпт извлечения, сняло этот класс сбоя — проверено 100 прогонами того же документа. Это и есть суть методологии: недетерминированное извлечение нельзя валидировать одним запуском.

**Инфраструктура.** Деплой — Docker save / SCP / load на голую VM. Статический IP оказался не роскошью, а обязательным условием: сервер заказчика резал соединения с нестатических адресов. Итог: VPN (€63) + статический IP (€125) = €188/мес.

## 10. Known limitations / Известные ограничения

**EN:**

The boundaries of the current implementation — what it is scoped for, and what a future iteration would need to change:

- **Error signalling at the ERP boundary is string-based.** `create_sales_order` returns an `Exception` object on failure rather than `None`, so the calling code recognises a blocked customer by matching `blockiert` / `gesperrt` in the error text. It works for the cases in production today; a structured error type at the function boundary is the cleaner contract and is on the roadmap (section 11).
- **Business Central queries assume single-page result sets.** Some of them use neither OData pagination nor URL encoding of filter values, which is within the operating envelope of the current data volumes and stays valid as long as a result set fits in one page.
- **The accuracy figures come from deterministic decoding, not extended model reasoning.** The intended thinking-token budget of `3000` was passed as the fourth **positional** argument — the retry count for JSON-decode failures — so extended reasoning was not in effect. This bounds how the results should be read: the measured accuracy rests on `temperature=0`, the prompt-as-specification, and tolerant re-parsing, **not** on reasoning tokens.

**RU:**

Границы текущей реализации — на что она рассчитана и что потребует изменений в следующей итерации:

- **Сигнализация об ошибках на границе с ERP строковая.** `create_sales_order` при ошибке возвращает объект `Exception`, а не `None`, поэтому вызывающий код определяет заблокированного клиента поиском `blockiert` / `gesperrt` в тексте ошибки. Для сценариев, работающих в продакшне сегодня, этого достаточно; более чистый контракт — структурированный тип ошибки на границе функции — заложен в планы (раздел 11).
- **Запросы к Business Central рассчитаны на одностраничную выборку.** Часть из них не использует ни пагинацию OData, ни URL-кодирование значений фильтров, что укладывается в рабочий диапазон текущих объёмов данных и остаётся корректным, пока выборка помещается в одну страницу.
- **Показатели точности получены на детерминированном декодировании, а не на расширенных рассуждениях модели.** Предполагавшийся бюджет thinking-токенов `3000` передавался четвёртым **позиционным** аргументом, где находится счётчик повторов при ошибке декодирования JSON, — то есть расширенный режим рассуждений фактически не включался. Это задаёт рамку прочтения результатов: измеренная точность обеспечена `temperature=0`, промптом-спецификацией и терпимым повторным парсингом, а **не** токенами рассуждения.

## 11. Status and roadmap / Статус и планы

**EN:**

**Status: production.** The system runs against live Business Central companies and processes incoming customer orders end to end.

Natural next steps: extend extraction coverage as new order formats appear; add an OCR path for scanned PDFs with no text layer; harden the Business Central layer (OData pagination, filter URL encoding, returning a structured error instead of an exception object); move the currently hardcoded routing rules out into data. A standing architectural constraint is the import API's inability to address a specific item record by its internal number: the system is deliberately built to live with that constraint, not to pretend it doesn't exist.

**RU:**

**Статус: продакшн.** Система работает против живых компаний Business Central и обрабатывает входящие заказы клиентов от начала до конца.

Естественные следующие шаги: расширять покрытие извлечения по мере появления новых форматов заказов; добавить путь OCR для сканированных PDF без текстового слоя; укрепить слой Business Central (пагинация OData, URL-кодирование фильтров, возврат структурированной ошибки вместо объекта исключения); вынести в данные пока жёстко закодированные правила маршрутизации. Постоянное архитектурное ограничение — неспособность API импорта адресовать точную запись позиции по внутреннему номеру: система намеренно построена так, чтобы это ограничение переживать, а не делать вид, что его нет.

## 12. What ASRP delivered / Что реализовал ASRP

**EN:**

ASRP was the #1 contributor during the productionization and accuracy-improvement window — 28 of 28 commits (100%) during this window, PR #18–#22 — turning a working prototype into an accurate, operable production service.

- Ran the **diagnostic investigation** that identified two dominant failure classes (customer matching and item matching) and set the plan for all the work that followed.
- Designed the **item-resolution engine** — four scored stages that favor unblocked records — plus write-time recovery from a blocked-item error.
- **Traced the root cause into the Business Central API itself** (`itemReferenceNo` versus `itemNo`), instead of patching the symptom locally.
- Brought **customer matching** to a three-tier cascade with fall-through, 75/70 thresholds, and legal-suffix stripping, which removed a reproducible false positive.
- Moved extraction to **raw PDF instead of pre-OCR**, preserving the layout information the multi-line table rules depend on.
- Wrote **customer-specific extraction rules**: multi-line item tables, `QM → M2` unit conversion, and a buyer/supplier role-determination rule that removed a recurring failure class.
- Introduced **`EnvironmentPolicy`** — a debugging mode against real customer data with a guarantee of no writes.
- Built **run and debug tooling**: a batch stand for replaying emails, a logging layer, a multi-stage Docker image, and a build/deployment runbook for production.

**RU:**

ASRP была контрибьютором №1 в окне продуктивизации и повышения точности — 28 из 28 коммитов (100%) за это окно, PR #18–#22 — превратив рабочий прототип в точный и эксплуатируемый продакшн-сервис.

- Провела **диагностическое расследование**, выявившее два доминирующих класса сбоев (сопоставление клиентов и сопоставление артикулов) и задавшее план всей последующей работы.
- Спроектировала **движок разрешения артикулов** — четыре ступени со скорингом и предпочтением неблокированных записей — и восстановление при ошибке заблокированной позиции в момент записи.
- **Дошла до корневой причины в API самого Business Central** (`itemReferenceNo` против `itemNo`) вместо локального патча симптома.
- Довела **сопоставление клиента** до трёхуровневого каскада с fall-through, порогами 75/70 и срезанием юридических суффиксов, убравшим воспроизводимое ложное срабатывание.
- Перевела извлечение на **сырой PDF вместо pre-OCR**, сохранив layout-информацию, от которой зависят правила многострочных таблиц.
- Написала **клиент-специфичные правила извлечения**: многострочные товарные таблицы, конверсия единиц `QM → M2`, правило определения роли покупатель/поставщик, снявшее повторяющийся класс сбоя.
- Ввела **`EnvironmentPolicy`** — режим отладки на реальных клиентских данных с гарантией отсутствия записи.
- Построила **инструменты запуска и отладки**: пакетный стенд повторного прогона писем, слой логирования, multi-stage Docker-образ и runbook сборки/переноса на продакшн.

## 13. See it and try it / Посмотреть и попробовать

**EN:**

ProOrder.ai is a hosted Osnova GmbH product running unattended. The source code lives in a private, access-restricted repository; screenshots are omitted because every real document and every Business Central view carries customer data.

How it runs (capability-level, secrets omitted):

```text
# 1. Configuration (mailbox, Business Central companies,
#    API credentials) — from a template; real values are never committed.
cp config.json.template config.json   # then fill in

# 2. Build the container
docker build -t proorder-ai .

# 3. Run the unattended scheduler
docker run --rm -v "$PWD/config.json:/app/config.json" proorder-ai
```

The process is a long-running scheduler: on every tick it pulls new mail, and any order it can resolve becomes a Business Central sales order with the document attached and a status reply sent to the responsible employee. On the happy path, no operator involvement is required.

**RU:**

ProOrder.ai — хостируемый продукт Osnova GmbH, работающий без присмотра. Исходный код живёт в приватном репозитории с ограниченным доступом; скриншоты опущены, потому что каждый реальный документ и каждое представление Business Central содержат данные клиента.

Как это запускается (уровень возможностей, секреты опущены):

```text
# 1. Конфигурация (почтовый ящик, компании Business Central,
#    учётные данные API) — из шаблона; реальные значения не коммитятся.
cp config.json.template config.json   # затем заполнить

# 2. Сборка контейнера
docker build -t proorder-ai .

# 3. Запуск планировщика без присмотра
docker run --rm -v "$PWD/config.json:/app/config.json" proorder-ai
```

Процесс — долгоживущий планировщик: на каждом тике он забирает новую почту, и любой заказ, который удаётся разрешить, становится заказом в Business Central с приложенным документом и статусным ответом ответственному сотруднику. На счастливом пути участие оператора не требуется.

---

**EN:**

*Own-product case study prepared by ASRP. ProOrder.ai is an Osnova GmbH product; Microsoft Dynamics 365 Business Central, CosmoConsult, and Anthropic Claude are named as the publicly involved technologies. The end customer's identity, plant-level specifics, mailboxes, hostnames, credentials, and keys are deliberately excluded; only capability-level detail is provided. Deeper detail is available on request.*

**RU:**

*Кейс собственного продукта, подготовленный ASRP. ProOrder.ai — продукт Osnova GmbH; Microsoft Dynamics 365 Business Central, CosmoConsult и Anthropic Claude указаны как публичные задействованные технологии. Идентичность конечного клиента, специфика заводов, почтовые ящики, хостнеймы, учётные данные и ключи намеренно исключены; приведены только детали уровня возможностей. Более глубокие детали — по запросу.*
