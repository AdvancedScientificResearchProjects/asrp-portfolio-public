# Multi-Tenant AI-Organizations Platform / Мультитенантная платформа для AI-организаций

**Delivered by:** ASRP · **Role:** Core engineering / #1 contributor (backend, admin dashboard, deployment layer) · **Engagement type:** Contract · **Domain:** Multi-tenant SaaS for business AI agents
**Реализовано:** ASRP · **Роль:** Основная разработка / контрибьютор №1 (бэкенд, админ-панель, слой развёртывания) · **Тип сотрудничества:** Контракт · **Домен:** Мультитенантный SaaS для бизнес-ИИ-агентов

## Quick Navigation / Быстрая навигация

**EN:**

| Section | Description |
| --- | --- |
| [1. Executive summary](#1-executive-summary--краткое-резюме) | What the platform is and does |
| [2. Positioning & problem](#2-positioning--problem--позиционирование-и-проблема) | The problem it solves |
| [3. What was built](#3-what-was-built--что-было-реализовано) | The delivered components |
| [4. Architecture](#4-architecture--архитектура) | Multi-tenant system design |
| [5. Engineering deep-dives](#5-engineering-deep-dives--инженерные-разборы) | Hard problems & solutions |
| [6. Stack](#6-stack--технологический-стек) | What it's built with |
| [7. Data & interfaces](#7-data--interfaces--данные-и-интерфейсы) | Schema & API surface |
| [8. Reliability & operations](#8-reliability--operations--надёжность-и-эксплуатация) | Isolation & safety guarantees |
| [9. Metrics](#9-metrics--метрики) | Measured numbers |
| [10. Status & roadmap](#10-status--roadmap--статус-и-планы) | Where it stands today |
| [11. What ASRP delivered](#11-what-asrp-delivered--что-реализовал-asrp) | Scope of ownership |
| [12. See it and try it](#12-see-it-and-try-it--посмотреть-и-попробовать) | Live links |
| [13. FAQ (for client conversations)](#13-faq-for-client-conversations--faq-для-разговоров-с-клиентами) | Quick answers for stakeholders |
| [14. Related reading](#14-related-reading--публикации) | Public articles on AI-agent infrastructure |

**RU:**

| Раздел | Описание |
| --- | --- |
| [Краткое резюме](#1-executive-summary--краткое-резюме) | Что это за платформа и что она делает |
| [Позиционирование и проблема](#2-positioning--problem--позиционирование-и-проблема) | Проблема, которую она решает |
| [Что было реализовано](#3-what-was-built--что-было-реализовано) | Поставленные компоненты |
| [Архитектура](#4-architecture--архитектура) | Дизайн мультитенантной системы |
| [Инженерные разборы](#5-engineering-deep-dives--инженерные-разборы) | Сложные задачи и решения |
| [Технологический стек](#6-stack--технологический-стек) | На чём построено |
| [Данные и интерфейсы](#7-data--interfaces--данные-и-интерфейсы) | Схема и API |
| [Надёжность и эксплуатация](#8-reliability--operations--надёжность-и-эксплуатация) | Изоляция и гарантии безопасности |
| [Метрики](#9-metrics--метрики) | Измеренные показатели |
| [Статус и планы](#10-status--roadmap--статус-и-планы) | Текущее состояние |
| [Что реализовал ASRP](#11-what-asrp-delivered--что-реализовал-asrp) | Объём ответственности |
| [Посмотреть и попробовать](#12-see-it-and-try-it--посмотреть-и-попробовать) | Живые ссылки |
| [FAQ (для разговоров с клиентами)](#13-faq-for-client-conversations--faq-для-разговоров-с-клиентами) | Быстрые ответы для стейкхолдеров |
| [Публикации](#14-related-reading--публикации) | Публичные статьи об инфраструктуре AI-агентов |

---

## 1. Executive summary / Краткое резюме

**EN:**

A **multi-tenant SaaS platform for building and running "AI organizations"** — an admin dashboard where a business operator defines an AI agent (its purpose, instructions, tools, and knowledge base), then deploys that same agent across several customer-facing channels: an embeddable **website chat widget**, an **Outlook add-in**, and an **autonomous email processor**. The operator never writes code; the platform turns a plain-language description of a job into a configured, deployable agent.

Architecturally it is two cooperating systems inside one umbrella monorepo: a **TypeScript SaaS** (NestJS backend + React admin + the two client surfaces) that owns tenants, users, agents, deployments, and data, and a **Python agent-authoring/execution service** that generates agents from natural language and runs them. The SaaS is the fast, transactional system of record; the Python service is the slow, bursty generation/execution tier. Agent reasoning runs on **Google's Gemini (via Vertex AI)** and **Anthropic's Claude (via LiteLLM)**; the surrounding infrastructure is cloud-native (managed search for retrieval/RAG, a service bus for async work, blob storage for documents, a managed email service, and container/static-web hosting in an EU region). It is deployed to production and in active development.

**RU:**

**Мультитенантная SaaS-платформа для создания и работы «ИИ-организаций»**: админ-панель, в которой оператор бизнеса описывает ИИ-агента (его назначение, инструкции, инструменты и базу знаний), а затем разворачивает этого же агента сразу в нескольких клиентских каналах — встраиваемом **чат-виджете для сайта**, **надстройке для Outlook** и **автономном обработчике почты**. Оператору не нужно писать код: платформа превращает описание задачи на естественном языке в настроенного, готового к развёртыванию агента.

Архитектурно это две взаимодействующие системы внутри одного общего монорепозитория: **TypeScript SaaS** (бэкенд на NestJS + админ-панель на React + два клиентских интерфейса) — источник истины по тенантам, пользователям, агентам, развёртываниям и данным, — и **Python-сервис авторинга/исполнения агентов**, генерирующий агентов из текста и запускающий их. SaaS — быстрый транзакционный реестр; Python-сервис — медленный, пульсирующий уровень генерации/исполнения. Рассуждения агентов выполняются на **Gemini от Google (через Vertex AI)** и **Claude от Anthropic (через LiteLLM)**; окружающая инфраструктура — облачная (управляемый поиск для retrieval/RAG, шина сообщений для асинхронной работы, blob-хранилище для документов, управляемый email-сервис и хостинг контейнеров/статики в регионе ЕС). Платформа развёрнута в продакшне и в активной разработке.

## 2. Positioning & problem / Позиционирование и проблема

**EN:**

The product thesis: **small and mid-sized businesses want AI agents doing real back-office work — triaging email, reading documents, answering website visitors — but they can't staff an ML team and shouldn't have to.** The answer is an operator-facing control plane. A non-technical admin describes the job in prose, the platform assembles a working agent, and one click deploys it to wherever the work arrives.

Before this platform, standing up such an agent meant bespoke prompt engineering, a custom integration per channel, and a hand-rolled tenant/permissions layer for every customer. The objective was a **single product** where agent definition, knowledge ingestion, tool wiring, multi-tenant isolation, and multi-channel deployment are all first-class, reusable primitives — so onboarding a new business is configuration, not a new project.

This case study is the **operator/SaaS story**; the agent-developer infrastructure it sits on — the SDK/runtime contract that agents are built against — is a separate line of work, covered in [Cogit Agent SDK/Runtime](../cogit-agent-sdk-runtime/).

**RU:**

Тезис продукта: **малому и среднему бизнесу нужны ИИ-агенты, выполняющие реальную бэк-офисную работу — сортировку почты, чтение документов, ответы посетителям сайта, — но они не могут (и не должны быть обязаны) содержать ML-команду.** Ответ — панель управления (control plane), обращённая к оператору. Нетехнический администратор описывает задачу прозой, платформа собирает рабочего агента, и одним кликом разворачивает его туда, куда приходит работа.

До этой платформы развёртывание такого агента означало кастомный prompt engineering, отдельную интеграцию под каждый канал и самодельный слой тенантов/прав для каждого клиента. Цель — **единый продукт**, где определение агента, приём знаний, подключение инструментов, мультитенантная изоляция и мультиканальное развёртывание — полноценные переиспользуемые примитивы, так что подключение нового бизнеса становится настройкой, а не отдельным проектом.

Этот кейс — **история оператора/SaaS**; агент-разработческая инфраструктура, на которой он стоит, — контракт SDK/рантайма, под который пишутся агенты, — отдельное направление работ, описанное в [Cogit Agent SDK/Runtime](../cogit-agent-sdk-runtime/).

## 3. What was built / Что было реализовано

**EN:**

The delivered surface, from the isolation layer up to day-two operations:

- **Multi-tenant control plane** — tenants, invite-only users, roles/status, and per-tenant data isolation enforced at the database layer, with tenant context carried on every request from the JWT.
- **Agent builder** — a guided wizard (profile → data sources → configuration) and a detail workspace (prompt, config, email/screen templates, schedules, sub-agents, relations) plus a live **Test** playground that runs the agent against the Python service, all scoped to a tenant.
- **Natural-language agent authoring** — a Python meta-agent that decomposes a plain-text brief and dispatches specialized sub-makers (config, instructions, plus screen and email-template generation) into a full, validated configuration the SaaS can deploy.
- **Knowledge / RAG** — file-based data sources ingested and indexed into a managed vector/search index (each chunk tenant-tagged), attachable to any agent for grounded answers.
- **Three deployment channels from one agent** — an embeddable website chat widget (with a full per-tenant branding designer), an Outlook add-in, and an autonomous email agent that classifies inbound mail against the tenant's own agents and routes each message accordingly.
- **Email processing pipeline** — stateful, retryable inbound-email handling (`PENDING → PROCESSING → PROCESSED / FAILED / MAX_RETRIES_EXCEEDED`) with per-tenant, dynamic classification and a source-agnostic **Case** model for tracked work items.
- **Tool integrations & secrets** — a typed tool registry with per-agent, per-tenant encrypted secrets, plus mail-connection credentials for Google/Microsoft mailboxes.
- **Operational surface** — activity/audit logs, execution logs and per-step traces, cron-driven scheduling, WebSocket gateways for live updates, log-retention, and a Swagger-documented API.

**RU:**

Реализованная поверхность продукта — от слоя изоляции до повседневной эксплуатации:

- **Мультитенантный control plane** — тенанты, пользователи только по инвайтам, роли/статусы и изоляция данных по тенанту на уровне базы данных; контекст тенанта передаётся с каждым запросом из JWT.
- **Конструктор агентов** — пошаговый визард (профиль → источники данных → конфигурация) и рабочее пространство деталей (промпт, конфигурация, шаблоны писем/экранов, расписания, суб-агенты, связи), а также живая песочница **Test**, запускающая агента через Python-сервис — всё в рамках одного тенанта.
- **Авторинг агента на естественном языке** — Python-мета-агент, который разбирает текстовое ТЗ и делегирует специализированным суб-мейкерам (конфигурация, инструкции, генерация экранов и email-шаблонов) вплоть до полной провалидированной конфигурации, которую SaaS может развернуть.
- **Знания / RAG** — файловые источники данных, загружаемые и индексируемые в управляемый векторный/поисковый индекс (каждый чанк помечен тенантом), подключаемые к любому агенту для ответов на основе фактов.
- **Три канала развёртывания из одного агента** — встраиваемый чат-виджет для сайта (с полноценным конструктором брендинга по тенантам), надстройка Outlook и автономный почтовый агент, который классифицирует входящую почту относительно собственных агентов тенанта и маршрутизирует каждое сообщение.
- **Пайплайн обработки почты** — обработка входящих писем с отслеживанием состояния и повторами (`PENDING → PROCESSING → PROCESSED / FAILED / MAX_RETRIES_EXCEEDED`), с динамической классификацией по тенанту и независимой от источника моделью **Case**.
- **Интеграция инструментов и секреты** — типизированный реестр инструментов с зашифрованными секретами на уровне агент/тенант, а также учётные данные почтовых подключений Google/Microsoft.
- **Эксплуатационная поверхность** — журналы активности/аудита, журналы исполнения и трассировки по шагам, планирование на cron, WebSocket-шлюзы для живых обновлений, хранение логов и API, документированный через Swagger.

## 4. Architecture / Архитектура

**EN:**

The spine: **React admin dashboard → NestJS API (tenant-scoped, DDD-layered) → PostgreSQL (Prisma)**, with the NestJS backend orchestrating managed cloud services and delegating agent authoring/execution to the **Python agent service**. The same agent definitions fan out to three deployment surfaces.

```mermaid
graph TD
    subgraph Clients["Client surfaces"]
      Admin["React admin dashboard<br/>(Vite · Redux · i18n / DE)"]
      Widget["Website chat widget"]
      Outlook["Outlook add-in"]
    end
    subgraph SaaS["NestJS backend (multi-tenant, DDD)"]
      API["REST + WebSocket API<br/>JWT · tenant interceptor · RLS"]
      Agents["Agents · Tools · DataSources · Deployments"]
      Email["Email-processing pipeline · Cases"]
    end
    subgraph Py["Python agent service (FastAPI)"]
      Maker["NL agent-authoring meta-agent"]
      Run["Dynamic agent runtime + email classifier"]
    end
    subgraph Models["Agent models"]
      Gem["Gemini (Vertex AI)"]
      Claude["Claude (LiteLLM)"]
    end
    subgraph Cloud["Managed cloud services"]
      Search["Vector/search index (RAG)"]
      Bus["Service bus"]
      Blob["Blob storage"]
      Mail["Managed email"]
    end
    DB[("PostgreSQL<br/>Prisma · RLS")]

    Admin --> API
    Widget --> API
    Outlook --> API
    API --> Agents --> DB
    API --> Email --> DB
    API --> Search
    API --> Bus
    API --> Blob
    API --> Mail
    API <--> Maker
    API <--> Run
    Maker --> Gem
    Maker --> Claude
    Run --> Gem
    Run --> Claude
    Run --> Search
```

| Component | Responsibility |
| --- | --- |
| **React admin** | Operator UI: build agents, manage tenants/users, configure deployments, view logs/analytics. Vite + Redux Toolkit + Tailwind + react-i18next (ships German; i18n-ready), live updates over Socket.IO. |
| **NestJS backend** | Authoritative API. DDD layering (`domain` / `application` / `infrastructure`), JWT/Passport auth, per-request tenant context, Prisma over PostgreSQL with row-level security, Swagger, cron scheduling, WebSocket gateways. |
| **Python agent service** | Agent authoring + execution: an NL meta-agent, a dynamic agent runtime, run/chat endpoints, and the email-processing pipeline. |
| **Chat widget** | Embeddable per-tenant website chat surface — a loader that mounts an iframe and talks to the backend over Socket.IO. |
| **Outlook add-in** | Brings the agent into the mailbox as an Office.js task-pane add-in. |
| **Agent models** | Gemini via Google Vertex AI and Claude via LiteLLM, behind a model allow-list (no silent default). |
| **Managed cloud** | Vector/search index (retrieval), service bus (async), blob storage (documents), managed email (send), container / static-web hosting, Microsoft identity. |

**RU:**

Основа: **админ-панель React → API на NestJS (в рамках тенанта, со слоями DDD) → PostgreSQL (Prisma)**, при этом бэкенд NestJS оркестрирует управляемые облачные сервисы и делегирует авторинг/исполнение агентов **Python-сервису**. Одни и те же определения агентов расходятся на три поверхности развёртывания.

```mermaid
graph TD
    subgraph Clients["Клиентские поверхности"]
      Admin["Админ-панель React<br/>(Vite · Redux · i18n / DE)"]
      Widget["Чат-виджет для сайта"]
      Outlook["Надстройка Outlook"]
    end
    subgraph SaaS["Бэкенд NestJS (мультитенантный, DDD)"]
      API["REST + WebSocket API<br/>JWT · interceptor тенанта · RLS"]
      Agents["Агенты · Инструменты · Источники данных · Развёртывания"]
      Email["Пайплайн обработки почты · Case"]
    end
    subgraph Py["Python-сервис агентов (FastAPI)"]
      Maker["NL-мета-агент авторинга"]
      Run["Динамический рантайм агентов + классификатор почты"]
    end
    subgraph Models["Модели агентов"]
      Gem["Gemini (Vertex AI)"]
      Claude["Claude (LiteLLM)"]
    end
    subgraph Cloud["Управляемые облачные сервисы"]
      Search["Векторный/поисковый индекс (RAG)"]
      Bus["Шина сообщений"]
      Blob["Blob-хранилище"]
      Mail["Управляемый email"]
    end
    DB[("PostgreSQL<br/>Prisma · RLS")]

    Admin --> API
    Widget --> API
    Outlook --> API
    API --> Agents --> DB
    API --> Email --> DB
    API --> Search
    API --> Bus
    API --> Blob
    API --> Mail
    API <--> Maker
    API <--> Run
    Maker --> Gem
    Maker --> Claude
    Run --> Gem
    Run --> Claude
    Run --> Search
```

| Компонент | Зона ответственности |
| --- | --- |
| **React admin** | UI оператора: сборка агентов, управление тенантами/пользователями, настройка развёртываний, логи/аналитика. Vite + Redux Toolkit + Tailwind + react-i18next (немецкий; готовность к i18n), живые обновления по Socket.IO. |
| **Бэкенд NestJS** | Авторитетный API. Слои DDD (`domain` / `application` / `infrastructure`), auth JWT/Passport, контекст тенанта на запрос, Prisma над PostgreSQL с RLS, Swagger, cron, WebSocket-шлюзы. |
| **Python-сервис агентов** | Авторинг + исполнение агентов: NL-мета-агент, динамический рантайм, эндпоинты run/chat и пайплайн обработки почты. |
| **Чат-виджет** | Встраиваемая клиентская поверхность по тенантам — лоадер, монтирующий iframe и общающийся с бэкендом по Socket.IO. |
| **Надстройка Outlook** | Приносит агента в почтовый ящик как Office.js task-pane add-in. |
| **Модели агентов** | Gemini через Google Vertex AI и Claude через LiteLLM, за allow-list моделей (без «тихого» дефолта). |
| **Управляемое облако** | Векторный/поисковый индекс (retrieval), шина сообщений (async), blob-хранилище (документы), управляемый email (отправка), хостинг контейнеров/статики, идентити Microsoft. |

## 5. Engineering deep-dives / Инженерные разборы

**EN:**

The diagram in section 4 is what the system looks like today: an admin dashboard, a NestJS backend, a Python agent service, PostgreSQL under RLS, three deployment channels, and managed cloud services around them. But none of these blocks was drawn up front — each one is the answer to a concrete engineering problem, and several arrows on the diagram look different today than they did six months ago. What follows is not a feature list but a set of deep-dives into how this diagram came together: how an agent went from a folder on disk to a row in a database, why tenant isolation is not a checkbox but an eight-month discipline, and what changed when synchronous HTTP between two systems was replaced with a message bus. Issue/PR numbers are given as a technical detail; some of that work is still in progress.

**RU:**

Схема в разделе 4 — это то, как система выглядит сегодня: админ-панель, бэкенд NestJS, Python-сервис агентов, PostgreSQL под RLS, три канала развёртывания и управляемые облачные сервисы вокруг. Но ни один из этих блоков не был нарисован заранее — каждый является ответом на конкретную инженерную задачу, а несколько стрелок на диаграмме сегодня выглядят иначе, чем полгода назад. Ниже — не список фич, а разборы того, как эта схема складывалась: как агент из папки на диске превратился в строку в базе, почему изоляция тенантов — не галочка, а восьмимесячная дисциплина, и что изменилось, когда синхронный HTTP между двумя системами заменили шиной сообщений. Номера issue/PR приведены как техническая деталь; часть этой работы продолжается.

### 5.1 Dynamic agents: from folders on disk to a database row / Динамические агенты: от папок на диске к записи в базе

**EN:**

It's worth starting with the decision that made everything else possible — with what an **Agent** actually is, from the entity list in section 7.

The original design was straightforward: an `AgentMaker → ConfigMaker → InstructionMaker` pipeline built on top of a blueprint agent physically created a new folder with config and instructions — on the container's disk. Fine for local development; for shipping to clients it wasn't "inconvenient," it was literally broken: on the very first container restart, the created agent disappeared, because it was never persisted to git or to persistent storage.

The observation that turned everything around: an agent is not files and not a process, but **instructions plus config** — in other words, just data. Data belongs in a database. That's where the name "dynamic agents" comes from: an agent doesn't live continuously, it's pulled from the database and spun up on demand. This is exactly why, in section 7, `Agent` sits alongside `Tenant` and `DataSource` — as an ordinary PostgreSQL row, not a deployment artifact.

The second half of the solution was execution. An agent is pulled from the database and executed by a runtime built on Google ADK, and its tools are loaded through a separately built **ToolRegistry** — a mechanism for dynamically loading tools from a repository without rebuilding or redeploying the runtime (this is the "typed tool registry" from section 3, seen from the Python agent service's side). The loop closes: a request to AgentMaker → generated config and instructions → a database row → the runtime loads the agent and its tools → the agent is immediately callable from the UI. That's precisely what "dynamic" means here: the runtime code stays static, and behavior changes purely through data.

The migration was a managed transition, not a rewrite: the `save_agent_files` feature flag allowed both paths to coexist for a while — "physical" file-system agents alongside "dynamic" database-backed ones — and the fully file-based path was switched off only in April 2026; old local agents were never migrated into the database. A rejected alternative is telling too: instead of a `SaveAgentToDatabaseTool` that would hand the model the decision of "whether to save the agent" via a tool call, saving was made a programmatic pipeline step — save reliability shouldn't depend on whether the LLM decides to invoke the right tool.

A side effect that surfaced almost immediately: because agents now live in the database, AgentMaker can **find and compose** them — while creating one agent, it discovered a suitable existing agent in the database and wired it in as a sub-agent (the very "sub-agents and relations" from the agent builder in section 3).

**RU:**

Начать стоит с решения, которое сделало возможным всё остальное, — с того, чем вообще является **Agent** из перечня сущностей раздела 7.

Исходная схема была прямолинейной: конвейер `AgentMaker → ConfigMaker → InstructionMaker` на базе blueprint-агента физически создавал новую папку с конфигом и инструкциями — на диске контейнера. Для локальной разработки нормально; для поставки клиентам — не «неудобно», а буквально нерабочее: при первом же рестарте контейнера созданный агент исчезал, потому что не сохранялся ни в git, ни в персистентном сторадже.

Наблюдение, которое всё развернуло: агент — это не файлы и не процесс, а **инструкции плюс конфиг**, то есть просто данные. Данным место в базе. Отсюда и название «динамические агенты»: агент не живёт постоянно, а вытягивается из базы и запускается по требованию. Именно поэтому в разделе 7 `Agent` стоит в одном ряду с `Tenant` и `DataSource` — как обычная строка PostgreSQL, а не как артефакт деплоя.

Второй половиной решения стало исполнение. Агент поднимается из базы и исполняется рантаймом на Google ADK, а его инструменты подгружаются через отдельно написанный **ToolRegistry** — механизм динамической загрузки тулов из репозитория без пересборки и передеплоя рантайма (это и есть «типизированный реестр инструментов» из раздела 3, если смотреть на него со стороны Python-сервиса агентов). Петля замкнулась: запрос в AgentMaker → сгенерированный конфиг и инструкции → запись в базу → рантайм подгружает агента и тулы → агент сразу вызывается из UI. Смысл слова «динамический» именно в этом: код рантайма остаётся статичным, поведение меняется исключительно данными.

Миграция была управляемым переходом, а не переписыванием: feature-флаг `save_agent_files` позволял какое-то время держать оба пути, «физические» агенты на файловой системе сосуществовали с «динамическими» в базе, и полностью файловый путь выключили только в апреле 2026 — миграции старых локальных агентов в базу так и не делали. Показательна и отклонённая альтернатива: вместо `SaveAgentToDatabaseTool`, который отдавал бы решение «сохранять ли агента» модели через вызов тула, сохранение сделали программным шагом пайплайна — надёжность сохранения не должна зависеть от того, вызовет ли LLM нужный инструмент.

Побочный эффект, проявившийся почти сразу: раз агенты лежат в базе, AgentMaker может их **находить и компоновать** — при создании одного агента он обнаружил в базе подходящего существующего и подключил его суб-агентом (те самые «суб-агенты и связи» из конструктора агентов в разделе 3).

### 5.2 Multi-tenant isolation: not a feature, but a continuous discipline / Мультитенантная изоляция: не фича, а непрерывная дисциплина

**EN:**

That very decision is what opened the door to the multi-tenant model — many different clients' agents, executed by the same runtime codebase over the same database. And it's also what shifted the entire burden onto the boundary between tenants.

The architectural choice was to enforce isolation **in the database, not in application code**: row-level security with `FORCE`, a tenant context set per transaction, and a deliberate rule that no code path may read a tenant-scoped table without that context. The line "FORCE RLS + tenant context from the JWT" in sections 4 and 8 is the outcome of that choice. The policy pattern, including the join-based variant for child tables:

```sql
ALTER TABLE "mail_connection_secrets" FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON "mail_connection_secrets"
  USING (EXISTS (
    SELECT 1 FROM "mail_connections" mc
    WHERE mc.id = "mail_connection_secrets"."mailConnectionId"
      AND mc."tenantId" = current_setting('app.current_tenant_id', TRUE)::text
  ));
```

Two things about running RLS in production are worth passing on, because neither is obvious until you hit them.

**RLS fails quietly, not loudly.** The `withRLS()` wrapper set `app.current_tenant_id` via `set_config(key, value, true)` — transaction-local — so the context vanished the moment the callback returned. Any Prisma call left unwrapped after that didn't raise an access error; it silently returned zero rows. This was worst in cron jobs (the very cron schedules from section 8): fan-out schedulers hit RLS-protected tables with no context set at all and silently did nothing on every tick, while the debug log reported "active lease found, skipping" — the lease simply wasn't visible to that query. A policy doesn't cry out; it subtracts rows. Anything built on RLS therefore needs its own observability, and a hard rule that a missing tenant context is an error rather than an empty result. Auditing the wrapper for that property also surfaced a string-interpolated tenant id in `SET LOCAL` — worth noting that the correct fix there isn't a bind parameter (`SET LOCAL` doesn't take them) but `set_config(...)`.

**A safe default has a migration cost, and it's worth paying.** The same wrapper originally had a fallback that ran the operation **without** RLS protection when no tenant context was present — fail-open. Closing that path was correct and also disruptive: it broke the Outlook add-in, one of the three deployment channels, which had implicitly relied on the old "silently carry on" behaviour. The fix was not rolled back; the add-in was corrected instead. That is the real cost of a safe default — it surfaces as breakage in whatever was quietly relying on the permissive path — and it is still cheaper than the alternative.

**RU:**

Ровно это решение и открыло дорогу к мультитенантной модели — много агентов разных клиентов, исполняемых одной и той же кодовой базой рантайма над одной и той же базой. И оно же переложило всю тяжесть на границу между тенантами.

Архитектурный выбор — обеспечивать изоляцию **в базе данных, а не в коде приложения**: row-level security с `FORCE`, контекст тенанта, выставляемый на транзакцию, и явное правило, что ни один путь исполнения не читает tenant-scoped таблицу без этого контекста. Строчка «FORCE RLS + контекст тенанта из JWT» в разделах 4 и 8 — итог этого выбора. Паттерн политики, включая вариант через джойн для дочерних таблиц:

```sql
ALTER TABLE "mail_connection_secrets" FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON "mail_connection_secrets"
  USING (EXISTS (
    SELECT 1 FROM "mail_connections" mc
    WHERE mc.id = "mail_connection_secrets"."mailConnectionId"
      AND mc."tenantId" = current_setting('app.current_tenant_id', TRUE)::text
  ));
```

Про эксплуатацию RLS в проде стоит передать две вещи — обе неочевидны, пока не столкнёшься.

**RLS отказывает тихо, а не громко.** Обёртка `withRLS()` выставляла `app.current_tenant_id` через `set_config(key, value, true)` — транзакционно-локально, и контекст исчезал в момент возврата из колбэка. Любой не обёрнутый Prisma-вызов после этого не падал с ошибкой доступа, а молча возвращал ноль строк. Хуже всего это выглядело в cron-джобах (тех самых расписаниях на cron из раздела 8): планировщики fan-out обращались к RLS-защищённым таблицам вообще без установленного контекста и тихо ничего не делали на каждом тике, а отладочный лог сообщал «активный lease найден, пропускаем» — просто lease не был виден этому запросу. Политика не кричит, она вычитает строки. Значит, всё, что построено на RLS, требует собственной наблюдаемости и жёсткого правила: отсутствие tenant-контекста — это ошибка, а не пустой результат. Аудит обёртки на это свойство заодно вскрыл строковую интерполяцию идентификатора тенанта в `SET LOCAL` — и корректный фикс там не bind-параметр (`SET LOCAL` их не принимает), а `set_config(...)`.

**У безопасного дефолта есть цена перехода, и её стоит платить.** В той же обёртке изначально жил фоллбэк, который при отсутствии tenant-контекста выполнял операцию **без** RLS-защиты — fail-open. Закрытие этого пути было правильным и одновременно болезненным: сломался Outlook add-in, один из трёх каналов развёртывания, неявно полагавшийся на старое «тихо продолжить». Фикс не откатывали — починили add-in. Это и есть настоящая стоимость безопасного дефолта: он всплывает поломкой того, что тихо опиралось на разрешающий путь, — и всё равно обходится дешевле альтернативы.

### 5.3 From HTTP to a queue: what the migration does and doesn't buy / От HTTP к очереди: что даёт миграция, а что нет

**EN:**

Isolation defines who sees whose data. The next question is how the two systems from section 4 — the NestJS backend and the Python agent service — actually talk to each other, when one of them is fast and transactional and the other is slow and bursty.

Creating an agent is a long-running operation: anywhere from 60 seconds to 30 minutes depending on complexity (the client timeout was set to 40 minutes, but that's a ceiling, not a typical duration). A synchronous HTTP call between the Python agent service and the NestJS backend ran into the gateway timeout (504) and into cold starts from scale-to-zero containers. The diagnosis was baked right into the client code: the error message suggested raising the proxy timeout to 600+ seconds — meaning the symptom had been recognized long before the architectural conclusion was reached.

A point-fix was tried first: `aiohttp.ClientSession` had no `timeout` set, so an explicit 30 seconds and exponential-backoff retries were added. That treated one class of failures but not the underlying model of "the client holds the connection open while generation runs."

```mermaid
graph TB
    subgraph Before["Before: synchronous HTTP"]
      direction LR
      B1["Backend"] -->|"POST /create-agent<br/>connection open 1-30 min"| B2["Gateway"]
      B2 -->|"504 timeout"| B3["Python service"]
    end
    subgraph After["After: queue"]
      direction LR
      A1["Backend<br/>(publisher)"] --> A2[["create-agents-queue"]]
      A2 --> A3["Python-service listener<br/>(competing consumers)"]
      A3 -->|"transient error"| A4["abandon → retry"]
      A3 -->|"invalid payload /<br/>max retries"| A5["dead-letter"]
      A3 -->|"success"| A6["complete + write agent"]
    end
```

The solution was a message queue — the "message bus" in the managed-cloud-services block from section 4 — with a publisher on the backend side and a listener on the Python-service side, behind a feature flag and a per-tenant configuration option, so it could be rolled out gradually. Reliability patterns: dead-lettering for invalid JSON and validation errors (no retries), abandon for transient errors, dead-lettering after retries are exhausted, automatic lock renewal during long generation, single-receiver FIFO plus competing consumers for horizontal scaling.

The first rollout is where the diagnosis became the useful part. Generation was slow, a majority of attempts failed, and one run looped. A deep review pinned down three concrete defects: (1) a mismatch between the queue name in the publisher's configuration and the name of the actually-deployed listener; (2) a payload discrepancy between the HTTP path and the queue path — confirmed, with its causal link to the failures explicitly recorded as unproven; (3) "zombie" agents: an agent stub was created before the queue publish, and a missing `return` in the `catch` block let the code fall through into the HTTP fallback and create a second stub — the first one stayed stuck in `CREATING` forever, with no reconciliation job for such records. Separately, the "leading suspect" for the slowness was a synchronous service-bus client instead of an async one: blocking `complete_message`/`abandon_message` calls on the shared event loop.

The most useful data point here was the client's own A/B measurement: with the queue option disabled, agent creation was noticeably faster, but output quality didn't change. That single measurement separated two independent symptoms — "slow" and "wrong" — which had arrived in one bug report and were then tracked as different tickets. The takeaway from this case: migrating to a queue guarantees nothing by itself if the code underneath stays synchronous and the configuration stays mismatched. "Decoupled," "non-blocking," and "consistently configured" are three separate invariants, and this diagnosis found all three violated independently.

A related decision of the same class concerns the email pipeline: in a multi-tenant runtime sharing one uvicorn event loop, the cost of a single blocking call is paid by every client at once, so its I/O had to become non-blocking. Fixed in two stages — first a `ThreadPoolExecutor`, then a proper async Postgres pool using `asyncio.gather` and `asyncio.to_thread`, behind a separate flag. The objection "threads will still get blocked by synchronous calls" is technically correct — but they unblock the event loop, and that was the difference that mattered. Not everything made it to production: a PR wrapping hanging LLM calls in `asyncio.wait_for` was closed without being merged, and there is still no timeout on agent creation in the code.

**RU:**

Изоляция определяет, кто чьи данные видит. Следующий вопрос — как две системы из раздела 4, бэкенд NestJS и Python-сервис агентов, вообще разговаривают друг с другом, когда одна из них быстрая и транзакционная, а вторая медленная и пульсирующая.

Создание агента — долгая операция: от 60 секунд до 30 минут в зависимости от сложности (клиентский таймаут стоял на 40 минутах, но это потолок, а не типичная длительность). Синхронный HTTP-вызов между Python-сервисом агентов и NestJS-бэкендом упирался в таймаут gateway (504) и в холодный старт контейнеров при scale-to-zero. Диагностика была прямо зашита в код клиента: сообщение об ошибке предлагало поднять таймаут прокси до 600+ секунд — то есть симптом был опознан задолго до архитектурного вывода.

Сначала пробовали point-fix: у `aiohttp.ClientSession` не был выставлен `timeout`, добавили явные 30 секунд и retry с экспоненциальной задержкой. Это лечило один класс отказов, но не саму модель «клиент держит соединение открытым, пока идёт генерация».

```mermaid
graph TB
    subgraph Before["Было: синхронный HTTP"]
      direction LR
      B1["Бэкенд"] -->|"POST /create-agent<br/>соединение открыто 1–30 мин"| B2["Gateway"]
      B2 -->|"504 по таймауту"| B3["Python-сервис"]
    end
    subgraph After["Стало: очередь"]
      direction LR
      A1["Бэкенд<br/>(publisher)"] --> A2[["create-agents-queue"]]
      A2 --> A3["Листенер Python-сервиса<br/>(competing consumers)"]
      A3 -->|"транзиентная ошибка"| A4["abandon → retry"]
      A3 -->|"невалидный payload /<br/>max retries"| A5["dead-letter"]
      A3 -->|"успех"| A6["complete + запись агента"]
    end
```

Решением стала очередь сообщений — та самая «шина сообщений» в блоке управляемых облачных сервисов раздела 4 — с publisher на стороне бэкенда и листенером на стороне Python-сервиса, за feature-флагом и per-tenant опцией в конфигурации тенанта, чтобы раскатывать постепенно. Паттерны надёжности: dead-letter для невалидного JSON и ошибок валидации (без ретраев), abandon для транзиентных ошибок, dead-letter после исчерпания попыток, автопродление lock во время долгой генерации, single receiver FIFO плюс competing consumers для горизонтального масштабирования.

На первой раскатке полезной частью стала диагностика. Генерация была медленной, большая часть попыток падала, один прогон ушёл в цикл. Deep review локализовал три конкретных дефекта: (1) рассогласование имени очереди между конфигурацией паблишера и реально задеплоенным листенером; (2) расхождение payload между HTTP-путём и путём через очередь — расхождение подтверждено, причинная связь с падениями явно зафиксирована как недоказанная; (3) «зомби»-агенты: стаб агента создавался до публикации в очередь, а в `catch`-блоке отсутствовал `return`, поэтому код проваливался в HTTP-фоллбэк и создавал второй стаб — первый навсегда оставался в статусе `CREATING`, и джобы реконсиляции для таких записей не было. Отдельно как «ведущий подозреваемый» по медленности проходил синхронный клиент service bus вместо асинхронного: блокирующие `complete_message`/`abandon_message` на общем event loop.

Полезнее всего здесь оказался A/B-замер заказчика: с выключенной опцией очереди создание проходило заметно быстрее, но качество вывода не менялось. Один этот замер развёл два независимых симптома — «медленно» и «неправильно», — которые пришли в одном баг-репорте, а дальше велись как разные тикеты. Вывод кейса: миграция на очередь сама по себе ничего не гарантирует, если под капотом остаётся синхронный код и рассогласованная конфигурация. «Decoupled», «non-blocking» и «consistently configured» — три разных инварианта, и диагностика показала все три по отдельности.

Смежное решение того же класса — по email-пайплайну: в мультитенантном рантайме с общим uvicorn event loop цена одного блокирующего вызова платится сразу всеми клиентами, поэтому его I/O нужно было сделать неблокирующим. Чинилось в две стадии — сначала ThreadPoolExecutor, затем полноценный асинхронный пул Postgres с `asyncio.gather` и `asyncio.to_thread`, за отдельным флагом. Возражение «потоки всё равно будут заблокированы синхронными вызовами» технически верно — но они разблокируют event loop, и это была та разница, которая имела значение. Не всё дошло до прода: PR, оборачивавший зависающие LLM-вызовы в `asyncio.wait_for`, был закрыт не смёрженным, и таймаута на создание агента в коде нет.

### 5.4 Email as a task-delegation channel / Email как канал делегирования задач

**EN:**

The email pipeline is the most heavily loaded part of the system in its own right: the third deployment channel from section 3, and the only one where the agent operates without a human in the loop.

Business tasks — orders, invoices, requests to create a new agent — arrive by email. The requirement was to accept them without an operator manually routing each one. The complication is multi-tenancy: every tenant has its own email categories and its own agents, so classification can't be hardcoded statically.

```mermaid
graph TD
    IN["Inbound email<br/>(MS Graph)"] --> DOM{"Domain on allow-list?"}
    DOM -->|"no"| DROP["Dropped before LLM"]
    DOM -->|"yes"| DEDUP["Dedup by message-id"]
    DEDUP --> EXT["Content extraction:<br/>text + PDF (OCR fallback)"]
    EXT --> CLS["Classifier:<br/>email × email_classification<br/>of all tenant agents"]
    CLS --> AG["Selected agent:<br/>business logic"]
    AG --> FAN["Per-attachment fan-out:<br/>N independent candidates"]
    FAN --> GATE{"risk = financial?"}
    GATE -->|"yes"| HUMAN["Human approval"]
    GATE -->|"no"| DONE["Completed"]
    HUMAN --> DONE
    DONE --> GEN["Separate agent call:<br/>result + draft template<br/>→ final email"]
    GEN --> SEND["Send"]
    AG -.->|"error"| RETRY["retry_count++"]
    RETRY -.->|"> max_retry"| ESC["MAX_RETRIES_EXCEEDED<br/>→ escalate to human"]
```

There are two key decisions here — and both rest on the fact that an agent is now just data in a database (5.1).

**The agent itself declares how it can be found from an email.** When an agent is created, AgentMaker generates not only business logic but also `email_classification` — conditions and examples of the emails this agent can handle — plus a draft email template the agent uses to reply. During processing, the classifier looks at the email itself and at the `email_classification` list of every tenant agent available, and picks an executor. There's no static category table: it's assembled from the content of the agent database.

**Doing the work and writing the reply are two different agents.** The selected business agent first runs its own logic (extract the data, create the order). Its result, together with the agent's draft template, is then handed to a **separate agent dedicated to composing emails**, which produces the message that actually gets sent. Splitting the two means the business agent is never asked to be a copywriter, and email formatting stays one specialization in one place instead of being re-solved inside every agent. The template itself is part of the agent's configuration — generated once at creation time by `EmailTemplateGenerator`, another specialized meta-agent — rather than reinvented for every message.

Around this sits a set of small but meaningful decisions. A domain allow-list filters out noise **before** LLM classification (there's no separate spam scoring — the allow-list is the entire mechanism). Attachments are extracted via PyMuPDF with Tesseract OCR as a fallback for scans; a failure on a single attachment isn't fatal, and the email keeps processing. Retries are capped, after which the email is marked `MAX_RETRIES_EXCEEDED` and **escalated to a human** — a soft dead-letter, separate from the real DLQ in the agent-creation queue from 5.3; there's also a sweeper for emails stuck past a timeout. It's precisely this `PENDING → PROCESSING → PROCESSED / FAILED / MAX_RETRIES_EXCEEDED` state machine and the **Case** model from section 7 that make email observable and recoverable rather than fire-and-forget. Human-in-the-loop wasn't hardcoded as "approve the order" — it's built as a generalized capability framework on top of the tool registry from 5.1: every tool carries a descriptor with `risk` (`read`/`write`/`financial`), `side_effects`, `idempotent`, `requires_approval` — in practice, approval is only gated on creating an order (a financial, non-idempotent operation), while the other seven tools go through without it.

A separate story is handling an email with multiple attachments. Originally, several PDFs in one email produced a single merged order: a corrupted PDF, or one belonging to a different customer, would sink the entire order. This was rewritten into N independent candidates, one per attachment, with fault isolation:

```python
pdf_attachments = [a for a in email.attachments if a.pdf_text]
if len(pdf_attachments) <= 1: ...        # byte-identical to the old behavior
for idx, att in enumerate(pdf_attachments):
    try:
        outcome = self._process_candidate(case_id=f"{case_id}#{idx}", ...)
    except Exception as exc:              # per-candidate fault isolation
        outcome = {"kind": "manual_review",
                   "reason": f"attachment {att.name!r} ..."}
```

The `len(pdf_attachments) <= 1` branch is left in deliberately: for a single-file email, behavior stays byte-for-byte identical. Alongside it is an ERP lookup cache, deliberately scoped to a single processing run: ERP data changes between runs, and a cache that outlived them would serve stale data.

Edge cases that had to be closed — the characteristic traps of automated mail processing. The most instructive one is **self-looping**: emails #45 → #46 → #47 → #48, the cycle keeps going. The PR frames it in the general form worth remembering — "processing results are sent as emails that themselves become candidates for processing," i.e. the output of the system becomes its own input; this is broader than a classic auto-reply loop. The fix: skip emails from the platform's own address. A side metric from the same investigation: one email processing cycle took ≈43–45 seconds. The current scope of loop prevention is exactly that one case: bounces, out-of-office and auto-replies are outside it — no `Auto-Submitted` header detection and no NDR suppression yet, which is a known boundary of the channel. Thread routing is handled separately: a follow-up in the same conversation could land on a different agent, so routing is pinned by an explicit `thread_routing_strategy` (default: "same agent") with deduplication strictly by `message-id` rather than conversation id; refinements in that series continue. And the classification cache keyed without `tenant_id` from section 5.2 belonged to this pipeline as well.

**RU:**

Email-пайплайн — сам по себе самая нагруженная часть системы: третий канал развёртывания из раздела 3 и единственный, где агент работает без человека в цикле.

Бизнес-задачи — заказы, счета, запросы на создание нового агента — приходят почтой. Задача была принимать их без ручной маршрутизации оператором. Сложность в мультитенантности: у каждого тенанта свои категории писем и свои агенты, поэтому классификацию нельзя зашить статически.

```mermaid
graph TD
    IN["Входящее письмо<br/>(MS Graph)"] --> DOM{"Домен в allow-list?"}
    DOM -->|"нет"| DROP["Отброшено до LLM"]
    DOM -->|"да"| DEDUP["Dedup по message-id"]
    DEDUP --> EXT["Извлечение содержимого:<br/>текст + PDF (OCR-фоллбэк)"]
    EXT --> CLS["Классификатор:<br/>письмо × email_classification<br/>всех агентов тенанта"]
    CLS --> AG["Выбранный агент:<br/>бизнес-логика"]
    AG --> FAN["Per-attachment fan-out:<br/>N независимых кандидатов"]
    FAN --> GATE{"risk = financial?"}
    GATE -->|"да"| HUMAN["Approval человеком"]
    GATE -->|"нет"| DONE["Выполнено"]
    HUMAN --> DONE
    DONE --> GEN["Отдельный вызов агента:<br/>результат + draft template<br/>→ финальное письмо"]
    GEN --> SEND["Отправка"]
    AG -.->|"ошибка"| RETRY["retry_count++"]
    RETRY -.->|"> max_retry"| ESC["MAX_RETRIES_EXCEEDED<br/>→ эскалация человеку"]
```

Ключевых решений здесь два — и оба опираются на то, что агент теперь просто данные в базе (5.1).

**Агент сам декларирует, как его найти по письму.** При создании агента AgentMaker генерирует не только бизнес-логику, но и `email_classification` — условия и примеры писем, которые этот агент способен обработать, — плюс черновик email-шаблона, которым агент отвечает. Классификатор во время обработки смотрит на само письмо и на список `email_classification` всех доступных агентов тенанта и выбирает исполнителя. Никакой статической таблицы категорий: она собирается из содержимого базы агентов.

**Работу и ответ пишут два разных агента.** Выбранный бизнес-агент сначала выполняет свою логику (извлечь данные, создать заказ). Его результат вместе с черновиком шаблона передаётся **отдельному агенту, специализирующемуся на составлении писем**, — именно он собирает сообщение, которое уйдёт клиенту. Разделение означает, что от бизнес-агента никогда не требуется быть копирайтером, а оформление письма остаётся одной специализацией в одном месте, а не решается заново внутри каждого агента. Сам шаблон — часть конфигурации агента: он генерируется один раз при создании агента отдельным мета-агентом `EmailTemplateGenerator`, а не придумывается заново на каждое письмо.

Вокруг этого — набор мелких, но существенных решений. Домен-allow-list отсекает мусор **до** LLM-классификации (отдельного спам-скоринга нет — allow-list и есть весь механизм). Вложения извлекаются через PyMuPDF с Tesseract OCR как фоллбэком для сканов; ошибка на конкретном вложении не фатальна, письмо обрабатывается дальше. Ретраи ограничены потолком, после которого письмо помечается `MAX_RETRIES_EXCEEDED` и **эскалируется человеку** — soft dead-letter, отдельный от настоящего DLQ в очереди создания агентов из 5.3; есть и свипер зависших писем по таймауту. Именно этот конечный автомат `PENDING → PROCESSING → PROCESSED / FAILED / MAX_RETRIES_EXCEEDED` и модель **Case** из раздела 7 — то, что делает почту наблюдаемой и восстановимой, а не fire-and-forget. Human-in-the-loop сделан не хардкодом «одобрить заказ», а обобщённым капабилити-фреймворком поверх реестра тулов из 5.1: каждый тул описан дескриптором с `risk` (`read`/`write`/`financial`), `side_effects`, `idempotent`, `requires_approval` — approval по факту стоит только на создании заказа (финансовая, неидемпотентная операция), остальные семь тулов идут без него.

Отдельная история — обработка письма с несколькими вложениями. Изначально несколько PDF в одном письме давали один смёрженный заказ: битый или относящийся к другому клиенту PDF ронял весь заказ целиком. Переписали на N независимых кандидатов, по одному на вложение, с изоляцией отказов:

```python
pdf_attachments = [a for a in email.attachments if a.pdf_text]
if len(pdf_attachments) <= 1: ...        # byte-identical к старому поведению
for idx, att in enumerate(pdf_attachments):
    try:
        outcome = self._process_candidate(case_id=f"{case_id}#{idx}", ...)
    except Exception as exc:              # per-candidate fault isolation
        outcome = {"kind": "manual_review",
                   "reason": f"attachment {att.name!r} ..."}
```

Ветка `len(pdf_attachments) <= 1` оставлена намеренно: для однофайлового письма поведение осталось байт-в-байт прежним. Рядом — кэш обращений к ERP, сознательно ограниченный одним запуском обработки: данные в ERP меняются между запусками, и переживающий их кэш отдавал бы устаревшее.

Граничные случаи, которые пришлось закрыть, — характерные ловушки автоматической обработки почты. Самая показательная — **самозацикливание**: письма №45 → №46 → №47 → №48, цикл продолжается. В PR это сформулировано в общем виде, который и стоит запомнить: «результаты обработки отправляются письмами, которые сами становятся кандидатами на обработку», то есть выход системы становится её же входом; это шире классического автоответа. Фикс — пропуск писем от собственного адреса платформы. Побочная метрика оттуда же: один цикл обработки письма занимал ≈43–45 секунд. Текущий охват loop-prevention — именно этот случай: bounce, out-of-office и auto-reply лежат за его пределами — детекции заголовков `Auto-Submitted` и подавления NDR пока нет, и это известная граница канала. Маршрутизация тредов решается отдельно: follow-up в одном разговоре мог попасть к другому агенту, поэтому маршрут закреплён явной `thread_routing_strategy` (по умолчанию «тот же агент») и dedup строго по `message-id`, а не по идентификатору беседы; доработки этой серии продолжаются. Сюда же относится и кэш классификации без `tenant_id` из раздела 5.2 — он жил именно в этом пайплайне.

### 5.5 When the right answer isn't a prompt patch but an architecture change / Когда правильный ответ — не патч промпта, а архитектура

**EN:**

Routing an email to the right agent is a selection problem. That very same selection problem, in the interactive channel — the chat widget — produced two cases where the temptation to "just fix the prompt" was strong, and restructuring worked instead.

**Router and Converser.** The conversational entry point to the platform has to cover three different capabilities at once: answer the user directly, create a new agent, and invoke an existing one. The original Router was a single-purpose agent, and its instructions encoded that purpose literally — "your primary task is to determine whether the user wants to create an agent" — while, right next to it, ruling out "extended conversations on topics unrelated to agent creation." One capability where three are required is a structural constraint, not a wording problem: any prompt patch on top of it moves the symptom rather than removing the cause.

The solution was a separation of responsibility: Router was demoted to a sub-agent, and a separate **Converser** was placed in front of it — a fast front-line conversational agent (1-second response timeout, at most 0.8 seconds for "thinking") that decides when to hand control to Router at all. ScreenMaker also became a sub-agent of Converser. The material change was a dedicated PR for a new service — not a refactor of instruction text.

A useful illustration of how rarely the first hypothesis is correct: the work was initially framed as an inference-speed problem — the original ticket asked for "first token < 200 ms," and the discussion covered switching LLM provider and model. The speed requirement was eventually **dropped** and the model was left unchanged; the constraint turned out to be structural. The handover itself carried its own quality target — a routing-accuracy threshold above 95% — as the criterion the split was meant to satisfy.

**ScreenMaker.** A second case of the same class — but here the constraint had to be placed not on agent structure but on the shape of the output itself. The need was a dynamic UI response to a conversation with the agent — a panel with a title, text, and action buttons that changes from dialogue to dialogue. The obvious path — "let the LLM generate React/markup" — runs into the fact that validating and rolling back arbitrarily generated code at runtime is expensive and unreliable. The task was narrowed: instead of generating UI code, the agent generates a strictly typed decision-card `{title, body, actions}` — a title of 2–3 words, a body of 1–3 sentences, 2–5 imperative actions. The frontend renders this JSON structure with ready-made design-system components (the same "screen templates" that, in section 3, live in the agent's workspace alongside email templates).

The architectural lesson here matters more than the feature itself: consistency and safety come not from output validation but from the fact that the model **physically cannot go outside the schema**. The schema is the safety rail. The philosophy is captured in the agent's instructions in a single line — "mobile-first… two buttons, three lines of text" — and it matched the client's reaction to a related report: a person won't read X pages of generated text; what's needed is short, legible documents.

Panel performance was fixed as a separate effort: it was hitting the API for the conversation template on **every** mount, while the Router agent's session was recreated on every navigation, losing dialogue context. The fix: instant loading from `localStorage` instead of a network round-trip, a persistent session identifier that survives navigation, and a default template as a fallback while loading. Initial panel render dropped from ~500–1000 ms to <10 ms.

**RU:**

Маршрутизация письма к нужному агенту — задача выбора. Ровно та же задача выбора в интерактивном канале, в чат-виджете, дала два случая, где соблазн «поправить промпт» был сильным, а сработала перестройка структуры.

**Router и Converser.** Диалоговому входу в платформу нужны сразу три разные способности: ответить пользователю самому, создать нового агента и вызвать существующего. Исходный Router был одноцелевым агентом, и его инструкции фиксировали эту одну цель буквально — «твоя основная задача — определить, хочет ли пользователь создать агента», — и рядом же исключали «продолжительные разговоры на темы, не связанные с созданием агента». Одна способность там, где требуются три, — это структурное ограничение, а не вопрос формулировки: любой патч промпта поверх него двигает симптом, а не устраняет причину.

Решением стало разделение ответственности: Router понизили до суб-агента, а перед ним поставили отдельного **Converser** — быстрый front-line диалоговый агент (таймаут ответа 1 с, максимум 0.8 с на «размышление»), который решает, когда вообще передавать управление Router'у. ScreenMaker тоже стал суб-агентом Converser'а. Материальным разделением был отдельный PR на новый сервис, а не рефакторинг текста инструкций.

Полезная иллюстрация того, что первая гипотеза редко верна: изначально задачу считали проблемой скорости инференса — тикет требовал «первый токен < 200 мс», обсуждались смена LLM-провайдера и другая модель. Требование к скорости в итоге **сняли**, модель не меняли, а ограничение оказалось структурным. Для самого хендовера при этом задавался целевой порог качества — точность маршрутизации выше 95% как критерий, которому должно соответствовать разделение.

**ScreenMaker.** Второй случай того же класса — но там, где ограничение пришлось наложить не на структуру агентов, а на форму их вывода. Нужен был динамический UI-отклик на разговор с агентом — панель с заголовком, текстом и кнопками действий, меняющаяся от диалога к диалогу. Очевидный путь — «LLM генерирует React/markup» — упирается в то, что валидация и откат произвольно сгенерированного кода в рантайме дороги и ненадёжны. Задачу сузили: генерируется не UI-код, а строго типизированная decision-card `{title, body, actions}` — заголовок в 2–3 слова, тело в 1–3 предложения, 2–5 императивных действий. Фронтенд рендерит эту JSON-структуру готовыми компонентами дизайн-системы (те же «шаблоны экранов», которые в разделе 3 живут в рабочем пространстве агента рядом с email-шаблонами).

Архитектурный вывод здесь важнее самой фичи: консистентность и безопасность обеспечены не валидацией вывода, а тем, что модель **физически не может выйти за пределы схемы**. Схема и есть safety rail. Философия зафиксирована в инструкциях агента одной строкой — «mobile-first… две кнопки, три строки текста» — и совпала с реакцией заказчика на смежный отчёт: человек не станет читать X страниц сгенерированного текста, нужны короткие и понятные документы.

Отдельным заходом чинилась производительность панели: она дёргала API за шаблоном разговора при **каждом** монтировании, а сессия Router-агента пересоздавалась при каждой навигации, теряя контекст диалога. Фикс — мгновенная загрузка из `localStorage` вместо сетевого round-trip, персистентный идентификатор сессии, переживающий навигацию, и дефолтный шаблон как fallback на время загрузки. Начальная отрисовка панели упала с ~500–1000 мс до <10 мс.

### 5.6 Execution observability: where exactly the agent broke / Наблюдаемость исполнения: где именно сломался агент

**EN:**

What all the previous deep-dives have in common is that each of these situations first had to be *seen*. The "execution logs and per-step traces" line item in section 3 appeared on the list latest in time and has had the largest impact on diagnostic speed.

Before it existed, agent run status either lived in local SQLite or wasn't logged step-by-step at all: you could tell that "something went wrong," but not at which tool call or LLM call. The model is two entities. `AgentExecution` is one agent run as a whole — agent, tenant, session, trigger type, status, timings, input/output summaries. `AgentExecutionStep` is the ordered trail inside that run, keyed by `stepOrder` — and it is the table that answers "at which step exactly," the question the whole feature exists for.

**Steps are typed.** `stepType` is one of `TOOL`, `LLM`, `RAG`, `SYSTEM` — enough to tell a failed tool call apart from a failed model call apart from a retrieval that returned nothing. Tool steps carry `toolName`; for the rest a display `name` serves as the fallback label.

**Summary and data are stored separately.** Both levels keep a human-readable summary (`inputSummary` / `outputSummary`), and the step additionally keeps machine-readable `outputData` as JSON: the summary is what the UI shows, the JSON is what an investigation reads. Next to them, `error` for the failure text and `outcomeLabel` for a classification of the outcome, deliberately separate from the technical `status`.

**Timings exist at both levels.** `startedAt` / `completedAt` / `durationMs` on the run *and* on every step — so a slow run doesn't merely register as slow, it shows which step held it.

**Fan-out is a two-level tree.** `executionKind` is `single`, `fanout_batch` (parent) or `fanout_item` (child), and the self-relation `parentExecutionId` (`FanoutParentChild`) links children to their batch: one batch run spawns N child runs, one per incoming item — the very per-attachment candidates from 5.4. Each child carries `sourceItemId`, the external identifier of its item (the schema's own example is an NFON conversation id); the batch carries `metadata` with progress, cursor state, the source provider's name, and item counts. Idempotency comes from a composite index on `(agentId, executionKind, sourceItemId)`: the same external item cannot produce a second child run.

```mermaid
graph TD
    P["AgentExecution<br/>executionKind = fanout_batch<br/>metadata: progress, cursor,<br/>provider, item counts"]
    P --> C1["fanout_item<br/>sourceItemId = A<br/>parentExecutionId → batch"]
    P --> C2["fanout_item<br/>sourceItemId = B"]
    P --> CN["fanout_item<br/>sourceItemId = N"]
    C1 --> S1["step 1 · SYSTEM"]
    S1 --> S2["step 2 · RAG"]
    S2 --> S3["step 3 · LLM"]
    S3 --> S4["step 4 · TOOL · toolName"]
```

```mermaid
graph LR
    A["run: startedAt"] --> B["steps 1..n, each with<br/>startedAt / completedAt / durationMs"]
    B --> C["run: completedAt + durationMs<br/>status + outcomeLabel"]
    B --> D["error on the failing step<br/>+ error on the run"]
```

**The indexes are a readout of the queries that actually run.** `(tenantId, startedAt)` and `(agentId, startedAt)` back the run feeds, `(executionKind, status)` selects active batches, `parentExecutionId` expands the tree, `sessionId` pulls a session's history, and `executionId` on the step table fetches a single run's trail.

The migration to this schema paid off with some pleasant arithmetic: the local SQLite layer (`reader` and `writer`) was removed — about 1,100 lines — and replaced with roughly 350 lines of HTTP client code. The table became a single source of truth instead of scattered local state on each instance.

In the UI this is a list of runs with expandable steps.

**RU:**

Общее у всех предыдущих разборов — то, что каждую из этих ситуаций сначала надо было увидеть. Пункт «журналы исполнения и трассировки по шагам» в разделе 3 появился в списке последним по времени и первым по влиянию на скорость диагностики.

До этого статус запуска агента либо жил в локальной SQLite, либо не логировался пошагово вообще: было видно, что «что-то пошло не так», но не на каком tool- или LLM-вызове. Модель состоит из двух сущностей. `AgentExecution` — один запуск агента целиком: агент, тенант, сессия, тип триггера, статус, тайминги, сводки входа и выхода. `AgentExecutionStep` — упорядоченный по `stepOrder` след внутри этого запуска, и именно он отвечает на вопрос «на каком именно шаге», ради которого всё и делалось.

**Шаги типизированы.** `stepType` принимает значения `TOOL`, `LLM`, `RAG`, `SYSTEM` — этого достаточно, чтобы отличить упавший вызов инструмента от упавшей модели и от retrieval, который ничего не нашёл. У tool-шагов есть `toolName`, у остальных отображаемая метка `name` работает как fallback.

**Сводка и данные хранятся раздельно.** На обоих уровнях есть человекочитаемая сводка (`inputSummary` / `outputSummary`), а на шаге дополнительно машинные данные `outputData` в JSON: сводка — то, что показывает UI, JSON — то, что читают при разборе. Рядом `error` с текстом ошибки и `outcomeLabel` — классификация исхода, намеренно отделённая от технического `status`.

**Тайминги есть на обоих уровнях.** `startedAt` / `completedAt` / `durationMs` и у запуска, *и* у каждого шага — то есть медленный запуск не просто отмечается как медленный, а показывает, какой шаг его удерживал.

**Fan-out — двухуровневое дерево.** `executionKind` принимает значения `single`, `fanout_batch` (родитель) и `fanout_item` (ребёнок), а self-relation `parentExecutionId` (`FanoutParentChild`) связывает детей с их батчем: один батч-запуск порождает N дочерних, по одному на входящий элемент — те самые per-attachment кандидаты из 5.4. У каждого ребёнка есть `sourceItemId` — внешний идентификатор элемента (в комментарии схемы приведён пример: NFON conversation ID), а у батча `metadata` с прогрессом, состоянием курсора, именем провайдера-источника и счётчиками элементов. Идемпотентность обеспечивает составной индекс по `(agentId, executionKind, sourceItemId)`: один и тот же внешний элемент не может породить второй дочерний запуск.

```mermaid
graph TD
    P["AgentExecution<br/>executionKind = fanout_batch<br/>metadata: прогресс, курсор,<br/>провайдер, счётчики элементов"]
    P --> C1["fanout_item<br/>sourceItemId = A<br/>parentExecutionId → батч"]
    P --> C2["fanout_item<br/>sourceItemId = B"]
    P --> CN["fanout_item<br/>sourceItemId = N"]
    C1 --> S1["шаг 1 · SYSTEM"]
    S1 --> S2["шаг 2 · RAG"]
    S2 --> S3["шаг 3 · LLM"]
    S3 --> S4["шаг 4 · TOOL · toolName"]
```

```mermaid
graph LR
    A["запуск: startedAt"] --> B["шаги 1..n, у каждого<br/>startedAt / completedAt / durationMs"]
    B --> C["запуск: completedAt + durationMs<br/>status + outcomeLabel"]
    B --> D["error на упавшем шаге<br/>+ error у запуска"]
```

**Индексы — слепок реально выполняемых запросов.** По `(tenantId, startedAt)` и `(agentId, startedAt)` строятся ленты запусков, `(executionKind, status)` даёт выборку активных батчей, `parentExecutionId` раскрывает дерево, `sessionId` поднимает историю сессии, а `executionId` в таблице шагов достаёт след одного запуска.

Переход на эту схему стоил приятной арифметики: локальный SQLite-слой (`reader` и `writer`) удалён — около 1100 строк, — и заменён примерно 350 строками HTTP-клиента. Таблица стала единым источником правды вместо разрозненного локального состояния на каждом инстансе.

В UI это список запусков с разворачиваемыми шагами.

### 5.7 Engineering discipline / Инженерная дисциплина

**EN:**

The final deep-dive isn't about one subsystem — it's about something that runs through all six of the previous ones. Three decisions, each small on its own, but together they make the difference between a prototype and a production system: where secrets live, where the network boundary sits, and what the system accepts as a model name.

**Secrets as a shared per-tenant store.** Mail credentials are modelled as separate `MailConnection`/`MailConnectionSecret` records — one mail connection = one row — built on top of the shared per-tenant agent-secrets store with a registry of secret types per tool (telephony, spreadsheets, accounting, web search); mail secrets are therefore one consumer of a common mechanism rather than a subsystem of their own. Encryption is an in-house AES-256-GCM service with a versioned format (v1/v2) to support key rotation, rather than an external Key Vault. The secrets table is protected by `FORCE` row-level security with an `EXISTS`-join policy onto its parent connections table — the exact pattern shown in 5.2.

**Network perimeter and fail-closed by default.** The perimeter is closed: private endpoints and disabled public network access for the database, the search index, storage, the bus, and the LLM endpoints — a network boundary as a second line of defence on top of app-level auth, not instead of it. The reasoning for choosing that over the alternative is worth stating plainly: "public access plus narrow IP rules" is the **more fragile** configuration in practice, because narrow rules break legitimate traffic just as readily as illegitimate traffic, and a private network with a private endpoint has no such failure mode to fall back from. Two platform details are worth knowing along the way: a Basic-SKU container registry physically accepts neither IP rules nor a private endpoint (a paid tier is required for either), and disabling the registry's admin user does **not** restrict network reachability, although it is commonly treated as a security setting. The rollout order was deliberate — prod first, dev last — because prod already carried the most complete private-endpoint infrastructure, which made it the environment with the lowest regression risk. The same principle is applied at the tool level: the file tool uses fail-closed path resolution, so an empty `allowed_paths` means a hard scope into a sandbox rather than unrestricted access to the container's filesystem. It's the same choice as the `withRLS()` story in 5.2, just cheaper to make.

**A model allow-list.** The line "Gemini + Claude behind an allow-list, no silent default" in sections 4 and 6 is also not a stylistic preference — it's the consequence of a concrete problem. When an LLM generates an agent's configuration, it can "hallucinate" a model name that doesn't exist or has been deprecated, and drift can appear between the `model` column in the database and the config's JSON blob. The hardcoding was removed, the enum was turned into a string, and a single normalizer was introduced:

```python
DEFAULT_MODEL = "gemini-2.5-flash"
ALLOWED_MODELS = frozenset({"gemini-2.5-flash", "gemini-2.5-pro",
    "gemini-3-pro-preview", "claude-sonnet-4-5-20250929", "perplexity/sonar-pro"})
DEPRECATED_MAPPING = {"claude-3-7-sonnet-20250219": "claude-sonnet-4-5-20250929"}

def normalize_model(value, default=DEFAULT_MODEL) -> str:
    """Coerces dict/None to a string, maps deprecated names, and falls
    back to `default` when the value is empty or not on the allow-list."""
```

One function closes three different classes of problems: a model that never existed; a model that was renamed; and a value arriving as a `dict` or `None` because of a schema mismatch. The general rule for any system where configuration is written by a model rather than a human: an allow-list plus an explicit migration map for deprecated values on the way in. And it's the same trick as the decision-card in 5.5: constrain the output space with a schema instead of validating it after the fact.

**RU:**

Последний разбор — не про одну подсистему, а про то, что проходит через все шесть предыдущих. Три решения, каждое из которых само по себе небольшое, но вместе они и составляют разницу между прототипом и продакшном: где живут секреты, где проходит сетевая граница и что система принимает в качестве имени модели.

**Секреты как общий per-tenant store.** Почтовые учётные данные оформлены отдельными записями `MailConnection`/`MailConnectionSecret` — одно почтовое подключение = одна запись — поверх общего per-tenant хранилища секретов агентов с реестром типов секретов по инструментам (телефония, таблицы, бухгалтерия, веб-поиск); то есть секреты почты не отдельная подсистема, а один из потребителей общего механизма. Шифрование — собственный сервис на AES-256-GCM с версионированным форматом (v1/v2) под ротацию ключей, а не внешний Key Vault. Таблица секретов закрыта row-level security с `FORCE` и политикой через `EXISTS`-джойн на родительскую таблицу подключений — ровно тот паттерн, который приведён в 5.2.

**Сетевой периметр и fail-closed по умолчанию.** Периметр закрыт: private endpoints и отключённый публичный сетевой доступ для базы, поискового индекса, хранилища, шины и LLM-эндпоинтов — сетевая граница как второй рубеж поверх app-level auth, а не вместо него. Обоснование выбора в пользу этого варианта стоит проговорить прямо: «публичный доступ плюс узкие IP-правила» на практике **более хрупкая** конфигурация, потому что узкие правила ломают легитимный трафик так же легко, как нелегитимный, а у приватной сети с private endpoint такого режима отказа просто нет. Попутно — две неочевидные детали платформы: реестр контейнеров на Basic SKU физически не принимает ни IP-правила, ни private endpoint (для любого из них нужен платный tier), а отключение admin-пользователя на реестре **не ограничивает** сетевую доступность, хотя часто считается security-настройкой. Порядок раскатки был продуманным — prod закрывался первым, dev последним, — потому что в prod уже была самая полная private-endpoint инфраструктура, и риск регрессии там был наименьшим. Тот же принцип применён на уровне тулов: файловый тул использует fail-closed резолвинг путей, так что пустой `allowed_paths` означает жёсткий скоуп в песочницу, а не неограниченный доступ к файловой системе контейнера. Это тот же выбор, что и в истории с `withRLS()` из 5.2, только дешевле обошедшийся.

**Allow-list моделей.** Строка «Gemini + Claude за allow-list, без тихого дефолта» в разделах 4 и 6 — тоже не стилистическое предпочтение, а следствие конкретной проблемы. Когда конфигурацию агента генерирует LLM, она может «галлюцинировать» несуществующее или снятое с поддержки имя модели, а между колонкой `model` в базе и JSON-блобом конфига возникает дрейф. Хардкод убрали, enum перевели в строку и ввели единый нормализатор:

```python
DEFAULT_MODEL = "gemini-2.5-flash"
ALLOWED_MODELS = frozenset({"gemini-2.5-flash", "gemini-2.5-pro",
    "gemini-3-pro-preview", "claude-sonnet-4-5-20250929", "perplexity/sonar-pro"})
DEPRECATED_MAPPING = {"claude-3-7-sonnet-20250219": "claude-sonnet-4-5-20250929"}

def normalize_model(value, default=DEFAULT_MODEL) -> str:
    """Приводит dict/None к строке, отображает устаревшие имена и падает
    в `default`, если значение пустое или отсутствует в allow-list."""
```

Одна функция закрывает три разных класса проблем: модель, которой никогда не существовало; модель, которую переименовали; и значение, пришедшее как `dict` или `None` из-за рассинхрона схемы. Общее правило для любой системы, где конфигурацию пишет не человек, а модель: allow-list плюс явная карта миграции устаревших значений на входе. И это тот же приём, что и decision-card в 5.5: ограничить пространство вывода схемой, а не проверять его постфактум.

---

**EN:**

No line in the stack table of section 6 was picked out of fashion: FORCE RLS is there because of the eight months in 5.2, the message bus because of the timeouts in 5.3, the model allow-list because of a single normalizer in 5.7, and the Python agent service is carved out as a separately scalable tier because agent generation takes anywhere from a minute to half an hour. Section 6 should be read as the outcome of these decisions, not as a technology list; sections 7 and 8 show what they add up to as a data schema and a set of operational guarantees.

**RU:**

Ни одна строка в таблице стека раздела 6 не выбрана по моде: FORCE RLS стоит там из-за восьми месяцев из 5.2, шина сообщений — из-за таймаутов из 5.3, allow-list моделей — из-за одного нормализатора из 5.7, а Python-сервис агентов вынесен в отдельный масштабируемый уровень потому, что генерация агента занимает от минуты до получаса. Раздел 6 стоит читать как итог этих решений, а не как список технологий; разделы 7 и 8 показывают, во что они сложились в виде схемы данных и эксплуатационных гарантий.

## 6. Stack / Технологический стек

**EN:**

| Layer | Choice |
| --- | --- |
| Admin frontend | React + Vite, Redux Toolkit, Tailwind, react-i18next, Socket.IO |
| Backend | NestJS (DDD-layered), JWT/Passport, Prisma, Swagger, WebSocket gateways, cron |
| Database | PostgreSQL with row-level security (FORCE RLS) |
| Agent service | Python + FastAPI — NL authoring meta-agent, dynamic runtime, email pipeline |
| Models | Gemini (Vertex AI) + Claude (LiteLLM), behind a model allow-list |
| Cloud | Managed vector/search (RAG), service bus, blob storage, managed email, container/static-web hosting (EU region) |

**RU:**

| Слой | Выбор |
| --- | --- |
| Фронтенд админки | React + Vite, Redux Toolkit, Tailwind, react-i18next, Socket.IO |
| Бэкенд | NestJS (слои DDD), JWT/Passport, Prisma, Swagger, WebSocket-шлюзы, cron |
| База данных | PostgreSQL с row-level security (FORCE RLS) |
| Сервис агентов | Python + FastAPI — NL-мета-агент авторинга, динамический рантайм, пайплайн почты |
| Модели | Gemini (Vertex AI) + Claude (LiteLLM) за allow-list моделей |
| Облако | Управляемый вектор/поиск (RAG), шина сообщений, blob-хранилище, управляемый email, хостинг контейнеров/статики (регион ЕС) |

## 7. Data & interfaces / Данные и интерфейсы

**EN:**

The core entities are **Tenant, User, Agent, DataSource, Deployment, Tool, and Case**, all tenant-scoped in PostgreSQL under row-level security. Agents carry prompt/config/templates/schedules and can relate to sub-agents. The backend exposes a Swagger-documented REST API plus WebSocket gateways for live updates; the Python service exposes run/chat endpoints the SaaS calls for authoring and execution. Inbound email flows through the Case model with an explicit processing state machine.

**RU:**

Ключевые сущности — **Tenant, User, Agent, DataSource, Deployment, Tool и Case**, все в рамках тенанта в PostgreSQL под row-level security. Агенты несут промпт/конфигурацию/шаблоны/расписания и могут связываться с суб-агентами. Бэкенд публикует REST API (Swagger) и WebSocket-шлюзы для живых обновлений; Python-сервис публикует эндпоинты run/chat, которые SaaS вызывает для авторинга и исполнения. Входящая почта проходит через модель Case с явной машиной состояний.

## 8. Reliability & operations / Надёжность и эксплуатация

**EN:**

- **Isolation enforced by the DB** (FORCE RLS) — defence in depth beyond app checks.
- **Observability** — activity/audit logs, execution logs, per-step traces, and log-retention.
- **Async & scheduled work** — a service bus for bursty generation/execution and cron-driven schedules.
- **Release flow** — a staging → production promotion path (owned by ASRP), with the Python service scaled independently of the transactional SaaS.

**RU:**

- **Изоляция на уровне БД** (FORCE RLS) — защита в глубину сверх проверок приложения.
- **Наблюдаемость** — журналы активности/аудита, исполнения, трассировки по шагам, хранение логов.
- **Асинхронная и плановая работа** — шина сообщений для пульсирующей генерации/исполнения и расписания на cron.
- **Процесс релиза** — путь staging → production (владелец — ASRP), Python-сервис масштабируется независимо от транзакционного SaaS.

## 9. Metrics / Метрики

**EN:**

| Metric | Value |
| --- | --- |
| Deployment channels per agent | 3 (web / Outlook / email) |
| Agent authoring from prose | ~1 min (target) |
| Contribution (both core repos) | #1, ~45% of commits |
| Tenant isolation | PostgreSQL FORCE RLS + JWT tenant context |

**RU:**

| Метрика | Значение |
| --- | --- |
| Каналов развёртывания на агента | 3 (web / Outlook / email) |
| Авторинг агента из прозы | ~1 мин (цель) |
| Вклад (оба ключевых репозитория) | №1, ~45% коммитов |
| Изоляция тенантов | PostgreSQL FORCE RLS + JWT-контекст тенанта |

## 10. Status & roadmap / Статус и планы

**EN:**

**Status: production, active development.** The platform is a hosted multi-tenant SaaS (invite-only). Direction of travel: broader channel coverage, richer authoring, and deeper analytics. The agent-developer infrastructure underneath — the SDK/runtime contract that agents are built against — is a separate line of work, covered in [Cogit Agent SDK/Runtime](../cogit-agent-sdk-runtime/).

**RU:**

**Статус: продакшн, активная разработка.** Платформа — хостируемый мультитенантный SaaS (только по инвайтам). Направление развития: более широкое покрытие каналов, более богатый авторинг и глубокая аналитика. Агент-разработческая инфраструктура под ней — контракт SDK/рантайма, под который пишутся агенты, — отдельное направление работ, описанное в [Cogit Agent SDK/Runtime](../cogit-agent-sdk-runtime/).

## 11. What ASRP delivered / Что реализовал ASRP

**EN:**

ASRP was the #1 contributor (~45% of commits) across both core repositories: the multi-tenant NestJS backend (tenant isolation, agents/tools/data-sources/deployments, the email-processing pipeline), the React admin dashboard, and the agent-deployment layer that fans one definition out to the widget, Outlook add-in, and email processor. ASRP also owned the staging → production release flow.

**RU:**

ASRP была контрибьютором №1 (~45% коммитов) в обоих ключевых репозиториях: мультитенантный бэкенд на NestJS (изоляция тенантов, агенты/инструменты/источники данных/развёртывания, пайплайн обработки почты), админ-панель на React и слой развёртывания агентов, разводящий одно определение в виджет, надстройку Outlook и обработчик почты. ASRP также владел процессом релиза staging → production.

## 12. See it and try it / Посмотреть и попробовать

**EN:**

Three screen recordings of **Cogit** walk the core flows (recorded on a dev environment; presenter is ASRP):

> [![Cogit — AI-organizations dashboard — click to play](../../demos/cogit-ai-organizations-overview/cogit-ai-organizations-overview.poster.jpg)](../../demos/cogit-ai-organizations-overview/)
>
> **Dashboard / overview** — the AI-organizations console: active agents, request volume, and per-agent success rates.

> [![Creating an agent via the router agent — click to play](../../demos/cogit-create-agent-router/cogit-create-agent-router.poster.jpg)](../../demos/cogit-create-agent-router/)
>
> **Create an agent (router agent)** — describe an agent in plain language; the router agent drafts a validated, deployable configuration.

> [![Creating and testing 50 agents — click to play](../../demos/cogit-50-agents-test/cogit-50-agents-test.poster.jpg)](../../demos/cogit-50-agents-test/)
>
> **Scale test** — creating and exercising 50 agents to check creation throughput and performance.

The platform is a hosted multi-tenant SaaS (invite-only), so there is no anonymous public login and the source repositories are private. Deeper implementation detail is available on request.

**RU:**

Три экранные записи **Cogit** проходят по основным сценариям (записаны на dev-окружении; на записи — ASRP):

> [![Cogit — панель AI-организаций — нажмите для воспроизведения](../../demos/cogit-ai-organizations-overview/cogit-ai-organizations-overview.poster.jpg)](../../demos/cogit-ai-organizations-overview/)
>
> **Панель / обзор** — консоль AI-организаций: активные агенты, объём запросов и success rate по каждому агенту.

> [![Создание агента через router-агента — нажмите для воспроизведения](../../demos/cogit-create-agent-router/cogit-create-agent-router.poster.jpg)](../../demos/cogit-create-agent-router/)
>
> **Создание агента (router-агент)** — агент описывается на естественном языке; router-агент собирает провалидированную, готовую к развёртыванию конфигурацию.

> [![Создание и тест 50 агентов — нажмите для воспроизведения](../../demos/cogit-50-agents-test/cogit-50-agents-test.poster.jpg)](../../demos/cogit-50-agents-test/)
>
> **Нагрузочный тест** — создание и прогон 50 агентов для проверки пропускной способности и производительности.

Платформа — хостируемый мультитенантный SaaS (только по инвайтам), поэтому анонимного публичного входа нет, а исходные репозитории приватны. Более глубокие детали реализации — по запросу.

## 13. FAQ (for client conversations) / FAQ (для разговоров с клиентами)

**EN:**

- **Is this a single-tenant or multi-tenant system?** Multi-tenant, with isolation enforced at the database via row-level security and a per-request tenant context from the JWT.
- **Do operators need to code?** No — an agent is described in plain language and the platform assembles a validated, deployable configuration.
- **How is one agent used across channels?** An agent is defined once and executed against the Python service from three surfaces: website widget, Outlook add-in, and email processor.
- **Which models does it use?** Google's Gemini (via Vertex AI) and Anthropic's Claude (via LiteLLM), behind an explicit model allow-list.
- **What is the platform called?** **Cogit.** Implementation specifics (endpoints, credentials, tenant data) are still omitted; deeper detail is available on request.

**RU:**

- **Это одно- или мультитенантная система?** Мультитенантная, изоляция обеспечивается на уровне базы данных через row-level security и контекст тенанта из JWT на каждый запрос.
- **Нужно ли операторам программировать?** Нет — агент описывается на естественном языке, а платформа собирает провалидированную, готовую к развёртыванию конфигурацию.
- **Как один агент используется в разных каналах?** Агент описывается один раз и исполняется через Python-сервис с трёх поверхностей: виджет сайта, надстройка Outlook и обработчик почты.
- **Какие модели используются?** Gemini от Google (через Vertex AI) и Claude от Anthropic (через LiteLLM) за явным allow-list моделей.
- **Как называется платформа?** **Cogit.** Детали реализации (эндпоинты, креды, данные тенантов) по-прежнему опущены; более глубокие детали — по запросу.

## 14. Related reading / Публикации

**EN:**

ASRP's public writing on building and scaling AI-agent systems, covering the same problem space as this platform:

1. [«Building AI-Agent Infrastructure: Three Paths from Chaos to Scalable Systems»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/postroenie-infrastruktury-ai-agentov-tri-puti-ot-haosa-k-masshtabiruemym-sistemam/README.md) (RU) — turning one large AI monorepo into a structured ecosystem of agents, tools, and registries — the same underlying problem this platform's multi-tenant agent deployment solves
2. [«My Personal Exam: How I Built an MVP LLM Agent on Google ADK»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/my-personal-exam-how-i-built-an-mvp-llm-agent-on-google-adk/README.md) — shipping a first working LLM agent end to end
3. [«Google ADK and "Startup Technical Guide: AI Agents": how Google is redefining the way AI agents are built»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/google-adk-and-startup-technical-guide-ai-agents/README.md) — agent architecture across ADK, MCP, Vertex, and A2A
4. [«How to Integrate Google ADK with a Custom Interface»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/how-to-integrate-google-adk-with-a-custom-interface-a-step-by-step-guide-with-examples/README.md) — session management, FastAPI, and deployment for wiring an agent framework into a custom UI, parallel to this platform's own Python agent-authoring service + admin dashboard

**RU:**

Публичные материалы ASRP о построении и масштабировании систем ИИ-агентов, покрывающие то же пространство задач, что и эта платформа:

1. [«Построение инфраструктуры AI-агентов: три пути от хаоса к масштабируемым системам»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/postroenie-infrastruktury-ai-agentov-tri-puti-ot-haosa-k-masshtabiruemym-sistemam/README.md) — превращение одного большого AI-монорепозитория в структурированную экосистему агентов, инструментов и реестров — та же задача, которую для мультитенантного развёртывания агентов решает эта платформа
2. [«My Personal Exam: How I Built an MVP LLM Agent on Google ADK»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/my-personal-exam-how-i-built-an-mvp-llm-agent-on-google-adk/README.md) (EN) — как был выпущен первый рабочий LLM-агент от начала до конца
3. [«Google ADK and "Startup Technical Guide: AI Agents"»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/google-adk-and-startup-technical-guide-ai-agents/README.md) (EN) — архитектура агентов на стыке ADK, MCP, Vertex и A2A
4. [«How to Integrate Google ADK with a Custom Interface»](https://github.com/AdvancedScientificResearchProjects/arcanum12th-documents/blob/main/documents/how-to-integrate-google-adk-with-a-custom-interface-a-step-by-step-guide-with-examples/README.md) (EN) — управление сессиями, FastAPI и деплой при встраивании agent-фреймворка в кастомный UI — параллель с собственным Python-сервисом авторинга агентов и админ-панелью этой платформы

---

**EN:**

*Client-engagement case study prepared by ASRP, describing work delivered for Cogit. Implementation identifiers, endpoints, credentials, and tenant data are excluded; capability-level detail only. Deeper detail is available on request.*

**RU:**

*Кейс клиентского проекта, подготовленный ASRP; описывает работу, выполненную для Cogit. Идентификаторы реализации, эндпоинты, учётные данные и данные тенантов исключены; приведены только детали уровня возможностей. Более глубокие детали — по запросу.*
