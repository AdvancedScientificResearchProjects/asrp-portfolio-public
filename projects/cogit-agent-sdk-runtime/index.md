# Cogit Agent SDK/Runtime — the contract between the SDK and the agent runtime / Cogit Agent SDK/Runtime — контракт между SDK и рантаймом агентов

**Delivered by:** ASRP · **Role:** SDK/Runtime contract architecture, decision log, manifest and capabilities proposals, security fixes · **Engagement type:** Contract · **Domain:** Infrastructure for AI-agent developers
**Реализовано:** ASRP · **Роль:** Архитектура контракта SDK/Runtime, decision log, предложения по манифесту и capabilities, security-фиксы · **Тип сотрудничества:** Контракт · **Домен:** Инфраструктура для разработчиков ИИ-агентов

**EN:** This is the next milestone in the engine behind a no-code platform for business AI agents: turning primitives that grew inside the product into an explicit contract between an SDK that owns the agent loop and a runtime that hosts it. The case describes the architecture of that contract — and the parts of it that run in production today, from tool-call budgets to a security fix in the human-approval flow.

**RU:** Это следующая веха развития движка за no-code платформой бизнес-ИИ-агентов: превращение примитивов, выросших внутри продукта, в явный контракт между SDK, которому принадлежит агентный цикл, и рантаймом, который его хостит. Кейс описывает архитектуру этого контракта — и те его части, которые работают в продакшне сегодня, от бюджета вызовов инструментов до security-фикса в flow одобрения человеком.

## Quick Navigation / Быстрая навигация

**EN:**

| Section | Description |
| --- | --- |
| [1. Executive summary](#1-executive-summary--краткое-резюме) | What this work is, why it exists, and what runs today |
| [2. Why a separate SDK is even needed](#2-why-a-separate-sdk-is-even-needed--зачем-вообще-нужен-отдельный-sdk) | The problem in plain terms |
| [3. Three ideas the contract stands on](#3-three-ideas-the-contract-stands-on--три-идеи-на-которых-стоит-контракт) | agent-as-contract · a single agent loop · one owner per concern |
| [4. Backstory: Registry, BaseAgent, and the emergence of the ADR process](#4-backstory-registry-baseagent-and-the-emergence-of-the-adr-process--предыстория-registry-baseagent-и-появление-adr-процесса) | October 2025 — February 2026: where the idea of a contract comes from |
| [5. What the contract defines](#5-what-the-contract-defines--что-определяет-контракт) | Decision log D1–D6, the capabilities service, Proposals 008/010/011/012, ARCHITECTURE-ASSESSMENT |
| [6. Architecture](#6-architecture--архитектура) | SDK, Runtime, Template, Core and the direction of the contract |
| [7. Engineering deep-dives](#7-engineering-deep-dives--инженерные-разборы) | Context Envelope ownership, approval TOCTOU, duplicated migration |
| [8. Technology stack](#8-technology-stack--технологический-стек) | What it's built on |
| [9. Data and interfaces](#9-data-and-interfaces--данные-и-интерфейсы) | The manifest, the context envelope, the exchange surface |
| [10. What runs in production today](#10-what-runs-in-production-today--что-работает-в-продакшне-сегодня) | Shipped mechanics that protect execution |
| [11. Metrics](#11-metrics--метрики) | Measured figures |
| [12. Status and roadmap](#12-status-and-roadmap--статус-и-планы) | Where this stands and what comes next |
| [13. What ASRP delivered](#13-what-asrp-delivered--что-реализовал-asrp) | Scope of responsibility |
| [14. Takeaways](#14-takeaways--выводы) | What this case demonstrates |
| [15. FAQ (for client conversations)](#15-faq-for-client-conversations--faq-для-разговоров-с-клиентами) | Quick answers for stakeholders |

**RU:**

| Раздел | Описание |
| --- | --- |
| [Краткое резюме](#1-executive-summary--краткое-резюме) | Что это за работа, зачем она нужна и что работает сегодня |
| [Зачем вообще нужен отдельный SDK](#2-why-a-separate-sdk-is-even-needed--зачем-вообще-нужен-отдельный-sdk) | Проблема на пальцах |
| [Три идеи, на которых стоит контракт](#3-three-ideas-the-contract-stands-on--три-идеи-на-которых-стоит-контракт) | agent-as-contract · единственный агентный цикл · один владелец на заботу |
| [Предыстория: Registry, BaseAgent и появление ADR-процесса](#4-backstory-registry-baseagent-and-the-emergence-of-the-adr-process--предыстория-registry-baseagent-и-появление-adr-процесса) | Октябрь 2025 — февраль 2026: откуда растёт идея контракта |
| [Что определяет контракт](#5-what-the-contract-defines--что-определяет-контракт) | Decision log D1–D6, capabilities service, Proposal 008/010/011/012, ARCHITECTURE-ASSESSMENT |
| [Архитектура](#6-architecture--архитектура) | SDK, Runtime, Template, Core и направление контракта |
| [Инженерные разборы](#7-engineering-deep-dives--инженерные-разборы) | Владение Context Envelope, TOCTOU в approval, дублирующаяся миграция |
| [Технологический стек](#8-technology-stack--технологический-стек) | На чём построено |
| [Данные и интерфейсы](#9-data-and-interfaces--данные-и-интерфейсы) | Манифест, конверт контекста, поверхность обмена |
| [Что работает в продакшне сегодня](#10-what-runs-in-production-today--что-работает-в-продакшне-сегодня) | Отгруженная механика, защищающая исполнение |
| [Метрики](#11-metrics--метрики) | Измеренные показатели |
| [Статус и планы](#12-status-and-roadmap--статус-и-планы) | Где это находится и что дальше |
| [Что реализовал ASRP](#13-what-asrp-delivered--что-реализовал-asrp) | Объём ответственности |
| [Выводы](#14-takeaways--выводы) | Что этот кейс демонстрирует |
| [FAQ (для разговоров с клиентами)](#15-faq-for-client-conversations--faq-для-разговоров-с-клиентами) | Быстрые ответы для стейкхолдеров |

---

## 1. Executive summary / Краткое резюме

**EN:**

**What this is.** A line of work answering one engineering question: *how do you build, host, and ship a single business AI agent so that the hundredth agent resembles the first?* The answer is a set of four cooperating repositories (`cogit-core`, `cogit-agent-sdk`, `cogit-runtime`, `cogit-agent-template`), where every concern has exactly one owner: the SDK owns the agent loop and the exchange format, the runtime owns hosting and the HTTP surface, the template is the worked example of how the first two fit together, and `cogit-core` holds the canonical specs and the decision log.

**Why.** The product (Cogit SaaS) lets a business operator assemble an agent with no code. But underneath every such agent, someone still has to build the primitives: the "model → tool → model" loop, the tool-invocation protocol, the format for passing context, the mechanics of human approval. If every agent reinvents these primitives from scratch, the platform turns into a set of incompatible one-off contraptions — and it doesn't break at the first agent's launch, it breaks at the tenth.

**How.** A formal decision log D1–D6; specifications for the Context Envelope, the tool-call budget, and loop-hook composition; a proposal for a **capabilities service** — so an agent declares its capabilities right in its manifest, instead of having them described somewhere else; a series of design proposals (Proposal 008/010/011/012), each checked against the actual code of client agents rather than their README.

**What runs today.** Four things from this line of work protect real execution in production:

- **A TOCTOU fix in the human-approval flow** — the ability to approve payload A and execute payload B ("bait-and-switch payload substitution") was found, closed, and covered by an explicit three-scenario test plan (see 7.2). This is the security core of the case.
- **Tool-call-budget enforcement in the agent loop** — an agent cannot run away into an unbounded series of tool calls.
- **The function-registry loader** (Proposal 010) — one way for every agent to declare and load its domain functions.
- **Manifest annotations `requires_approval` / `exposed_as_tool`** — the working half of the capabilities idea: whether an action needs a human, and whether the model may see it as a tool, became properties of a declaration instead of decisions buried in code.

**RU:**

**Что это.** Линия работ, отвечающая на один инженерный вопрос: *как построить, захостить и выпустить одного бизнес-ИИ-агента так, чтобы сотый агент был похож на первого?* Ответ — набор из четырёх взаимодействующих репозиториев (`cogit-core`, `cogit-agent-sdk`, `cogit-runtime`, `cogit-agent-template`), где у каждой заботы есть ровно один владелец: SDK владеет агентным циклом и форматом обмена, рантайм — хостингом и HTTP-поверхностью, шаблон — примером того, как первые два стыкуются, а `cogit-core` — каноническими спецификациями и decision log.

**Зачем.** Продукт (Cogit SaaS) позволяет бизнес-оператору собрать агента без кода. Но под каждым таким агентом кто-то должен построить примитивы: цикл «модель → инструмент → модель», протокол вызова инструментов, формат передачи контекста, механику одобрений человеком. Если эти примитивы каждый агент изобретает заново, платформа превращается в набор несовместимых одноразовых поделок — и ломается не в момент запуска первого агента, а на десятом.

**Как.** Формальный decision log D1–D6, спецификации Context Envelope, бюджета вызовов инструментов и композиции хуков цикла; предложение **capabilities service** — чтобы агент декларировал свои возможности прямо в манифесте, а не был описан где-то ещё; серия проектных предложений (Proposal 008/010/011/012), каждое проверенное против реального кода клиентских агентов, а не против их README.

**Что работает сегодня.** Четыре вещи из этой линии защищают реальное исполнение в продакшне:

- **Фикс TOCTOU в flow одобрения человеком** — возможность одобрить payload A, а исполнить payload B («bait-and-switch payload substitution») найдена, закрыта и покрыта явным тест-планом из трёх сценариев (см. 7.2). Это security-ядро кейса.
- **Enforcement бюджета вызовов инструментов в агентном цикле** — агент не может уйти в неограниченную серию вызовов инструментов.
- **Загрузчик function-registry** (Proposal 010) — единый для всех агентов способ объявить и подгрузить свои доменные функции.
- **Манифестные аннотации `requires_approval` / `exposed_as_tool`** — работающая половина идеи capabilities: требует ли действие человека и видит ли его модель как инструмент, стало свойством декларации, а не решением, спрятанным в коде.

## 2. Why a separate SDK is even needed / Зачем вообще нужен отдельный SDK

**EN:**

The most common question about this line of work: if the product can already create agents, why put another SDK on top of it? The answer becomes obvious once you look at two different levels of the same system.

**The operator level.** Cogit SaaS is a platform where a business user describes an agent in words, clicks, and settings. They don't write code. They say: "this agent reads incoming invoices, pulls out the amounts, and sends them for approval." All they need is an interface.

**The primitives level.** Underneath that interface, someone has to implement the actual mechanism. An agent isn't a text prompt. It's a working loop: the model gets a task and a history, decides to call a tool, the tool returns a result, the result goes back into the model, and so on until completion. Around that loop sits the scaffolding: how to package the execution context so it survives a network hop between services; how many tool calls to allow before stopping the agent; how to pause a dangerous action and wait for a human; how to expose a step log and the run's cost.

While there's only one agent, this scaffolding gets written alongside it and everything works. The problem shows up at the third or fourth agent — especially once some of them live in separate repositories because a client needs a separate deployment.

**What breaks without a shared layer.** First: every new agent reimplements the loop from scratch, slightly differently — and behaves slightly differently under the same settings. Second: the exchange format between the two sides stops staying in sync — one side changes the encoding, the other finds out from a production error. Third, and most expensive: without a shared SDK, every client deployment costs a fork, and a fork duplicates not just code but bugs too — a fix has to be applied in N places, and it gets forgotten in one of them.

This isn't a hypothesis. While migrating a client invoice-processing agent onto a new runtime, it turned out that **two different repositories were independently and in parallel solving the exact same migration task**, unaware of each other. That's the cost of not having a contract, measured in person-weeks.

A separate SDK exists precisely so that this layer gets written once, belongs to one place, and is mandatory to use. Not because "it's cleaner," but because the alternative is a support cost that grows linearly with the number of agents.

**RU:**

Самый частый вопрос к этой линии работ: если продукт уже умеет создавать агентов, зачем поверх него ещё какой-то SDK? Ответ становится очевидным, если посмотреть на два разных уровня одной системы.

**Уровень оператора.** Cogit SaaS — платформа, где бизнес-пользователь описывает агента словами, кликами и настройками. Он не пишет код. Он говорит: «этот агент читает входящие счета, вытаскивает суммы и отправляет на согласование». Всё, что ему нужно, — интерфейс.

**Уровень примитивов.** Под этим интерфейсом кто-то должен реализовать сам механизм. Агент — это не текстовый промпт. Это работающий цикл: модель получает задачу и историю, решает вызвать инструмент, инструмент возвращает результат, результат снова уходит в модель, и так до завершения. Вокруг цикла — обвязка: во что упаковать контекст выполнения, чтобы он пережил сетевой хоп между сервисами; сколько вызовов инструментов разрешить, прежде чем остановить агента; как поставить на паузу опасное действие и дождаться человека; как отдать наружу лог шагов и стоимость прогона.

Пока агент один, эту обвязку пишут заодно с ним, и всё работает. Проблема появляется на третьем-четвёртом агенте — особенно когда часть из них живёт в отдельных репозиториях, потому что у клиента отдельный деплой.

**Что ломается без общего слоя.** Первое: каждый новый агент воспроизводит цикл заново, немного по-своему — и ведёт себя немного иначе при одних и тех же настройках. Второе: формат обмена между сторонами перестаёт быть согласованным — одна сторона меняет кодировку, вторая узнаёт об этом из продакшн-ошибки. Третье, самое дорогое: без общего SDK каждое клиентское развёртывание стоит форка, а форк дублирует не только код, но и баги — исправление приходится вносить в N мест, и в одном из них о нём забывают.

Это не гипотеза. При миграции клиентского агента обработки счетов на новый рантайм обнаружилось, что **два разных репозитория параллельно и независимо решали одну и ту же задачу миграции**, не зная друг о друге. Это и есть цена отсутствия контракта, посчитанная в человеко-неделях.

Отдельный SDK нужен ровно затем, чтобы этот слой был написан один раз, принадлежал одному месту и был обязателен к использованию. Не потому что «так красивее», а потому что альтернатива — линейный рост стоимости поддержки от числа агентов.

## 3. Three ideas the contract stands on / Три идеи, на которых стоит контракт

### 3.1. Agent-as-contract

**EN:**

When agents are assembled by a generation pipeline (`AgentMaker → ConfigMaker → InstructionMaker`, as it was before), "what an agent is" exists only as the output of that pipeline's work. There's no place you can point to and say: here is the context format, here is the boundary of the SDK's responsibility, here is the boundary of the runtime's, here is the list of what this agent can do.

**Agent-as-contract** is the shift from "an agent is a byproduct of generation" to "an agent is an object with an explicit, recorded, machine-readable contract." In practice this means: an agent has a manifest (`cogit.yaml`) that declaratively lists its actions and their properties (whether an action is risky, whether it's idempotent, whether it requires human approval, whether it's exposed to the model as a tool), its pipelines, and its runtime configuration. Everything the platform needs to know about an agent in order to make a decision about it can be read from this file — **without running the agent**.

The value here isn't decorative. A contract is something you can check in CI, diff between versions, show in the UI, and point to in a dispute over whose side broke.

**RU:**

Когда агенты собираются конвейером генерации (`AgentMaker → ConfigMaker → InstructionMaker`, как это было до), «что такое агент» существует только как результат работы конвейера. Нет места, куда можно посмотреть и сказать: вот формат контекста, вот граница ответственности SDK, вот граница рантайма, вот перечень того, что этот агент умеет.

**Agent-as-contract** — это переход от «агент есть побочный продукт генерации» к «агент есть объект с явным, записанным, машиночитаемым контрактом». Практически это значит: у агента есть манифест (`cogit.yaml`), в котором декларативно перечислены его действия, их свойства (рискованное ли действие, идемпотентное ли, требует ли одобрения человеком, доступно ли модели как инструмент), его pipelines и его конфигурация рантайма. Всё, что платформе нужно знать об агенте, чтобы принять решение о нём, читается из этого файла — **без запуска агента**.

Ценность здесь не декоративная. Контракт — это то, что можно проверить в CI, сравнить между версиями, показать в интерфейсе и на что можно сослаться в споре о том, чья сторона сломалась.

### 3.2. Exactly one agent loop / Ровно один агентный цикл

**EN:**

The single most load-bearing invariant of the entire line of work: **the LLM→tool→LLM agent loop lives in exactly one place — the SDK.** The runtime *hosts* it, it doesn't rewrite it. The template *uses* it, it doesn't fork it.

This is a deliberate architectural decision, not an accident of implementation, and it has a price: the SDK becomes a mandatory dependency, and any change to the loop touches everyone. In exchange, you get three things that are otherwise unreachable:

- **Predictable behavior.** Every agent stops by the same rules, retries steps by the same logic, and logs the same way. An incident review for one agent applies to all of them.
- **No way to bypass the guardrails.** This is where decision D2 comes from — *every* LLM call goes through the loop engine, no exceptions. If a direct path to the model existed alongside the loop, the tool-call budget, determinism, and hooks would turn into a recommendation — something you could simply not use. The "single entry point" invariant is what makes the budget a real constraint rather than an optional setting.
- **Mechanical verifiability.** The "exactly one loop" invariant is enforced by a CI gate: the build fails if a second loop appears anywhere in the codebase. A rule that survives only on a verbal agreement lasts until the first deadline; a rule that fails the build lasts longer.

**RU:**

Самый несущий инвариант всей линии: **агентный цикл LLM→tool→LLM живёт ровно в одном месте — в SDK.** Рантайм его *хостит*, а не переписывает. Шаблон его *использует*, а не форкает.

Это осознанное архитектурное решение, а не случайность реализации, и у него есть цена: SDK становится обязательной зависимостью, а любое изменение цикла затрагивает всех. Взамен получаем три вещи, которые иначе недостижимы:

- **Предсказуемость поведения.** Все агенты останавливаются по одним и тем же правилам, повторяют шаги по одной и той же логике и логируют одинаково. Разбор инцидента одного агента применим ко всем.
- **Невозможность обойти защиту.** Отсюда решение D2 — *все* вызовы LLM идут только через loop engine. Если бы существовал прямой путь к модели в обход цикла, то бюджет вызовов инструментов, детерминированность и хуки превращались бы в рекомендацию: их можно было бы просто не использовать. Инвариант «единственный вход» — это то, что делает бюджет реальным ограничением, а не настройкой по желанию.
- **Механическая проверяемость.** Инвариант «цикл ровно один» проверяется CI-гейтом: сборка падает, если в кодовой базе появляется второй цикл. Правило, которое держится только на договорённости, живёт до первого дедлайна; правило, которое валит билд, живёт дольше.

### 3.3. One owner per concern, guaranteed by CI / Один владелец на заботу, с гарантией через CI

**EN:**

A generalization of the previous point, and the core design rule for the whole line of work: **every concern has exactly one owner, and that's enforced by automation.**

- One loop — a CI gate fails the build if a second one appears.
- One exchange contract — the runtime's generated OpenAPI spec is checked against a JSON-Schema export from the SDK's types, so the HTTP surface can't silently drift from the types.
- One owner of the context format — the `x-cogit-context` codec (encode/decode, headers) belongs to the SDK entirely; the runtime shouldn't know anything about the format beyond what the SDK gives it.
- One place for domain vocabulary — a CI gate rejects domain-specific words in the runtime's source code: the runtime is generic hosting, everything business-specific belongs to the agent.

This isn't solving "make one agent work" — it's solving "keep the platform coherent as it grows."

**RU:**

Обобщение предыдущего пункта и основное правило дизайна всей линии: **у каждой заботы ровно один владелец, и это проверяется автоматикой.**

- Один цикл — CI-гейт валит сборку, если появляется второй.
- Один контракт обмена — сгенерированный OpenAPI рантайма сверяется с экспортом JSON-Schema из типов SDK, поэтому HTTP-поверхность не может тихо разойтись с типами.
- Один владелец формата контекста — кодек `x-cogit-context` (encode/decode, заголовки) принадлежит SDK целиком; рантайм не должен знать о формате ничего сверх того, что даёт SDK.
- Одно место для доменного словаря — CI-гейт отклоняет доменные слова в исходниках рантайма: рантайм это generic-хостинг, всё бизнес-специфичное принадлежит агенту.

Решается не задача «заставить одного агента заработать», а задача «сохранить платформу связной по мере роста».

## 4. Backstory: Registry, BaseAgent, and the emergence of the ADR process / Предыстория: Registry, BaseAgent и появление ADR-процесса

**EN:**

The idea of a contract didn't appear in July 2026. It rests on several pillars.

**The Registry system (October 2025).** `BaseRegistry → ToolRegistry, AgentRegistry` — a manifest-first design: a YAML manifest plus lazy loading via `importlib`, semver for versions, compatibility checks, a multi-level cache, a tenant-scoped registry cache (`available_agents_{tenant_id}.yaml`), and `transfer_to_agent` for sub-agent chains. The registry's key idea: **you can learn about an agent or tool from its declaration, without importing or running it.** This is exactly the idea the capabilities-service proposal will later grow out of (see 5.2).

In parallel, `BaseAgent` collapsed duplicated custom-agent logic into a shared base class: **−1889 / −1138 lines** across two PRs. From the same period's practice: a singleton pattern (`get_instance()`) was first removed as an antipattern, then pragmatically brought back once it turned out to be needed. That's also part of the honest story: not every "correct" decision survives contact with the code.

**ADR-001 and the ADR process itself.** A document about storing tools in the database recorded a taxonomy of tools (physical Python code / a package like LangChain or Firecrawl / remote MCP / REST), an `agents_tools` pivot table, a separate `tools_secrets` table, and an `is_private_config` flag. Separating configuration from secrets here is a matter of principle: a tool's configuration can be visible to the operator and logged, a secret can't — and that has to be a property of the schema, not a matter of developer discipline.

But more important than its content is that this document is what **introduced the ADR process itself** to the team: architectural decisions stopped being verbal and became written artifacts with a date and rationale. The decision log D1–D6, covered next, is a direct continuation of this practice.

**A rejected alternative — Concept v2.** A rigid `Refiner → Interviewer → Planner → Judge` pipeline with fixed JSON contracts between stages was considered and rejected. The idea was appealing: break reasoning into stages and formalize the input/output of each. The reason for rejection is recorded directly: rigid contracts between reasoning stages "break" the model's own reasoning process — the original wording compared it to a lobotomy for the model. A technique that's architecturally correct for ordinary code turned out to be harmful for a reasoning chain. The lesson from this carried over into the main design: formalize the **boundaries** (the manifest, the context envelope, the tool protocol), but don't formalize the **middle of the reasoning**.

**MCP — considered, not shipped.** The plan to integrate MCP was never implemented; the tradeoff was recorded: JSON-RPC over MCP adds 5–50 ms per call and requires trusting someone else's MCP server. The decision was not to take on that trust without a clear need. What matters here is that the decision was recorded together with its rationale: when conditions change (a needed server appears, latency stops mattering), the reconsideration will rest on a recorded reason rather than chat archaeology.

**The February design doc, "Dedicated Deployment Architecture."** Three deployment models were compared — Cloud Platform, Dedicated Standalone, and **Dedicated SDK** (a hybrid): an organizational API key instead of a JWT, separation of cloud and client logic, feature flags versus separate repositories. It's exactly the third option that, five months later, became `cogit-agent-sdk` / `cogit-runtime`. The SDK didn't come out of nowhere — it was chosen as a compromise between "everything in the cloud" and "a fully separate installation" five months before the first line of code.

**RU:**

Идея контракта появилась не в июле 2026. У неё несколько опор.

**Registry-система (октябрь 2025).** `BaseRegistry → ToolRegistry, AgentRegistry` — manifest-first дизайн: YAML-манифест плюс ленивая загрузка через `importlib`, semver для версий, проверки совместимости, многоуровневый кэш, tenant-scoped кэш реестра (`available_agents_{tenant_id}.yaml`), `transfer_to_agent` для цепочек суб-агентов. Ключевая мысль реестра — **об агенте и инструменте можно узнать из декларации, не импортируя и не запуская их.** Ровно из этой мысли позже вырастет предложение capabilities service (см. 5.2).

Параллельно `BaseAgent` схлопнул дублирующуюся логику кастомных агентов в общий базовый класс: **−1889 / −1138 строк** в двух PR. Из практики того же периода — singleton-паттерн (`get_instance()`) сначала удалили как антипаттерн, а затем прагматично вернули, когда выяснилось, что он был нужен. Это тоже часть честной истории: не каждое «правильное» решение переживает контакт с кодом.

**ADR-001 и сам ADR-процесс.** Документ про хранение инструментов в БД зафиксировал таксономию инструментов (физический Python-код / пакет вроде LangChain или Firecrawl / remote MCP / REST), pivot-таблицу `agents_tools`, отдельную таблицу `tools_secrets` и флаг `is_private_config`. Разделение конфигурации и секретов здесь принципиально: конфигурация инструмента может быть видна оператору и логироваться, секрет — нет, и это должно быть свойством схемы, а не дисциплины разработчика.

Но важнее содержания — то, что этим документом в команде был **введён сам процесс ADR**: архитектурные решения перестали быть устными и стали письменными артефактами с датой и обоснованием. Decision log D1–D6, о котором дальше, — прямое продолжение этой практики.

**Отвергнутая альтернатива — Concept v2.** Рассматривался и был отклонён жёсткий пайплайн `Refiner → Interviewer → Planner → Judge` с фиксированными JSON-контрактами между стадиями. Идея была привлекательной: разбить рассуждение на этапы и формализовать вход/выход каждого. Причина отказа зафиксирована прямо: жёсткие контракты между стадиями рассуждения «ломают» сам процесс рассуждения модели — в исходной формулировке это сравнивалось с лоботомией для модели. Архитектурно правильный для обычного кода приём оказался вредным для reasoning-цепочки. Вывод из этого перенесён в основной дизайн: формализуем **границы** (манифест, конверт контекста, протокол инструментов), но не формализуем **середину рассуждения**.

**MCP — рассмотрено, не отгружено.** План интеграции MCP остался нереализованным; зафиксирован tradeoff: JSON-RPC поверх MCP добавляет 5–50 мс на вызов и требует доверия к чужому MCP-серверу. Решение — не брать это доверие на себя без явной необходимости. Здесь важно, что решение записано вместе с обоснованием: когда условия изменятся (появится нужный сервер, латентность станет неважной), пересмотр будет опираться на зафиксированную причину, а не на археологию чатов.

**Февральский design doc «Dedicated Deployment Architecture».** Сравнивались три модели развёртывания — Cloud Platform, Dedicated Standalone и **Dedicated SDK** (гибрид): организационный API-ключ вместо JWT, разделение облачной и клиентской логики, feature flags против отдельных репозиториев. Именно третий вариант через пять месяцев и стал `cogit-agent-sdk` / `cogit-runtime`. SDK не возник из ниоткуда — он был выбран как компромисс между «всё в облаке» и «полностью отдельная инсталляция» за пять месяцев до первой строчки кода.

## 5. What the contract defines / Что определяет контракт

### 5.1. Decision log D1–D6

**EN:**

A formal decision log in `cogit-core`, written alongside gap analyses of the SDK and the runtime. Each entry records not just the decision but the reason it exists — so that a future reconsideration argues with a recorded rationale rather than with someone's memory.

| # | Decision | Why |
| --- | --- | --- |
| D1 | The Context Envelope belongs to the SDK | A single owner of the exchange format — otherwise the encoding diverges between repositories (see 7.1) |
| D2 | LLM calls only go through the loop engine | Without a single entry point, budgets, determinism, and hooks can be bypassed |
| D3 | Loop hooks **compose**, they don't replace each other | Otherwise a second hook silently disables the first, and observability is lost the moment a feature is added |
| D4 | Queue transport v0 — HTTP claim/lease | Deliberate minimalism: no external broker at the v0 stage |
| D5 | Approved "parked" runs resume automatically | A human shouldn't have to click twice: approval *is* the command to continue |
| D6 | Determinism and the tool-call budget are properties of the loop, not of the calling code | A constraint you have to remember to apply isn't a constraint |

The accompanying implementation covers the identity/README harness, a symmetric `encode_context` / `decode_context` pair, and an `AgentLoopEngine` carrying determinism, the tool budget, and hook composition. Of that engine, tool-budget enforcement is what runs in production today.

**RU:**

Формальный decision log в `cogit-core`, написанный вместе с gap-анализами SDK и рантайма. Каждая запись фиксирует не только решение, но и причину его существования — чтобы будущий пересмотр спорил с зафиксированным обоснованием, а не с чьей-то памятью.

| # | Решение | Зачем |
| --- | --- | --- |
| D1 | Context Envelope принадлежит SDK | Единственный владелец формата обмена — иначе кодировка расходится между репозиториями (см. 7.1) |
| D2 | LLM-вызовы идут только через loop engine | Без единственного входа бюджеты, детерминированность и хуки можно обойти |
| D3 | Хуки цикла **компонуются**, а не подменяют друг друга | Иначе второй хук молча отключает первый, и наблюдаемость теряется при добавлении фичи |
| D4 | Транспорт очереди v0 — HTTP claim/lease | Осознанный минимализм: без внешнего брокера на этапе v0 |
| D5 | Одобренные «припаркованные» прогоны автоматически возобновляются | Человек не должен нажимать дважды: одобрение — это и есть команда продолжить |
| D6 | Детерминированность и бюджет вызовов инструментов — свойства цикла, а не вызывающего кода | Ограничение, которое надо не забыть применить, — это не ограничение |

Сопровождающая реализация покрывает identity/README harness, симметричную пару `encode_context` / `decode_context` и `AgentLoopEngine` с детерминированностью, бюджетом инструментов и композицией хуков. Из этого движка в продакшне сегодня работает enforcement бюджета инструментов.

### 5.2. Capabilities service — an agent declares what it can do / Capabilities service — агент объявляет, что он умеет

**EN:**

This proposal stands apart from the decision log, both in significance and in its fate.

**The problem.** The platform constantly needs to know *what a given agent can do*: to show the operator a list of available actions, to let a router decide who to hand a task to, to give the model the right set of tools, to determine whether an action requires human approval. In a system with no explicit declaration, this knowledge scatters: part of it is baked into the platform's code, part into the router's prompt, part into database rows, part exists only in the head of whoever wrote the agent. Nobody owns the knowledge of "what this agent can do." The predictable consequence: the platform thinks the agent can do X, the agent doesn't know about X, and the two diverge in production.

**The proposal.** An agent should **declare its capabilities right in its own manifest** — so the platform can reason about the agent without running it. This is what came to be called the *capabilities service* in discussions: an agent's capabilities become a published, readable, versionable surface, rather than something inferred from its source code.

**How this fits "one owner per concern."** The rule from section 3.3 applies here literally: the owner of the capability description is the agent itself, in one place, in its own manifest. The platform **reads** this description but doesn't keep its own copy and doesn't guess. Once the declaration has a single owner, mechanical checks become possible: reconciling the manifest against the agent's actual code (a manifest-drift validator), comparing capabilities across versions, refusing to start if what's declared and what's implemented have diverged.

**How this connects to the Registry.** The capabilities service is a direct continuation of the manifest-first Registry line from section 4. The registry answered the question *"which agents and tools exist?"* — via a YAML manifest, lazy loading, and semver. The capabilities service answers the next question: *"and what does each of them do?"* — the same way, by declaration rather than by code introspection. Semver from the registry gains real meaning here: a change to declared capabilities becomes an observable version change, not a silent one.

**What actually came of it.** In the shipped v0, the idea lives as a **capabilities declaration**, but not as a separate service. Its trace is the `actions` / `pipelines` / `tools` blocks in the manifest (every action annotated with `risk`, `idempotent`, `requires_approval`, `exposed_as_tool`) and the agent's own capability surface; the specifications also contain a fuller manifest-level `capabilities:` block — proposed as a refinement, not yet turned into code. It's worth separately distinguishing a homonym here: "capabilities" in a model descriptor (`supports_tools`, `supports_streaming`) is provider feature-detection — a different entity and a different job.

The bottom line, stated without embellishment: **the concept shaped how an agent represents itself and is visible in the manifest; it never became a separate service.** The `requires_approval` and `exposed_as_tool` annotations in the template's manifest are the part of the idea that actually works: approval and tool visibility to the model stopped being a code decision and became a property of the declaration.

**RU:**

Это предложение стоит отдельно от decision log и по значимости, и по судьбе.

**Проблема.** Платформе постоянно нужно знать, *что данный агент умеет делать*: чтобы показать оператору список доступных действий, чтобы маршрутизатор решил, кому передать задачу, чтобы отдать модели корректный набор инструментов, чтобы понять, требует ли действие одобрения человеком. В системе без явной декларации это знание расползается: часть зашита в код платформы, часть — в промпт роутера, часть — в строки БД, часть существует только в голове того, кто агента писал. У знания «что умеет агент» нет владельца. Следствие предсказуемое: платформа считает, что агент умеет X, агент про X не знает, и расходятся они в проде.

**Предложение.** Агент должен **декларировать свои возможности прямо в своём манифесте** — так, чтобы платформа могла рассуждать об агенте, не запуская его. Это и есть то, что в обсуждениях называлось *capabilities service*: возможности агента становятся публикуемой, читаемой, версионируемой поверхностью, а не выводом из его исходников.

**Как это ложится на «один владелец на заботу».** Правило раздела 3.3 применяется здесь буквально: владелец описания возможностей — сам агент, в единственном месте, в своём манифесте. Платформа это описание **читает**, но не хранит собственную копию и не догадывается. Как только у декларации появляется один владелец, становятся возможны механические проверки: сверка манифеста с фактическим кодом агента (валидатор дрейфа манифеста), сравнение возможностей между версиями, отказ на старте, если объявленное и реализованное разошлись.

**Как это связано с Registry.** Capabilities service — прямое продолжение линии manifest-first Registry из раздела 4. Реестр отвечал на вопрос *«какие агенты и инструменты существуют?»* — через YAML-манифест, ленивую загрузку и semver. Capabilities service отвечает на следующий вопрос: *«а что каждый из них умеет?»* — тем же способом, декларацией, а не интроспекцией кода. Semver из реестра здесь получает содержательный смысл: изменение объявленных возможностей становится наблюдаемым изменением версии, а не молчаливым.

**Что из этого вышло.** В отгруженном v0 идея живёт как **декларация возможностей**, но не как отдельный сервис. Её след — блоки `actions` / `pipelines` / `tools` в манифесте (каждое действие с аннотациями `risk`, `idempotent`, `requires_approval`, `exposed_as_tool`) и capability-surface у самого агента; в спецификациях присутствует и более полный блок `capabilities:` уровня манифеста — как предложенное уточнение, ещё не сведённое в код. Отдельно стоит различать омоним: «capabilities» в дескрипторе модели (`supports_tools`, `supports_streaming`) — это feature-detection провайдера, другая сущность и другая задача.

Итог формулируется без прикрас: **концепция повлияла на то, как агент себя представляет, и видна в манифесте; отдельным сервисом она не стала.** Аннотации `requires_approval` и `exposed_as_tool` в манифесте шаблона — это работающая часть идеи: одобрение и видимость инструмента для модели перестали быть решением кода и стали свойством декларации.

### 5.3. Other proposals — what and why / Прочие предложения — что и зачем

**EN:**

- **Proposal 008 — gap closure in `cogit-agent-template`.** The template is meant to be a verifiable example of how the SDK and the runtime fit together, which means any drift between the template and the current contract makes the example harmful: a developer copies an outdated shape. The proposal closes accumulated drift between the template and the contract.

- **Proposal 010 — a function-registry loader in the SDK.** Domain agents need their own helper functions, and without a shared mechanism, every agent registers them its own way. The proposal introduces a single way to declare and load an agent's set of functions (`@function`) via the SDK. It was checked not against a README, but against the actual code of two client agents — and it is one of the parts running in production today.

- **Proposal 011 — custom runtime CLI commands.** A given agent almost always has operational tasks that don't fit the runtime's shared CLI (`serve` / `work` / `eval` / `migrate` / `register`): one-off imports, diagnostics, domain-specific utilities. Without an extension mechanism, these turn into separate scripts outside the contract. The proposal gives an agent a way to add its own commands to the runtime's CLI while staying inside the contract. It was checked the same way — against the actual code of two client agents.

- **Proposal 012 — an OpenAI-compatible `ModelClient` adapter.** At the time, the SDK had one first-party model adapter (Anthropic), meaning the choice of provider was architecturally locked in. The proposal adds an adapter for the OpenAI-compatible protocol, which — by swapping `base_url` — also serves OpenRouter and any compatible endpoint, one adapter instead of N.

- **`ARCHITECTURE-ASSESSMENT.md`** — five proposals following the migration of a client invoice-processing agent. The key one: pin SDK/runtime versions instead of `file://` paths, so that "we're all on the same version" stops being a matter of faith and becomes a checkable fact. It also records the finding about two independent migrations of the same task (see 7.3).

**RU:**

- **Proposal 008 — gap closure в `cogit-agent-template`.** Шаблон задуман как проверяемый пример стыковки SDK и рантайма, а значит, любое расхождение шаблона с актуальным контрактом делает пример вредным: разработчик копирует устаревшую форму. Предложение закрывает накопившиеся расхождения шаблона с контрактом.

- **Proposal 010 — загрузчик function-registry в SDK.** Доменным агентам нужны свои вспомогательные функции, и без общего механизма каждый агент регистрирует их по-своему. Предложение вводит единый способ объявить и подгрузить набор функций агента (`@function`) через SDK. Проверялось не против README, а против реального кода двух клиентских агентов — и это одна из частей, работающих в продакшне сегодня.

- **Proposal 011 — кастомные CLI-команды рантайма.** У конкретного агента почти всегда есть операционные задачи, не выразимые общим CLI рантайма (`serve` / `work` / `eval` / `migrate` / `register`): разовые импорты, диагностика, доменные утилиты. Без механизма расширения они превращаются в отдельные скрипты вне контракта. Предложение даёт агенту способ добавить свои команды к CLI рантайма, оставаясь внутри контракта. Проверялось так же — против реального кода двух клиентских агентов.

- **Proposal 012 — OpenAI-совместимый адаптер `ModelClient`.** На тот момент в SDK был один first-party адаптер модели (Anthropic), то есть выбор провайдера был архитектурно зашит. Предложение добавляет адаптер под OpenAI-совместимый протокол, который заодно, через подмену `base_url`, обслуживает OpenRouter и любой совместимый эндпоинт — одним адаптером вместо N.

- **`ARCHITECTURE-ASSESSMENT.md`** — пять предложений по итогам миграции клиентского агента обработки счетов. Ключевое из них: пиновать версии SDK/рантайма вместо путей `file://`, чтобы «мы все на одной версии» перестало быть вопросом веры и стало проверяемым фактом. Там же зафиксирована находка про две независимые миграции одной и той же задачи (см. 7.3).

## 6. Architecture / Архитектура

**EN:**

The topology is three layers with a single owner of the exchange format, and a template as a verifiable example of how they fit together.

```mermaid
graph TD
    subgraph SDK["cogit-agent-sdk (contract owner)"]
      Env["Context Envelope<br/>encode / decode"]
      Loop["AgentLoopEngine<br/>determinism · tool budget · hooks"]
      Reg["Function registry loader"]
      MC["ModelClient (OpenAI-compatible)"]
    end
    subgraph RT["cogit-runtime (execution)"]
      HTTP["HTTP / OpenAPI surface"]
      Ctx["X-Cogit-Context parsing"]
      Appr["Approval flow (human-in-the-loop)"]
      Queue["Queue: HTTP claim / lease"]
    end
    Tpl["cogit-agent-template<br/>reference agent<br/>cogit.yaml manifest"]
    Core["cogit-core<br/>specs · decision log D1–D6"]

    Core -.defines the contract.-> SDK
    Core -.defines the contract.-> RT
    SDK -->|Context Envelope| RT
    Tpl --> SDK
    Tpl --> RT
    Loop --> MC
    Appr --> Loop
```

| Component | Responsibility |
| --- | --- |
| **cogit-core** | Business Agent flow specs, decision log, gap analyses |
| **cogit-agent-sdk** | Sole owner of the Context Envelope format, loop engine, function registry, model adapter |
| **cogit-runtime** | HTTP/OpenAPI surface, execution, approval flow, claim/lease queue |
| **cogit-agent-template** | Reference agent — a verifiable example of the SDK/runtime fit, and a template for the manifest |

Dependencies are strictly one-directional: `sdk ← runtime ← template`. The runtime imports the SDK and hosts a single instance of its loop; the template imports both and contributes only domain code plus a declarative manifest.

**RU:**

Топология — три слоя с одним владельцем формата обмена и шаблоном как проверяемым примером стыковки.

```mermaid
graph TD
    subgraph SDK["cogit-agent-sdk (владелец контракта)"]
      Env["Context Envelope<br/>encode / decode"]
      Loop["AgentLoopEngine<br/>детерминизм · tool budget · hooks"]
      Reg["Function registry loader"]
      MC["ModelClient (OpenAI-совместимый)"]
    end
    subgraph RT["cogit-runtime (исполнение)"]
      HTTP["HTTP / OpenAPI поверхность"]
      Ctx["Разбор X-Cogit-Context"]
      Appr["Approval flow (human-in-the-loop)"]
      Queue["Очередь: HTTP claim / lease"]
    end
    Tpl["cogit-agent-template<br/>эталонный агент<br/>манифест cogit.yaml"]
    Core["cogit-core<br/>спецификации · decision log D1–D6"]

    Core -.задаёт контракт.-> SDK
    Core -.задаёт контракт.-> RT
    SDK -->|Context Envelope| RT
    Tpl --> SDK
    Tpl --> RT
    Loop --> MC
    Appr --> Loop
```

| Компонент | Зона ответственности |
| --- | --- |
| **cogit-core** | Спецификации Business Agent flow, decision log, gap-анализы |
| **cogit-agent-sdk** | Единственный владелец формата Context Envelope, loop engine, реестр функций, адаптер моделей |
| **cogit-runtime** | HTTP/OpenAPI-поверхность, исполнение, approval flow, очередь claim/lease |
| **cogit-agent-template** | Эталонный агент — проверяемый пример стыковки SDK и рантайма и образец манифеста |

Зависимости строго однонаправленные: `sdk ← runtime ← template`. Рантайм импортирует SDK и хостит один экземпляр его цикла; шаблон импортирует оба и вносит только доменный код плюс декларативный манифест.

## 7. Engineering deep-dives / Инженерные разборы

### 7.1. One owner of the context format — why D1 exists / Единый владелец формата контекста — почему существует D1

**EN:**

D1 ("the Context Envelope belongs to the SDK") isn't an abstract preference. It was written after an audit found a concrete, documented contract discrepancy: the SDK encodes context as base64url, while the runtime parses the same header as raw JSON.

```python
# cogit-agent-sdk — the SDK encodes
def context_headers(context: Context | None) -> dict[str, str]:
    payload = context.model_dump(by_alias=True, mode="json", exclude_none=True)
    encoded = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    headers = {..., "x-cogit-context": encoded}

# cogit-runtime — the runtime decodes
def _context_from_header(request: Request) -> dict[str, Any]:
    value = _header_value(request, _CONTEXT_HEADER)
    try:
        loaded = json.loads(value)          # <- raw JSON, not base64url
    except json.JSONDecodeError as exc:
        raise HTTPException(400, "X-Cogit-Context must be valid JSON") from exc
```

This is the general case in a specific form: two sides of one contract each hold half of a codec, and neither is its formal owner. A one-off patch on either side fixes the symptom and leaves the cause — nothing stops the next divergence. The architectural answer is ownership: the encode/decode pair moves into the SDK as a symmetric, single-source-of-truth codec, the runtime stops knowing anything about the format beyond what the SDK gives it, and the OpenAPI/JSON-Schema CI gate from section 3.3 makes any future drift a build failure rather than a production surprise. Finding this discrepancy is what turned "one owner per concern" from a principle into a specific, numbered decision.

**RU:**

D1 («Context Envelope принадлежит SDK») — не абстрактное предпочтение. Это решение появилось после того, как аудит выявил конкретное задокументированное расхождение контракта: SDK кодирует контекст в base64url, а рантайм разбирает тот же заголовок как сырой JSON.

```python
# cogit-agent-sdk — SDK кодирует
def context_headers(context: Context | None) -> dict[str, str]:
    payload = context.model_dump(by_alias=True, mode="json", exclude_none=True)
    encoded = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    headers = {..., "x-cogit-context": encoded}

# cogit-runtime — рантайм декодирует
def _context_from_header(request: Request) -> dict[str, Any]:
    value = _header_value(request, _CONTEXT_HEADER)
    try:
        loaded = json.loads(value)          # <- сырой JSON, не base64url
    except json.JSONDecodeError as exc:
        raise HTTPException(400, "X-Cogit-Context must be valid JSON") from exc
```

Это общий случай в конкретной форме: две стороны одного контракта держат по половине кодека, и ни одна из них не является его формальным владельцем. Разовая заплатка с любой стороны чинит симптом и оставляет причину — ничто не мешает следующему расхождению. Архитектурный ответ — владение: пара encode/decode переезжает в SDK как симметричный кодек-единственный-источник-истины, рантайм перестаёт знать о формате что-либо сверх того, что даёт SDK, а CI-гейт OpenAPI/JSON-Schema из раздела 3.3 превращает любой будущий дрейф в падение сборки, а не в сюрприз в продакшне. Именно эта находка превратила «один владелец на заботу» из принципа в конкретное пронумерованное решение.

### 7.2. TOCTOU in the approval flow / TOCTOU в approval flow

**EN:**

A classic time-of-check-to-time-of-use issue in human-in-the-loop approval: it was possible to approve payload A and then execute payload B from a resubmitted request ("bait-and-switch payload substitution"); a single approval identifier could be replayed an unlimited number of times. In a flow whose entire purpose is "a human signs off on a dangerous action," that turns the signature into decoration.

```python
# cogit-runtime — gate order matters
approved_payload = self.state.approvals.payload_for(approval_key)
if approved_payload is None:
    raise HTTPException(409, "The approved payload ... could not be verified.")
if approved_payload != payload:
    raise HTTPException(409, "The submitted payload does not match the payload that was approved.")
payload = approved_payload      # execute the APPROVED payload, not the resubmitted one
if not self.state.approvals.consume(approval_key):   # last gate, intentionally
    raise HTTPException(409, "This approval has already been used...")
```

Two decisions carry the whole weight here. First: what executes is not the submitted payload but the one that was approved — comparison alone isn't enough, you need to swap in the reference, otherwise any gap between the check and the use is exploitable. Second: `consume` is placed **last** deliberately — a request rejected by any gate above it must not "burn" the approval, or a failed attack would become a denial of service against a legitimate operator. The PR's test plan listed three scenarios explicitly: payload substitution → 409, repeated execution → 409, a matching resubmission → 200 and exactly one execution.

Worth noting the link back to section 5.2: which actions even go through this gate is determined by the `requires_approval` annotation in the agent's manifest — that is, by the capabilities declaration. The approval mechanics and the capabilities declaration are two halves of one mechanism: one says "this action needs a human," the other guarantees the human approved exactly what will execute.

This fix went the full distance — PR, test plan, review, merge — and is the part of the line of work that guards production actions today.

**RU:**

Классический time-of-check-to-time-of-use в human-in-the-loop approval: можно было одобрить payload A, а исполнить payload B из повторного запроса («bait-and-switch payload substitution»); один идентификатор одобрения переигрывался неограниченное число раз. Во flow, весь смысл которого — «человек подписывает опасное действие», это превращает подпись в украшение.

```python
# cogit-runtime — порядок гейтов важен
approved_payload = self.state.approvals.payload_for(approval_key)
if approved_payload is None:
    raise HTTPException(409, "The approved payload ... could not be verified.")
if approved_payload != payload:
    raise HTTPException(409, "The submitted payload does not match the payload that was approved.")
payload = approved_payload      # исполняем ОДОБРЕННЫЙ payload, не присланный повторно
if not self.state.approvals.consume(approval_key):   # последний гейт — намеренно
    raise HTTPException(409, "This approval has already been used...")
```

Два решения здесь несут всю нагрузку. Первое: исполняется не присланный payload, а тот, который был одобрен, — сравнения недостаточно, нужна подмена ссылки, иначе любой зазор между проверкой и использованием эксплуатируем. Второе: `consume` стоит **последним** намеренно — запрос, отклонённый на любом гейте выше, не должен «сжигать» одобрение, иначе неудавшаяся атака превращается в отказ в обслуживании для легитимного оператора. Тест-план PR перечислял три сценария явно: подмена payload → 409, повторное исполнение → 409, совпадающий повторный запрос → 200 и ровно одно исполнение.

Обратим внимание на связь с разделом 5.2: то, какие действия вообще проходят через этот гейт, определяется аннотацией `requires_approval` в манифесте агента — то есть декларацией возможностей. Механика одобрения и декларация возможностей — две половины одного механизма: одна говорит «это действие требует человека», вторая обеспечивает, что человек одобрил именно то, что исполнится.

Этот фикс прошёл полную дистанцию — PR, тест-план, ревью, мерж — и это та часть линии работ, которая охраняет продакшн-действия сегодня.

### 7.3. A duplicated, independent migration / Дублирующаяся независимая миграция

**EN:**

While migrating a client invoice-processing agent onto the new runtime, it turned out two different repositories were independently and in parallel solving the exact same problem. This is precisely the effect the contract is meant to prevent: without a shared SDK, every client deployment costs a fork, and a fork duplicates not just code but bugs too. The finding is recorded in `ARCHITECTURE-ASSESSMENT.md`, along with a recommendation to move from `file://` paths to pinned SDK/runtime versions — so that "the same version" stops being a matter of trust.

**RU:**

При миграции клиентского агента обработки счетов на новый рантайм обнаружилось, что два разных репозитория параллельно и независимо решали одну и ту же задачу. Это ровно тот эффект, против которого и создаётся контракт: без общего SDK каждое клиентское развёртывание стоит форка, а форк дублирует не только код, но и баги. Находка зафиксирована в `ARCHITECTURE-ASSESSMENT.md` вместе с рекомендацией перейти от путей `file://` к пинам версий SDK/рантайма — чтобы «одна и та же версия» перестала быть вопросом веры.

## 8. Technology stack / Технологический стек

**EN:**

| Layer | Choice |
| --- | --- |
| SDK | Python, Pydantic context models, a loop engine with tool budget and hooks, JSON-Schema export |
| Runtime | Python + FastAPI, HTTP/OpenAPI surface, approval flow, HTTP claim/lease queue |
| Exchange contract | Context Envelope in the `X-Cogit-Context` header |
| Agent contract | A declarative `cogit.yaml` manifest: actions (`risk` / `idempotent` / `requires_approval` / `exposed_as_tool`), pipelines, tools |
| Models | OpenAI-compatible `ModelClient`, via `base_url` — including OpenRouter (proposal); Anthropic Claude as the first-party adapter |
| Process | ADR documents, a decision log in `cogit-core`, gap analyses against actual client-agent code |
| Predecessor | Manifest-first Registry (YAML + `importlib`, semver, tenant-scoped cache), `BaseAgent` |

**RU:**

| Слой | Выбор |
| --- | --- |
| SDK | Python, Pydantic-модели контекста, loop engine с бюджетом инструментов и хуками, экспорт JSON-Schema |
| Runtime | Python + FastAPI, HTTP/OpenAPI-поверхность, approval flow, очередь HTTP claim/lease |
| Контракт обмена | Context Envelope в заголовке `X-Cogit-Context` |
| Контракт агента | Декларативный манифест `cogit.yaml`: actions (`risk` / `idempotent` / `requires_approval` / `exposed_as_tool`), pipelines, tools |
| Модели | OpenAI-совместимый `ModelClient`, через `base_url` — в том числе OpenRouter (предложение); Anthropic Claude как first-party адаптер |
| Процесс | ADR-документы, decision log в `cogit-core`, gap-анализы против реального кода клиентских агентов |
| Предшественник | Manifest-first Registry (YAML + `importlib`, semver, tenant-scoped кэш), `BaseAgent` |

## 9. Data and interfaces / Данные и интерфейсы

**EN:**

The contract surface is narrow, and that's what makes it telling. An agent living in a separate backend repository talks to the platform over HTTP/OpenAPI; the caller passes a **Context Envelope** — the serialized execution context — in the `X-Cogit-Context` header. By design, the SDK owns its encoding and decoding entirely; the runtime shouldn't know anything about the format beyond what the SDK gives it.

The second interface is the **agent manifest** (`cogit.yaml`) — a declarative contract for what the agent actually is: actions annotated with riskiness, idempotency, whether approval is required, and whether they're exposed to the model as a tool; pipelines; the tools used; runtime configuration. This is exactly the surface the capabilities-service proposal (5.2) was built around: everything the platform needs to know about an agent can be read from here.

Tools are described by a registry: a manifest plus lazy loading, semver versions, separation of configuration and secrets (`tools_secrets`, a configuration-privacy flag) at the database level — per ADR-001. In v0, the work queue is HTTP claim/lease, with no external broker. Approved parked runs resume automatically.

**RU:**

Поверхность контракта узкая и оттого показательная. Агент, живущий в отдельном backend-репозитории, общается с платформой по HTTP/OpenAPI; вызывающая сторона передаёт **Context Envelope** — сериализованный контекст выполнения в заголовке `X-Cogit-Context`. SDK по замыслу владеет его кодированием и декодированием целиком; рантайм не должен знать о формате ничего сверх того, что даёт SDK.

Второй интерфейс — **манифест агента** (`cogit.yaml`), декларативный контракт того, что агент собой представляет: действия с аннотациями рискованности, идемпотентности, необходимости одобрения и видимости для модели как инструмента; pipelines; используемые инструменты; конфигурация рантайма. Это и есть та поверхность, вокруг которой строилось предложение capabilities service (5.2): всё, что платформе нужно знать об агенте, читается отсюда.

Инструменты описываются реестром: манифест плюс ленивая загрузка, semver-версии, разделение конфигурации и секретов (`tools_secrets`, флаг приватности конфигурации) на уровне БД — по ADR-001. Очередь работ в версии v0 — HTTP claim/lease, без внешнего брокера. Одобренные припаркованные прогоны возобновляются автоматически.

## 10. What runs in production today / Что работает в продакшне сегодня

**EN:**

The shipped mechanics from this line of work, and what each one buys:

- **Approval flow with TOCTOU protection.** An approval is bound to a specific payload, is single-use, and isn't consumed by rejected requests. What executes is the approved payload, not whatever was resubmitted. This is the difference between a human sign-off that means something and one that can be worked around (7.2).
- **Tool-call budget.** The loop cannot run away into an unbounded series of calls — the ceiling is a property of the loop engine itself, not of the calling code, so no agent can forget to apply it (D6).
- **The function-registry loader** (Proposal 010). One way for every agent to declare and load its domain functions, verified against the real code of two client agents rather than their documentation.
- **Manifest annotations `requires_approval` / `exposed_as_tool`.** Whether an action needs a human, and whether the model may call it as a tool, are read from the declaration. This is what wires the manifest to the approval gate.
- **A tool registry** with configuration and secrets separated at the schema level (ADR-001) — a secret can't accidentally end up in an operator-visible config or in a log.

Known engineering debt in the line, recorded openly: a single owner of the context codec still has to land in code, loop-hook composition is specified but not implemented, the manifest-level `capabilities:` block exists only in partial form, and SDK/runtime dependencies are still `file://` paths rather than version pins.

**RU:**

Отгруженная механика этой линии работ и то, что каждая часть даёт:

- **Approval flow с защитой от TOCTOU.** Одобрение привязано к конкретному payload, одноразовое и не сгорает от отклонённых запросов. Исполняется одобренный payload, а не присланный повторно. Это разница между подписью человека, которая что-то значит, и подписью, которую можно обойти (7.2).
- **Бюджет вызовов инструментов.** Цикл не может уйти в неограниченную серию вызовов — потолок является свойством самого loop engine, а не вызывающего кода, поэтому ни один агент не может забыть его применить (D6).
- **Загрузчик function-registry** (Proposal 010). Единый для всех агентов способ объявить и подгрузить доменные функции, проверенный против реального кода двух клиентских агентов, а не против их документации.
- **Манифестные аннотации `requires_approval` / `exposed_as_tool`.** Требует ли действие человека и может ли модель вызвать его как инструмент — читается из декларации. Именно это связывает манифест с гейтом одобрения.
- **Реестр инструментов** с разделением конфигурации и секретов на уровне схемы (ADR-001) — секрет не может случайно оказаться в видимом оператору конфиге или в логе.

Инженерный долг линии, зафиксированный открыто: единого владельца кодека контекста ещё предстоит провести в код, композиция хуков цикла специфицирована, но не реализована, блок `capabilities:` уровня манифеста существует в частичной форме, а зависимости SDK/рантайма — всё ещё пути `file://`, а не пины версий.

## 11. Metrics / Метрики

**EN:**

| Metric | Value |
| --- | --- |
| Repositories in the line of work | 4 (`core`, `agent-sdk`, `runtime`, `agent-template`) |
| Decisions in the decision log | 6 (D1–D6) |
| Separate design proposals | 5 (008, 010, 011, 012, capabilities declaration) + `ARCHITECTURE-ASSESSMENT.md` |
| Attack scenarios covered by the approval-fix test plan | 3 (payload substitution, replay, matching resubmission) |
| Duplication reduction in the predecessor (`BaseAgent`) | −1889 / −1138 lines |
| Overhead that led to dropping MCP | 5–50 ms per call + trusting someone else's server |

**RU:**

| Метрика | Значение |
| --- | --- |
| Репозиториев в линии | 4 (`core`, `agent-sdk`, `runtime`, `agent-template`) |
| Решений в decision log | 6 (D1–D6) |
| Отдельных проектных предложений | 5 (008, 010, 011, 012, capabilities-декларация) + `ARCHITECTURE-ASSESSMENT.md` |
| Сценариев атаки в тест-плане approval-фикса | 3 (подмена payload, повтор, совпадающий повторный запрос) |
| Сокращение дублирования в предшественнике (`BaseAgent`) | −1889 / −1138 строк |
| Overhead, из-за которого отказались от MCP | 5–50 мс на вызов + доверие к чужому серверу |

## 12. Status and roadmap / Статус и планы

**EN:**

The line of work is in active development: part of what was designed already runs in production (the approval TOCTOU fix, the tool-call budget, the function-registry loader, the manifest annotations), and part remains a proposal awaiting its turn.

The next steps, in the order they matter: land D1 in code as a symmetric context codec owned by the SDK, add hook composition, grow the capabilities declaration into a full `capabilities:` block with manifest-drift validation, replace `file://` paths with version pins, and converge the two independent client-agent migrations onto a single path.

**RU:**

Линия работ находится в активной разработке: часть спроектированного уже работает в продакшне (TOCTOU-фикс approval, бюджет вызовов инструментов, загрузчик function-registry, манифестные аннотации), часть остаётся предложением и ждёт своей очереди.

Следующие шаги в порядке значимости: провести D1 в код как симметричный кодек контекста во владении SDK, добавить композицию хуков, вырастить декларацию возможностей до полного блока `capabilities:` с валидацией дрейфа манифеста, заменить пути `file://` на пины версий и свести две независимые миграции клиентских агентов в один путь.

## 13. What ASRP delivered / Что реализовал ASRP

**EN:**

ASRP was responsible for the architecture of the contract between the SDK and the runtime: gap analyses of both repositories, decision log D1–D6, the Context Envelope specification, the loop-engine design (determinism, tool-call budget, hook composition), the proposal to declare an agent's capabilities in its manifest ("capabilities service"), proposals for the function-registry loader, custom runtime CLI commands, and an OpenAI-compatible model adapter, plus an architectural assessment following a client-agent migration.

Of what made it to production: finding and closing a TOCTOU vulnerability in the approval flow (full cycle — PR, test plan, review, merge), tool-call-budget enforcement, the function-registry loader, and the `requires_approval` / `exposed_as_tool` manifest annotations.

In the preceding period — ADR-001 (tool taxonomy, database storage, separation of configuration and secrets) and introducing the ADR process itself to the team; the decision not to adopt MCP at that stage, with the rationale recorded; and rejecting the rigid staged Concept v2 pipeline in favor of a less structured reasoning loop.

**RU:**

ASRP отвечал за архитектуру контракта между SDK и рантаймом: gap-анализы обоих репозиториев, decision log D1–D6, спецификацию Context Envelope, дизайн loop engine (детерминированность, бюджет вызовов инструментов, композиция хуков), предложение о декларации возможностей агента в манифесте («capabilities service»), предложения по загрузчику function-registry, кастомным CLI-командам рантайма и OpenAI-совместимому адаптеру моделей, а также архитектурную оценку по итогам миграции клиентского агента.

Из доехавшего до продакшна: обнаружение и закрытие TOCTOU-уязвимости в approval flow (полный цикл — PR, тест-план, ревью, мерж), enforcement бюджета вызовов инструментов, загрузчик function-registry и манифестные аннотации `requires_approval` / `exposed_as_tool`.

В предшествующем периоде — ADR-001 (таксономия инструментов, хранение в БД, разделение конфигурации и секретов) и введение самого ADR-процесса в команде; решение не брать MCP на текущем этапе с зафиксированным обоснованием; отказ от жёсткого стадийного пайплайна Concept v2 в пользу менее структурированного reasoning-цикла.

## 14. Takeaways / Выводы

**EN:**

- **A declaration beats introspection.** An agent declares its own capabilities and the platform reads them, instead of inferring them from source code. The idea survived several design iterations and is visible in the shipped manifest — the "one owner per concern" rule works for knowledge about the system, not just for code.
- **An invariant is worth exactly as much as its enforcement.** "Exactly one agent loop," "one owner of the context format," "no domain vocabulary in the runtime" are all backed by CI gates. A rule that survives only on a verbal agreement lasts until the first deadline.
- **Security is a property of ordering, not of intent.** In the approval flow, what makes the fix correct is that the approved payload replaces the submitted one and that `consume` runs last. Both are decisions about sequence — and both are the difference between a gate and a suggestion.
- **A contract discrepancy is an ownership problem, not a patch.** The asymmetric context codec could have been patched on either side; the durable answer was to give the format a single owner and a CI gate that catches the next divergence.
- **Written decisions outlive conversations.** The ADR process, the decision log, and rationales recorded alongside rejected options (MCP, Concept v2) mean a future reconsideration argues with a documented reason rather than with chat archaeology.
- **Narrow, well-scoped slices ship.** The element of this line with the fastest path to production was a security fix with three explicit test scenarios — an applicable lesson for how to size architectural change.

**RU:**

- **Декларация сильнее интроспекции.** Агент сам объявляет свои возможности, а платформа их читает, вместо вывода из исходников. Идея пережила несколько итераций дизайна и видна в отгруженном манифесте — правило «один владелец на заботу» работает и для знания о системе, не только для кода.
- **Инвариант стоит ровно столько, сколько стоит его проверка.** «Ровно один агентный цикл», «один владелец формата контекста», «никакого доменного словаря в рантайме» — все подкреплены CI-гейтами. Правило, которое держится только на договорённости, живёт до первого дедлайна.
- **Безопасность — свойство порядка, а не намерения.** В approval flow корректность фикса обеспечивают подмена присланного payload на одобренный и то, что `consume` выполняется последним. И то и другое — решения о последовательности, и именно они отличают гейт от пожелания.
- **Расхождение контракта — проблема владения, а не заплатки.** Несимметричный кодек контекста можно было залатать с любой стороны; устойчивый ответ — дать формату единственного владельца и CI-гейт, который поймает следующее расхождение.
- **Письменные решения переживают разговоры.** ADR-процесс, decision log и обоснования, записанные вместе с отвергнутыми вариантами (MCP, Concept v2), означают, что будущий пересмотр спорит с задокументированной причиной, а не с археологией чатов.
- **Узко нарезанное доезжает.** Самый быстрый путь в продакшн в этой линии прошёл security-фикс с тремя явными тестовыми сценариями — применимый вывод о том, каким размером нарезать архитектурные изменения.

## 15. FAQ (for client conversations) / FAQ (для разговоров с клиентами)

**EN:**

- **What is this line of work, in one sentence?** The next stage of the engine behind a no-code agent platform: an SDK that owns the agent loop and the exchange format, a runtime that hosts it, a reference template, and a core repository holding the specs and the decision log.
- **What from this work runs in production?** A TOCTOU fix in the human-approval flow (full PR/test-plan/review/merge cycle), tool-call-budget enforcement in the agent loop, the function-registry loader (Proposal 010), and the `requires_approval` / `exposed_as_tool` manifest annotations.
- **What was the security issue exactly?** In the human-in-the-loop approval flow it was possible to approve one payload and execute another from a resubmitted request, and to replay a single approval identifier. The fix executes the approved payload rather than the resubmitted one, and consumes the approval last so a rejected request can't burn it.
- **Was the "capabilities service" actually built?** As a concept of declaring capabilities in the agent manifest, yes — and the `requires_approval` / `exposed_as_tool` annotations are the working part of it. As a separate service, no; the fuller manifest-level `capabilities:` block remains a specified refinement.
- **What's the status?** Active development. Part of the design runs in production, part remains a proposal — the roadmap in section 12 lists the next steps in order.

**RU:**

- **Что это за линия работ, в одном предложении?** Следующий этап развития движка за no-code платформой агентов: SDK, которому принадлежат агентный цикл и формат обмена, рантайм, который его хостит, эталонный шаблон и core-репозиторий со спецификациями и decision log.
- **Что из этой работы работает в продакшне?** TOCTOU-фикс в flow одобрения человеком (полный цикл PR/тест-план/ревью/мерж), enforcement бюджета вызовов инструментов в агентном цикле, загрузчик function-registry (Proposal 010) и манифестные аннотации `requires_approval` / `exposed_as_tool`.
- **В чём именно была проблема безопасности?** Во flow одобрения человеком можно было одобрить один payload, а исполнить другой из повторного запроса, и переиграть один идентификатор одобрения. Фикс исполняет одобренный payload вместо присланного повторно и списывает одобрение последним, чтобы отклонённый запрос не мог его сжечь.
- **«Capabilities service» действительно построен?** Как концепция декларации возможностей в манифесте агента — да, и аннотации `requires_approval` / `exposed_as_tool` являются её работающей частью. Как отдельный сервис — нет; более полный блок `capabilities:` уровня манифеста остаётся специфицированным уточнением.
- **Какой статус?** Активная разработка. Часть дизайна работает в продакшне, часть остаётся предложением — следующие шаги перечислены по порядку в разделе 12.

---

**EN:**

*Client-engagement case study prepared by ASRP. Implementation identifiers, endpoints, credentials, and employee names are excluded; capability- and process-level detail only. The "capabilities service" is described at the level it actually exists at — as a concept of declaring capabilities in the manifest, not as a shipped separate service. Deeper detail is available on request.*

**RU:**

*Кейс клиентского проекта, подготовленный ASRP. Идентификаторы реализации, эндпоинты, учётные данные и имена сотрудников исключены; приведены только детали уровня возможностей и процесса. «Capabilities service» описан на том уровне, на котором он реально существует, — как концепция декларации возможностей в манифесте, а не выпущенный отдельный сервис. Более глубокие детали — по запросу.*
