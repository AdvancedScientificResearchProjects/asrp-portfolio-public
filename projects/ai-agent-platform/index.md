# Multi-Tenant AI-Agent Platform / Мультитенантная платформа ИИ-агентов

**Delivered by:** ASRP · **Role:** Top contributor by commits (~45%) across core repositories; core engineering across the backend, agent-deployment layer, email pipeline, observability, and agent contract · **Engagement type:** Contract · **Domain:** Multi-tenant SaaS for business AI agents

**Реализовано:** ASRP · **Роль:** Топ-контрибьютор по коммитам (~45%) в основных репозиториях; основная разработка бэкенда, слоя развёртывания агентов, email-пайплайна, наблюдаемости и контракта агента · **Тип сотрудничества:** Контракт · **Домен:** Мультитенантный SaaS для бизнес-ИИ-агентов

**EN:**

> **Anonymized case study.** Neither the client, its industry, nor the product is named. This page
> states a class of problem and the engineering approach ASRP applies to it. It does not describe the
> state, defects, or internal detail of any particular system: implementation specifics, data models,
> identifiers, source, operational history, commercial outcomes, and recordings are all excluded.

**RU:**

> **Анонимизированный кейс.** Ни клиент, ни его отрасль, ни продукт не названы. Страница излагает
> класс задач и инженерный подход, который применяет к нему ASRP. Она не описывает состояние, дефекты
> или внутреннее устройство какой-либо конкретной системы: детали реализации, модели данных,
> идентификаторы, исходный код, эксплуатационная история, коммерческие результаты и записи экрана
> исключены.

---

## 1. Executive summary / Краткое резюме

**EN:**

A **multi-tenant SaaS platform for building and running AI agents**. A business operator describes an
agent in plain language — its purpose, instructions, tools, knowledge — and the platform turns that
description into a configured, deployable agent, which then runs across several customer-facing
channels: an embeddable website chat widget, an add-in inside the user's mail client, and an
autonomous email processor that works with no human in the loop. The operator never writes code.

The engineering through-line: for prose to become a deployed agent, an agent has to stop being a
deployment artifact and become data with an explicit contract — something the platform can store,
query, compose, isolate per tenant, and reason about without running it.

**RU:**

**Мультитенантная SaaS-платформа для создания и работы ИИ-агентов.** Бизнес-оператор описывает
агента на естественном языке — назначение, инструкции, инструменты, знания, — а платформа
превращает это описание в настроенного, готового к развёртыванию агента, который затем работает
сразу в нескольких клиентских каналах: встраиваемом чат-виджете для сайта, надстройке внутри
почтового клиента и автономном обработчике почты, работающем без человека в цикле. Оператору не
нужно писать код.

Сквозная инженерная линия: чтобы проза стала развёрнутым агентом, агент должен перестать быть
артефактом деплоя и стать данными с явным контрактом — тем, что платформа умеет хранить, находить
запросом, компоновать, изолировать по арендатору и о чём умеет рассуждать, не запуская его.

## 2. Problem / Задача

**EN:**

The product thesis: **small and mid-sized businesses want AI agents doing real back-office work —
triaging email, reading documents, answering website visitors — but they can't staff an ML team and
shouldn't have to.** The answer is an operator-facing control plane: describe the job in prose, get a
working agent, deploy it in one click to wherever the work arrives.

Without such a platform, standing up one agent means bespoke prompt engineering, a custom integration
per channel, and a hand-rolled tenant and permissions layer for every customer. The objective was a
**single product** in which agent definition, knowledge ingestion, tool wiring, tenant isolation and
multi-channel deployment are first-class, reusable primitives — so that onboarding a new business is
configuration rather than a new project.

**RU:**

Тезис продукта: **малому и среднему бизнесу нужны ИИ-агенты, выполняющие реальную бэк-офисную работу
— сортировку почты, чтение документов, ответы посетителям сайта, — но они не могут и не должны быть
обязаны содержать ML-команду.** Ответ — панель управления, обращённая к оператору: опиши задачу
прозой, получи рабочего агента, разверни одним кликом туда, куда приходит работа.

Без такой платформы развёртывание одного агента означает кастомный prompt engineering, отдельную
интеграцию под каждый канал и самодельный слой арендаторов и прав для каждого клиента. Цель —
**единый продукт**, где определение агента, приём знаний, подключение инструментов, изоляция
арендаторов и мультиканальное развёртывание являются полноценными переиспользуемыми примитивами, так
что подключение нового бизнеса становится настройкой, а не отдельным проектом.

## 3. What was built / Что было реализовано

**EN:**

- **Multi-tenant control plane** — tenants, invite-only users, roles and statuses, and per-tenant
  data isolation enforced at the storage layer, with tenant context carried on every request.
- **Agent builder** — a guided wizard and a detail workspace (prompt, configuration, templates,
  schedules, sub-agents, relations) plus a live playground, all scoped to a tenant.
- **Natural-language agent authoring** — a meta-agent that decomposes a plain-text brief and
  dispatches specialized sub-makers into a full, validated configuration the platform can deploy.
- **Knowledge and retrieval** — file-based sources ingested and indexed, each chunk tenant-tagged,
  attachable to any agent for grounded answers.
- **Three deployment channels from one agent** — an embeddable website chat widget with a
  per-tenant branding designer, a mail-client add-in, and an autonomous email agent.
- **Email processing pipeline** — stateful, retryable inbound handling with per-tenant dynamic
  classification and a source-agnostic case model for tracked work items.
- **Tool integrations and secrets** — a typed tool registry with per-agent, per-tenant encrypted
  secrets.
- **Operational surface** — activity and audit logs, execution logs with per-step traces, scheduled
  work, live updates over websockets, log retention, and a documented API.
- **The agent contract** — an explicit, machine-readable definition of what an agent is.

**RU:**

- **Мультитенантный control plane** — арендаторы, пользователи только по приглашениям, роли и
  статусы, изоляция данных по арендатору на уровне хранилища, контекст арендатора на каждом запросе.
- **Конструктор агентов** — пошаговый визард и рабочее пространство деталей (промпт, конфигурация,
  шаблоны, расписания, суб-агенты, связи) плюс живая песочница — всё в пределах одного арендатора.
- **Авторинг агента на естественном языке** — мета-агент, разбирающий текстовое ТЗ и делегирующий
  специализированным суб-мейкерам сборку полной провалидированной конфигурации.
- **Знания и retrieval** — файловые источники, индексируемые с пометкой арендатора на каждом чанке,
  подключаются к любому агенту.
- **Три канала развёртывания из одного агента** — встраиваемый чат-виджет с конструктором брендинга
  по арендаторам, надстройка почтового клиента и автономный почтовый агент.
- **Пайплайн обработки почты** — обработка входящих с состоянием и повторами, динамическая
  классификация по арендатору и независимая от источника модель кейса.
- **Интеграция инструментов и секреты** — типизированный реестр инструментов с шифрованными
  секретами на уровне агент/арендатор.
- **Эксплуатационная поверхность** — журналы активности и аудита, журналы исполнения с
  трассировками по шагам, планировщик, живые обновления по websocket, хранение логов,
  документированный API.
- **Контракт агента** — явное машиночитаемое определение того, что такое агент.

## 4. What ASRP delivered / Что реализовал ASRP

**EN:**

ASRP was the top contributor by commits (~45%) across the platform's core repositories and delivered
core engineering across the multi-tenant backend, operator dashboard, agent-deployment layer, email
pipeline, execution observability, and agent contract. ASRP also owned the staging → production
release flow and contributed the written architecture-decision practice.

**RU:**

ASRP была топ-контрибьютором по коммитам (~45%) в основных репозиториях платформы и выполнила
основную инженерную работу по мультитенантному бэкенду, панели оператора, слою развёртывания
агентов, email-пайплайну, наблюдаемости исполнения и контракту агента. ASRP также вела процесс
релиза staging → production и привнесла практику письменной фиксации архитектурных решений.

---

**EN:**

To discuss this work: **info@asrp.tech**

**RU:**

Обсудить эту работу: **info@asrp.tech**
