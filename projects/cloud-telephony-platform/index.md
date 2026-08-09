# Cloud Telephony Platform — Call Routing, PBX Integration & Voice AI / Платформа облачной телефонии — маршрутизация вызовов, интеграция с АТС и голосовой ИИ

**Delivered by:** ASRP · **Role:** ASRP owned three telephony subsystems end to end · **Engagement type:** Independent contractor · **Period:** Nov 2025 – Jul 2026

**Исполнитель:** ASRP · **Роль:** ASRP полностью вела три подсистемы телефонии · **Тип сотрудничества:** независимый подрядчик · **Период:** ноябрь 2025 – июль 2026

**EN:**

> **Anonymized case study.** The client is not named and the client's industry is not identified. This page describes engineering approach and problem class only. Implementation detail, data models, table and identifier names, internal tool names, vendor choices, commercial outcomes, and recordings are excluded. Deeper detail is available under NDA.

**RU:**

> **Анонимизированный кейс.** Клиент не назван, отрасль клиента не указана. Страница описывает только инженерный подход и класс задач. Детали реализации, модели данных, имена таблиц и идентификаторов, внутренние имена инструментов, выбор поставщиков, коммерческие результаты и записи экрана исключены. Более глубокие детали — по NDA.

## Quick Navigation / Быстрая навигация

**EN:**

| Section | Description |
| --- | --- |
| [1. Executive summary — the thesis](#1-executive-summary--the-thesis--краткое-резюме--тезис) | One problem seen three times |
| [2. The three subsystems](#2-the-three-subsystems--три-подсистемы) | Scope and mandate |
| [3. Architecture — asymmetric source of truth](#3-architecture--asymmetric-source-of-truth--архитектура--асимметричный-источник-истины) | Mirror, convergence paths, why not read live |
| [4. Architecture — a deterministic winner under a race](#4-architecture--a-deterministic-winner-under-a-race--архитектура--детерминированный-победитель-в-гонке) | Ring-all, serialized claim, idempotent fallback |
| [5. Architecture — the ownership boundary in voice AI](#5-architecture--the-ownership-boundary-in-voice-ai--архитектура--граница-владения-в-голосовом-ии) | Channel separation, report-don't-decide |
| [6. Engineering war-stories](#6-engineering-war-stories--инженерные-истории-из-боевых-условий) | Failure modes that only appear against live systems |
| [7. Recurring reliability patterns](#7-recurring-reliability-patterns--повторяющиеся-паттерны-надёжности) | What generalized across all three |
| [8. Testing](#8-testing--тестирование) | Including an agent that tests itself |
| [9. Technology](#9-technology--технологии) | What is disclosed and what is not |
| [10. What ASRP delivered](#10-what-asrp-delivered--что-поставила-asrp) | Scope of ownership |
| [11. Honest limits](#11-honest-limits--честные-ограничения) | What this page does not claim |
| [12. Deeper detail](#12-deeper-detail--более-глубокие-детали) | Available under NDA |
| [13. FAQ](#13-faq-for-client-conversations--часто-задаваемые-вопросы) | Quick answers |

**RU:**

| Раздел | Описание |
| --- | --- |
| [1. Краткое резюме — тезис](#1-executive-summary--the-thesis--краткое-резюме--тезис) | Одна задача, увиденная трижды |
| [2. Три подсистемы](#2-the-three-subsystems--три-подсистемы) | Объём и мандат |
| [3. Архитектура — асимметричный источник истины](#3-architecture--asymmetric-source-of-truth--архитектура--асимметричный-источник-истины) | Зеркало, пути сходимости, почему не читать вживую |
| [4. Архитектура — детерминированный победитель в гонке](#4-architecture--a-deterministic-winner-under-a-race--архитектура--детерминированный-победитель-в-гонке) | Ring-all, сериализованный захват, идемпотентный fallback |
| [5. Архитектура — граница владения в голосовом ИИ](#5-architecture--the-ownership-boundary-in-voice-ai--архитектура--граница-владения-в-голосовом-ии) | Разделение каналов, «сообщай, не решай» |
| [6. Инженерные истории из боевых условий](#6-engineering-war-stories--инженерные-истории-из-боевых-условий) | Отказы, видимые только против живых систем |
| [7. Повторяющиеся паттерны надёжности](#7-recurring-reliability-patterns--повторяющиеся-паттерны-надёжности) | Что обобщилось на все три |
| [8. Тестирование](#8-testing--тестирование) | Включая агента, который тестирует сам себя |
| [9. Технологии](#9-technology--технологии) | Что раскрыто и что нет |
| [10. Что поставила ASRP](#10-what-asrp-delivered--что-поставила-asrp) | Объём ответственности |
| [11. Честные ограничения](#11-honest-limits--честные-ограничения) | Чего эта страница не заявляет |
| [12. Более глубокие детали](#12-deeper-detail--более-глубокие-детали) | Доступно по NDA |
| [13. Часто задаваемые вопросы](#13-faq-for-client-conversations--часто-задаваемые-вопросы) | Быстрые ответы |

---

## 1. Executive summary — the thesis / Краткое резюме — тезис

**EN:**

ASRP delivered three subsystems for one cloud-telephony platform. They look unrelated on an org chart — an integration with an external phone system, an in-house call-routing engine, and a voice AI layer. They are the same problem.

In each one, **two or more systems each own part of the truth about a call, and none of them can be made authoritative for all of it.** The external phone system knows who is really on the line right now; the platform database knows what the interface must render. Two operators answering within milliseconds each believe they took the call. A speech model holds the conversation while the backend holds the state that the conversation is about.

The engineering work is not the API call. It is deciding **who owns which fact**, and then building the machinery that makes the separate views converge again after every delay, dropped event, duplicate, and race.

That is the through-line of the engagement, and it is what this page is about.

**RU:**

ASRP поставила три подсистемы для одной платформы облачной телефонии. По оргструктуре они выглядят несвязанными — интеграция с внешней телефонной системой, собственный движок маршрутизации вызовов и слой голосового ИИ. Это одна и та же задача.

В каждой из них **две или больше систем владеют частью истины о звонке, и ни одну нельзя сделать авторитетной для всей.** Внешняя телефонная система знает, кто реально на линии прямо сейчас; база платформы знает, что должен отрисовать интерфейс. Два оператора, ответившие с разницей в миллисекунды, оба считают, что звонок взяли они. Речевая модель ведёт разговор, а состояние, о котором этот разговор, держит backend.

Инженерная работа — не в вызове API. Она в том, чтобы решить, **кто владеет каким фактом**, и построить механизм, который возвращает разошедшиеся представления к согласию после каждой задержки, потерянного события, дубликата и гонки.

Это сквозная линия всего проекта, и именно о ней эта страница.

## 2. The three subsystems / Три подсистемы

**EN:**

The platform already had a call model, a web interface, and a first-generation queue when the engagement began. ASRP's mandate covered three additions, each carried from design through hardening.

**A — Integration with an external phone system.** Organizations whose telephony already lives on a third-party system keep using it, while the platform becomes the single interface: people log in and out of queues, pick which device rings, see who is on a call, and claim calls from one screen instead of switching to the external system's own separate portal.

**B — In-house ring-all routing.** Rather than surfacing a queued call and waiting for someone to notice and click it — the reactive model the platform started with — the platform rings every available person at once and gives the call to whoever answers first.

**C — Voice AI in the call flow.** A speech model participates in a live call to establish facts that the rigid menu preceding it could not, then reports a structured result so the backend can route the call onward.

The three were built in overlapping periods and share a frontend, a database, and a set of conventions. Subsystem B exists partly because subsystem A demonstrated the cost of keeping queue behaviour and presence outside the platform — the same state living in two places that could disagree.

**RU:**

К началу проекта у платформы уже были модель звонка, веб-интерфейс и очередь первого поколения. Мандат ASRP охватывал три дополнения, каждое — от проектирования до доведения до устойчивости.

**A — Интеграция с внешней телефонной системой.** Организации, чья телефония уже живёт на стороннем решении, продолжают им пользоваться, а платформа становится единым интерфейсом: люди входят и выходят из очередей, выбирают звонящее устройство, видят, кто на линии, и забирают звонки с одного экрана, не переключаясь на отдельный портал внешней системы.

**B — Собственная ring-all маршрутизация.** Вместо того чтобы показать звонок в очереди и ждать, пока его заметят и кликнут — реактивная модель, с которой платформа начинала, — платформа звонит всем свободным одновременно и отдаёт вызов тому, кто ответил первым.

**C — Голосовой ИИ внутри потока звонка.** Речевая модель участвует в живом звонке, чтобы установить факты, недоступные жёсткому меню перед ней, и затем сообщает структурированный результат, чтобы backend мог направить звонок дальше.

Три подсистемы строились в пересекающиеся периоды и разделяют фронтенд, базу данных и набор соглашений. Подсистема B существует отчасти потому, что подсистема A показала цену вынесения поведения очереди и присутствия за пределы платформы — одно и то же состояние в двух местах, которые могут разойтись.

## 3. Architecture — asymmetric source of truth / Архитектура — асимметричный источник истины

**EN:**

The design is deliberately **asymmetric about who owns the truth**, and that asymmetry is the key idea:

- The **external system** is authoritative for *live* external state — real queue membership and device registration.
- The **platform database** is authoritative for **interface reads**. Screens read from the database, never by calling the external system on the hot path, so the interface stays fast and is always answerable.
- **Several independent convergence paths** keep the mirror accurate: **direct mutations** when the platform itself performs an action, **inbound event webhooks** that heal the database in near-real-time, and a **periodic reconciliation pass** that reconciles against the external system's authoritative view to catch anything the events missed.

```mermaid
flowchart LR
    EXT["External phone system"]
    BE["Platform backend"]
    DB[("Platform database")]
    REC["Periodic reconciliation"]
    UI["Web interface"]
    EXT -->|"inbound event webhooks"| BE
    BE -->|"heal / reconcile"| DB
    BE -->|"platform-initiated actions"| EXT
    REC -->|"authoritative state"| EXT
    REC -->|"repair drift"| DB
    UI -->|"reads — no external round-trip"| DB
```

### Why a mirror, and not live reads?

The obvious naive design is to ask the external system, on every screen render, who is logged in and what is registered. That was rejected deliberately, for three reasons:

- **Latency and blast radius.** A supervisor dashboard refreshes constantly. Putting a third-party call on every read makes the interface as slow — and as *available* — as that third party on its worst day. A dropped or throttled response would blank the whole screen.
- **Rate limits and cost.** A third-party API is a shared, rate-limited resource. Fanning every interface read out to it does not scale to many concurrent viewers.
- **The interface needs data the external system doesn't hold.** Claim state, history, per-organization context, and the correlation back to the platform's own call records exist only on the platform side.

So the platform keeps a **local mirror** it can read instantly, and treats the hard part — *keeping the mirror true* — as an explicit, multi-path convergence problem rather than pretending it away. Events make the mirror fresh; the periodic pass makes it *eventually correct* even when an event is lost; direct mutations keep it correct on the happy path. No single path is a single point of failure.

The whole architecture in one sentence: **read locally, converge continuously, and never let a reconciliation step destroy valid live state.**

**RU:**

Дизайн намеренно **асимметричен в вопросе о том, кто владеет истиной**, и именно эта асимметрия — ключевая идея:

- **Внешняя система** авторитетна для *живого* внешнего состояния — реального членства в очереди и регистрации устройств.
- **База данных платформы** авторитетна для **чтения в интерфейсе**. Экраны читают из базы, никогда не обращаясь к внешней системе на горячем пути, поэтому интерфейс остаётся быстрым и всегда отвечает.
- **Несколько независимых путей сходимости** удерживают точность зеркала: **прямые мутации**, когда действие выполняет сама платформа, **входящие вебхуки событий**, лечащие базу почти в реальном времени, и **периодическая сверка** с авторитетным представлением внешней системы, улавливающая всё, что события не донесли.

```mermaid
flowchart LR
    EXT["Внешняя телефонная система"]
    BE["Backend платформы"]
    DB[("База данных платформы")]
    REC["Периодическая сверка"]
    UI["Веб-интерфейс"]
    EXT -->|"входящие вебхуки событий"| BE
    BE -->|"лечение / сверка"| DB
    BE -->|"действия платформы"| EXT
    REC -->|"авторитетное состояние"| EXT
    REC -->|"устранение расхождений"| DB
    UI -->|"чтение — без похода наружу"| DB
```

### Почему зеркало, а не чтение вживую?

Очевидный наивный дизайн: при каждом рендере экрана спрашивать у внешней системы, кто залогинен и что зарегистрировано. Этот путь отвергнут сознательно, по трём причинам:

- **Задержка и радиус поражения.** Дашборд супервайзера обновляется постоянно. Сторонний вызов на каждом чтении делает интерфейс таким же медленным — и таким же *доступным*, — как третья сторона в её худший день. Оборванный или задросселенный ответ обнулил бы весь экран.
- **Лимиты запросов и стоимость.** Стороннее API — общий ресурс с ограничением частоты. Направлять к нему каждое чтение интерфейса не масштабируется на множество одновременных зрителей.
- **Интерфейсу нужны данные, которых у внешней системы нет.** Состояние «забрано», история, контекст организации и связь с собственными записями звонков платформы существуют только на стороне платформы.

Поэтому платформа держит **локальное зеркало**, читаемое мгновенно, и рассматривает самую сложную часть — *поддержание истинности зеркала* — как явную многопутевую задачу сходимости, а не игнорирует её. События делают зеркало свежим; периодическая сверка делает его *со временем корректным* даже при потере события; прямые мутации держат корректность на счастливом пути. Ни один путь не является единой точкой отказа.

Вся архитектура в одном предложении: **читать локально, непрерывно сходиться и никогда не позволять шагу сверки разрушить достоверное живое состояние.**

## 4. Architecture — a deterministic winner under a race / Архитектура — детерминированный победитель в гонке

**EN:**

The in-house routing engine rings every eligible person at once and bridges the caller to whoever answers first. The distinctive property is **deterministic first-to-answer under a genuine race**: two people can answer within milliseconds of each other and exactly one wins, with no double-answer and no dropped caller.

That guarantee is the product of three mechanisms working together, not one trick:

- **Serialized claiming.** Every claim attempt runs inside a distributed lock keyed to the call. The first answer to acquire the lock wins and is bridged; every later one finds the call already claimed and its leg is hung up cleanly. A second winner is structurally impossible, not merely unlikely.
- **Gating re-checked at three independent points.** A two-level enablement gate — one flag at the organization level, one per phone number — is evaluated at call entry, again at claim, and again on the fallback path, so a configuration change mid-call cannot strand a call on an inconsistent path. Rejections are logged with a reason rather than failing silently.
- **Idempotent fallback.** When nobody answers within the ring timeout, the fallback route fires exactly once, guarded by a deduplication key, so a retried or duplicated webhook cannot route the same caller twice. With no fallback destination configured, the caller hears a graceful message rather than dead air, and the missing route is logged.

### Why build this in-house

Continuing to lean on the external system was the obvious alternative. Building the queue inside the platform was recommended for concrete reasons, not preference:

- **One source of truth for presence.** Login state already lived in the platform. An external queue maintains its *own* presence, so the two drift apart. An in-house queue reads exactly the state the interface shows.
- **Observability.** Every routing decision — who was eligible, who was rung, who won, why a fallback fired — becomes a structured event in the platform's own logs, rather than an opaque outcome from a third party.
- **The claim semantics are specific.** "Ring everyone, first *answer* wins, exactly one winner, drop the rest, fall back idempotently" is a precise contract. Owning the dial and the lock lets that contract be enforced and tested directly; delegating it means inheriting whatever the third party happens to do.

The tradeoff, accepted deliberately: the platform now owns hard telephony problems — simultaneous-answer races, answer supervision, fallback idempotency — that a third-party system would have hidden. §6.4 is honest about where that bites.

**RU:**

Собственный движок маршрутизации звонит всем подходящим одновременно и соединяет звонящего с тем, кто ответил первым. Отличительное свойство — **детерминированный «первый ответивший побеждает» в настоящей гонке**: два человека могут ответить с разницей в миллисекунды, и побеждает ровно один, без двойного ответа и без потери звонящего.

Эта гарантия обеспечивается тремя механизмами вместе, а не одним приёмом:

- **Сериализованный захват.** Каждая попытка захвата выполняется внутри распределённой блокировки, привязанной к звонку. Первый ответ, получивший блокировку, побеждает и соединяется; любой последующий обнаруживает звонок уже захваченным, и его линия аккуратно завершается. Второй победитель структурно невозможен, а не просто маловероятен.
- **Гейтинг, перепроверяемый в трёх независимых точках.** Двухуровневый гейт включения — флаг на уровне организации и флаг на номер — вычисляется при входе звонка, повторно при захвате и повторно на пути fallback, так что изменение конфигурации в середине звонка не может оставить звонок на несогласованном пути. Отказы логируются с причиной, а не проваливаются молча.
- **Идемпотентный fallback.** Когда никто не отвечает в течение таймаута, резервный маршрут срабатывает ровно один раз, защищённый ключом дедупликации, поэтому повторный или дублирующийся вебхук не может отправить звонящего дважды. Если резервное направление не настроено, звонящий слышит корректное сообщение вместо тишины, а отсутствие маршрута логируется.

### Почему это строилось внутри платформы

Очевидной альтернативой было продолжать опираться на внешнюю систему. Строить очередь внутри платформы рекомендовано по конкретным причинам, а не из предпочтения:

- **Единый источник истины для присутствия.** Состояние входа уже жило в платформе. Внешняя очередь ведёт *своё* присутствие, из-за чего эти два расходятся. Собственная очередь читает ровно то состояние, которое показывает интерфейс.
- **Наблюдаемость.** Каждое решение маршрутизации — кто подходил, кому звонили, кто выиграл, почему сработал fallback — становится структурированным событием в собственных логах платформы, а не непрозрачным результатом от третьей стороны.
- **Семантика захвата специфична.** «Позвонить всем, первый *ответ* побеждает, ровно один победитель, остальных сбросить, fallback идемпотентно» — точный контракт. Владение набором и блокировкой позволяет обеспечить и напрямую протестировать этот контракт; делегирование означает наследование того, что делает третья сторона по своему усмотрению.

Компромисс, принятый осознанно: платформа теперь сама владеет сложными телефонными задачами — гонками при одновременном ответе, супервизией ответа, идемпотентностью fallback, — которые сторонняя система скрыла бы. §6.4 честно говорит, где это создаёт трудности.

## 5. Architecture — the ownership boundary in voice AI / Архитектура — граница владения в голосовом ИИ

**EN:**

A speech model participates in a live call without owning it. Two design decisions carry most of the weight.

**Channel separation.** The model and the backend communicate over **four independent channels**, each a different protocol with a different job: bidirectional **audio** between the media gateway and the model; **tool calls** from the model to the backend over authenticated HTTP; **lifecycle events** delivered as signed webhooks so the backend tracks call state independently of the conversation; and a **data connection** carrying real-time transcript and control messages. Separating them is what makes the integration diagnosable — a failure localizes to one channel instead of presenting as "something is wrong with the AI."

**Report, don't decide.** The ownership rule is explicit and enforced: the telephony layer owns the call leg, the model owns the dialogue, the backend owns state, policy, and routing. The model *reports* what it understood; the backend decides what happens next. Concretely, the model may not end the call, may not store business data in its own memory, and may not introduce facts the caller did not state — every reported value is grounded in a backend lookup. Lookups run against the platform's own deterministic query path rather than a vector store, so results are reproducible and auditable.

**Narrow beats broad.** The agent that shipped was deliberately narrow and on-rails, attached to the call only at one specific decision point rather than acting as a general assistant. That was a finding, not a starting assumption: as one agent's remit grew — classify the reason for the call, identify the party, resolve the record, handle every edge case — its quality on each individual task got *worse*. A bigger remit made a weaker agent. The design decision was to decompose into a set of focused agents that hand the call off to one another until it reaches a human, and to ship the first of them rather than a monolith.

The whole path sits behind a single flag, with automatic per-number fallback to the deterministic menu on any failure — so the feature can be disabled instantly, without a deploy.

**RU:**

Речевая модель участвует в живом звонке, не владея им. Основной вес несут два проектных решения.

**Разделение каналов.** Модель и backend общаются по **четырём независимым каналам**, каждый — отдельный протокол со своей задачей: двунаправленное **аудио** между медиашлюзом и моделью; **вызовы инструментов** от модели к backend по аутентифицированному HTTP; **события жизненного цикла**, доставляемые подписанными вебхуками, чтобы backend отслеживал состояние звонка независимо от диалога; и **соединение данных**, несущее транскрипт и управляющие сообщения в реальном времени. Именно разделение делает интеграцию диагностируемой — сбой локализуется в одном канале, а не выглядит как «что-то не так с ИИ».

**Сообщай, а не решай.** Правило владения задано явно и проверяется: слой телефонии владеет линией звонка, модель — диалогом, backend — состоянием, политикой и маршрутизацией. Модель *сообщает*, что она поняла; решение о следующем шаге принимает backend. Конкретно: модель не может завершить звонок, не может хранить бизнес-данные в собственной памяти и не может привносить факты, которых звонящий не называл — каждое сообщаемое значение обосновано поиском в backend. Поиск идёт по собственному детерминированному пути запросов платформы, а не через векторное хранилище, поэтому результаты воспроизводимы и проверяемы.

**Узкий лучше широкого.** Поставленный агент намеренно узок и работает «по рельсам», подключаясь к звонку только в одной конкретной точке принятия решения, а не выступая универсальным помощником. Это было находкой, а не исходным допущением: по мере роста зоны ответственности одного агента — классифицировать причину звонка, идентифицировать сторону, разрешить запись, обработать все граничные случаи — качество выполнения каждой отдельной задачи *ухудшалось*. Более широкий мандат давал более слабого агента. Проектное решение — декомпозировать в набор узких агентов, передающих звонок друг другу, пока он не дойдёт до человека, и поставить первого из них, а не монолит.

Весь путь закрыт единым флагом, с автоматическим откатом по номеру к детерминированному меню при любом сбое — фичу можно выключить мгновенно, без деплоя.

## 6. Engineering war-stories / Инженерные истории из боевых условий

**EN:**

The interesting parts were the failure modes that only show up against a live system. Five worth telling — each as problem → diagnosis → fix.

### 6.1 The event that beat us to the write

**Problem.** Queue calls answer *very* fast. In production the external system would announce that a call was already active **before** the platform had finished writing the key needed to correlate that announcement to the right call. The lookup found nothing, and the event — the one that assigns the call to the person who answered — was simply lost. Calls showed as unclaimed on screen even though a human was already talking.

**Diagnosis.** A classic distributed race: two independent producers, no ordering guarantee between them. On slow calls the key won by timing luck; on fast calls the event won. It was never going to be fixed by writing faster.

**Fix — buffer and replay.** An event that cannot be correlated yet is **buffered with a bounded TTL** instead of being dropped. The moment the correlation key *is* written, the platform **replays** the buffered events for that call. The replay path drains the buffer atomically, re-processes each item with **per-item error isolation**, and **re-queues** anything that still cannot be matched rather than losing it. Early, late, and duplicated events all become safe, and correlation becomes order-independent. This was the single most-hardened piece of the integration.

### 6.2 The database that fell behind

**Problem.** The mirror was built on an implicit assumption that the platform is always "ahead" — it performs an action, then the external system confirms. But drift happens in the *other* direction too: the external system considers someone active while the platform database has no record at all, after a missed event, a restart, or a change made directly on the external side. They were live externally and invisible internally.

**Diagnosis.** Treating the database as strictly downstream of platform-initiated actions was wrong. The external system is authoritative for live state, so *the platform must be willing to learn state it did not itself create.*

**Fix — heal in both directions.** On an inbound registration event, the platform checks the external system's authoritative view; if that view shows an active state the database lacks, the platform **creates the missing record** and returns early so the general handler cannot immediately overwrite it. Healing became symmetric — an event can *create* a missing record as readily as it *closes* an invalid one — and every decision is validated against the authoritative view, so a stale notification cannot manufacture a phantom. A dedicated **active-call protection** rule was added alongside: someone who looks unavailable but is genuinely mid-call is never logged out; the call event resolves their state instead.

### 6.3 The claim that survived a failed transfer

**Problem.** Claiming a queue call is two steps: mark it claimed locally, then ask the external system to transfer the live call. When the second step failed — an unsuccessful response, or missing routing data — the first had already committed. The result was a **silent false positive**: the interface showed a call claimed by someone who was never actually connected.

**Diagnosis.** A local mutation and a remote side-effect were being treated as if they always succeed together. They don't, and local state must not outlive a failed remote step.

**Fix — roll back and raise.** The claim path now treats the remote transfer as the point of no return. If it returns unsuccessful, throws, or the required data is missing, the platform **rolls the local claim back** and **raises a claim-failed error** so the interface reflects reality. The whole claim is serialized under a distributed lock, so two people cannot claim the same call concurrently. A false "claimed" state can no longer persist behind a failed transfer.

### 6.4 The queue we shipped, reverted, and rebuilt

The most instructive part of the routing work is that the architecture in §4 is **not** the first one built and merged.

**First attempt (merged).** The initial proof-of-concept solved ring-all with a conference bridge plus an explicit "press a key to accept" step. It came with its own routes, a dedicated events table, a migration, and a large design document. It was completed and merged.

**The pivot.** That entire merge was then **fully reverted** — service, routes, migration, events table, and design document removed together — and the codebase returned to having no in-house queue at all. The reason was a delivery decision, not a technical dead end: the same need was already being met on the external-system path being built in parallel, so the in-house queue was shelved rather than hardened alongside it. Set aside, not abandoned.

**Rebuild.** The approach was later revived and rebuilt on a deliberately different architecture: no conference bridge and **no keypad step**. Acceptance became automatic on answer — the fastest pickup wins the lock — because forcing an explicit keypress added friction to the exact fast path the queue exists to optimize. The data model was kept deliberately lean: the rebuild sat on the first-generation queue's existing configuration, adding **zero new columns** to it and introducing only the tables it genuinely needed.

**The honest twist.** Removing the keypress is right for the person answering, and it is exactly what makes answer supervision hard: without a human keypress, the system must infer "a human answered" from the carrier's answer signal — and some route types signal answered before a person is actually on the line. That remained the primary hardening item. The discarded design would have side-stepped it; the better experience was chosen anyway, which frames the remaining work precisely instead of pretending it away.

### 6.5 What a noisy voice channel does to structured data

Three failure modes in the voice layer shared one root cause — a model inferring where it should have been constrained.

**Spoken digit strings did not survive the phone line.** Digit sequences are exactly the input a phone-audio channel garbles: dropped digits, transpositions, static. Session analysis surfaced this as a recurring failure, and it directly informed the decision to keep the shipped agent narrow: an agent asked to get an identifier *and* a classification *and* a record right in one pass had nowhere to absorb that error. The mitigation is a confidence threshold — below it, ask one clarifying question instead of guessing — not audio-level correction.

**Natural dates did not parse the way people said them.** "Tomorrow," "next Friday," "day after tomorrow" are trivial to a human and ambiguous to a model unless anchored. Early behaviour sometimes passed the caller's words straight through, or resolved a relative date against the wrong reference point. The fix carries an explicit current-date anchor plus a worked conversion table and paired correct/incorrect examples, so normalization is a hard rule applied before any tool sees the value — never an inference made on the fly.

**The model filled in details nobody had said.** The clearest hallucination risk was not fabricated business data — the guardrails in §5 rule that out structurally — it was smaller: filling in a field the caller had not actually mentioned, inferring it from context. The fix is a blunt policy enforced field by field: use *only* what the caller explicitly said, even when the missing value seems obvious.

A fourth, different in kind: **tool-call latency read as a dropped line.** Every lookup is a network round trip, and a silent multi-hundred-millisecond gap on a phone call sounds like a hang-up. Rather than waiting for the result before speaking, the model speaks a short bridging phrase **while** the call is in flight — voice and tool call concurrent, not sequential. Getting that order wrong is called out as incorrect behaviour in the prompt's own worked examples.

**RU:**

Самыми интересными были отказы, которые проявляются только против живой системы. Стоит рассказать о пяти — каждый по схеме проблема → диагностика → исправление.

### 6.1 Событие, опередившее нашу запись

**Проблема.** Звонки из очереди отвечаются *очень* быстро. В продакшене внешняя система объявляла звонок уже активным **до того**, как платформа успевала дописать ключ, нужный для сопоставления этого объявления с нужным звонком. Поиск не находил ничего, и событие — то самое, что назначает звонок ответившему, — просто терялось. Звонки отображались незабранными, хотя человек уже разговаривал.

**Диагностика.** Классическая распределённая гонка: два независимых производителя без гарантии порядка между ними. На медленных звонках ключ выигрывал по удаче со временем; на быстрых выигрывало событие. Решить это записью «побыстрее» было невозможно.

**Исправление — буферизация и повтор.** Событие, которое пока нельзя сопоставить, **буферизуется с ограниченным TTL** вместо отбрасывания. В момент, когда ключ корреляции *всё же* записан, платформа **повторно проигрывает** буферизованные события этого звонка. Путь повтора атомарно опустошает буфер, повторно обрабатывает каждый элемент с **изоляцией ошибок по элементам** и **возвращает в очередь** всё, что по-прежнему не сопоставляется, вместо потери. Ранние, поздние и дублирующиеся события становятся безопасными, а корреляция — не зависящей от порядка. Это самая доработанная часть всей интеграции.

### 6.2 База данных, отставшая от внешней системы

**Проблема.** Зеркало строилось на неявном допущении, что платформа всегда «опережает»: она выполняет действие, затем внешняя система подтверждает. Но расхождение случается и в *обратную* сторону: внешняя система считает кого-то активным, а в базе платформы нет вообще никакой записи — после пропущенного события, перезапуска или изменения, сделанного напрямую на внешней стороне. Снаружи человек активен, внутри невидим.

**Диагностика.** Считать базу строго нижестоящей по отношению к действиям платформы было ошибкой. Внешняя система авторитетна для живого состояния, поэтому *платформа должна быть готова узнавать состояние, которое сама не создавала*.

**Исправление — лечение в обе стороны.** При входящем событии регистрации платформа сверяется с авторитетным представлением внешней системы; если оно показывает активное состояние, которого в базе нет, платформа **создаёт недостающую запись** и завершает обработку раньше, чтобы общий обработчик не перезаписал её немедленно. Лечение стало симметричным — событие может как *создать* недостающую запись, так и *закрыть* недействительную, — и каждое решение проверяется по авторитетному представлению, поэтому устаревшее уведомление не может создать фантом. Рядом добавлено выделенное правило **защиты активного звонка**: того, кто выглядит недоступным, но реально находится на звонке, никогда не выводят из системы — его состояние разрешается событием звонка.

### 6.3 Взятие звонка, пережившее неудачный перевод

**Проблема.** Взятие звонка из очереди — два шага: пометить взятым локально, затем попросить внешнюю систему перевести живой звонок. Когда второй шаг не удавался — неуспешный ответ или отсутствие данных маршрутизации, — первый уже был зафиксирован. Результат — **тихий ложноположительный результат**: интерфейс показывал звонок взятым тем, кто на самом деле не был соединён.

**Диагностика.** Локальная мутация и удалённый побочный эффект трактовались так, будто всегда завершаются успешно вместе. Это не так, и локальное состояние не должно переживать неудачный удалённый шаг.

**Исправление — откатить и поднять ошибку.** Путь взятия трактует удалённый перевод как точку невозврата. Если он возвращает неуспех, выбрасывает исключение или отсутствуют необходимые данные, платформа **откатывает локальное взятие** и **поднимает ошибку неудачного взятия**, чтобы интерфейс отражал реальность. Всё взятие сериализуется под распределённой блокировкой, так что двое не могут взять один звонок одновременно. Ложное состояние «взято» больше не сохраняется за неудачным переводом.

### 6.4 Очередь, которую выпустили, откатили и перестроили

Самое поучительное в работе над маршрутизацией — что архитектура из §4 **не** первая, которая была построена и влита.

**Первая попытка (влита).** Изначальный прототип решал ring-all через конференц-мост плюс явный шаг «нажмите клавишу, чтобы принять». Он поставлялся со своими маршрутами, отдельной таблицей событий, миграцией и большим проектным документом. Он был завершён и влит.

**Разворот.** Весь этот merge затем **полностью откачен** — сервис, маршруты, миграция, таблица событий и проектный документ удалены вместе, — и кодовая база вернулась к состоянию без собственной очереди. Причина — решение по срокам поставки, а не технический тупик: та же потребность уже удовлетворялась на параллельно строившемся пути внешней системы, поэтому собственную очередь отложили, а не стали доводить вторым фронтом. Отложили, а не забросили.

**Перестройка.** Подход позже возродили и перестроили по намеренно другой архитектуре: без конференц-моста и **без шага с клавиатурой**. Подтверждение стало автоматическим при ответе — самый быстрый ответ забирает блокировку, — потому что принудительное нажатие клавиши добавляло трение ровно на том быстром пути, который очередь и призвана оптимизировать. Модель данных сохранили намеренно скромной: перестройка легла на существующую конфигурацию очереди первого поколения, добавив **ноль новых колонок** и введя только действительно нужные таблицы.

**Честный поворот.** Убрать нажатие клавиши правильно для отвечающего человека, и именно это делает супервизию ответа сложной: без нажатия система вынуждена выводить «человек ответил» из сигнала ответа оператора связи — а некоторые типы маршрутов сигнализируют «отвечено» до того, как человек взял трубку. Это оставалось главным пунктом доработки. Отброшенная конструкция обошла бы проблему стороной; лучший опыт всё равно был выбран, что точно формулирует оставшуюся работу вместо того, чтобы делать вид, что её нет.

### 6.5 Что зашумлённый голосовой канал делает со структурными данными

Три отказа в голосовом слое имели общий корень — модель выводила там, где её следовало ограничить.

**Произнесённые цифровые последовательности не переживали телефонную линию.** Последовательности цифр — ровно тот вход, который телефонный аудиоканал искажает: пропуски, перестановки, помехи. Анализ сессий выявил это как повторяющийся отказ, и он напрямую повлиял на решение держать поставленного агента узким: агенту, которому нужно за один проход правильно получить идентификатор, *и* классификацию, *и* запись, было некуда поглотить эту ошибку. Смягчение — порог уверенности: ниже него задать один уточняющий вопрос вместо догадки, а не коррекция на уровне аудио.

**Естественные даты разбирались не так, как их произносили.** «Завтра», «в следующую пятницу», «послезавтра» тривиальны для человека и неоднозначны для модели без якоря. Раннее поведение иногда передавало слова звонящего напрямую или разрешало относительную дату относительно неверной точки отсчёта. Исправление несёт явный якорь текущей даты плюс разобранную таблицу преобразований и парные примеры «правильно/неправильно», так что нормализация — жёсткое правило до того, как значение увидит хоть один инструмент, а не вывод на лету.

**Модель дозаполняла детали, которых никто не называл.** Самым явным риском галлюцинации была не выдумка бизнес-данных — это структурно исключено ограничениями из §5, — а нечто мельче: заполнение поля, которое звонящий не упоминал, выводя его из контекста. Исправление — прямолинейная политика поле за полем: использовать *только* явно названное, даже когда недостающее значение кажется очевидным.

Четвёртый случай, иной по природе: **задержка вызова инструмента звучала как обрыв линии.** Каждый поиск — сетевой round-trip, и молчание в несколько сотен миллисекунд на звонке слышится как разрыв. Вместо ожидания результата перед речью модель произносит короткую связующую фразу **во время** вызова — голос и вызов идут параллельно, а не последовательно. Обратный порядок прямо обозначен как неверное поведение в разобранных примерах промпта.

## 7. Recurring reliability patterns / Повторяющиеся паттерны надёжности

**EN:**

Written once here because they recur across all three subsystems.

- **Multi-path convergence.** Direct mutation, inbound events, and periodic reconciliation together keep separate views aligned; no single path is a single point of failure.
- **Healing in both directions.** An event can create missing state as readily as it closes invalid state — and every decision is validated against the authoritative view before it is applied.
- **Never destroy valid live state.** Reconciliation carries an explicit protection rule so a transient or stale signal cannot close something genuinely in progress.
- **Invariants enforced twice.** The one-active-record-per-scope rule lives both as a database constraint and in transactional helpers, so a race cannot produce a duplicate.
- **One shared definition of a contested predicate.** A single definition of what "active" really means is used identically by the interface, the event handlers, and the reconciliation pass, so the three cannot drift apart by each interpreting it slightly differently.
- **Idempotent writes everywhere.** Event and transcript persistence, fallback routing, and replay all tolerate retries and duplicates without corrupting state.
- **Concurrency-safe credential handling.** Token refresh is guarded by both an in-process guard and a distributed lock, with proactive refresh and a transparent one-shot retry on expiry, so many instances never refresh at once.
- **Structured lifecycle logging.** Every stage emits a structured event, so a routing outcome can be reconstructed after the fact rather than inferred.

**RU:**

Записано здесь один раз, потому что повторяется во всех трёх подсистемах.

- **Многопутевая сходимость.** Прямая мутация, входящие события и периодическая сверка вместе удерживают разные представления согласованными; ни один путь не является единой точкой отказа.
- **Лечение в обе стороны.** Событие может создать недостающее состояние так же легко, как закрыть недействительное, — и каждое решение проверяется по авторитетному представлению перед применением.
- **Никогда не разрушать достоверное живое состояние.** Сверка несёт явное правило защиты, чтобы временный или устаревший сигнал не мог закрыть то, что реально происходит.
- **Инварианты, обеспеченные дважды.** Правило «одна активная запись на область» живёт и как ограничение базы данных, и в транзакционных помощниках, поэтому гонка не может породить дубликат.
- **Одно общее определение спорного предиката.** Единое определение того, что значит «активен», используется одинаково интерфейсом, обработчиками событий и сверкой, поэтому эти трое не могут разойтись, трактуя его чуть по-разному.
- **Идемпотентная запись везде.** Сохранение событий и транскриптов, маршрутизация fallback и повтор — всё переносит ретраи и дубликаты, не портя состояние.
- **Конкурентно-безопасная работа с учётными данными.** Обновление токена защищено и внутрипроцессным барьером, и распределённой блокировкой, с проактивным обновлением и прозрачным одноразовым повтором при истечении, поэтому множество инстансов никогда не обновляют его одновременно.
- **Структурированное логирование жизненного цикла.** Каждый этап генерирует структурированное событие, поэтому результат маршрутизации можно восстановить постфактум, а не додумывать.

## 8. Testing / Тестирование

**EN:**

The routing engine is covered by an automated suite over the scenarios that actually matter: nobody logged in → hold for a manual claim; one person → claim via the confirmation path; two racing → exactly one wins the lock; dial failure → fallback fires; caller hangs up while ringing → clean cleanup with neither claim nor fallback.

The voice layer needed something different. Iterating on a voice agent by hand is slow: place a call, talk to it, guess what went wrong, edit, call again. ASRP built a standalone framework that closes that loop programmatically — it sets a scenario, places the call, monitors the model's reasoning and tool calls live, grades the result against explicit assertions, and applies the fix, then repeats. Runs can go direct to the model for fast behavioural debugging, or through the full telephony pipeline for end-to-end verification including the resulting backend state. Every run is recorded — transcript, events, and the exact instructions in force — producing a corpus for regression review. That corpus is what surfaced the digit-transcription and date-parsing failures in §6.5; they were found by analysis, not by a caller complaining.

The framework lives in a separate repository with no production dependency, so the tooling never ships into production code.

**RU:**

Движок маршрутизации покрыт автоматизированным набором по сценариям, которые действительно важны: никто не залогинен → удержание для ручного захвата; один человек → захват через путь подтверждения; двое в гонке → блокировку выигрывает ровно один; сбой набора → срабатывает fallback; звонящий кладёт трубку во время дозвона → чистая очистка без захвата и без fallback.

Голосовому слою нужно было другое. Итерировать голосового агента вручную медленно: позвонить, поговорить, догадаться, что пошло не так, отредактировать, позвонить снова. ASRP построила отдельный фреймворк, программно замыкающий этот контур: он задаёт сценарий, совершает звонок, вживую наблюдает рассуждения модели и вызовы инструментов, оценивает результат по явным утверждениям и применяет исправление, затем повторяет. Прогоны идут либо напрямую к модели для быстрой отладки поведения, либо через полный телефонный конвейер для сквозной проверки, включая результирующее состояние backend. Каждый прогон записывается — транскрипт, события и точные действовавшие инструкции, — образуя корпус для регрессионного разбора. Именно этот корпус выявил отказы с распознаванием цифр и разбором дат из §6.5; они найдены анализом, а не жалобой звонящего.

Фреймворк живёт в отдельном репозитории без зависимости от продакшна, поэтому инструментарий никогда не попадает в продакшн-код.

## 9. Technology / Технологии

**EN:**

TypeScript on Node.js, with [Jambonz](https://www.jambonz.org/) as the programmable-voice layer, Redis for distributed locks and buffering, and MySQL for platform state.

Specific vendor choices — carrier, external phone system, speech-AI provider, database hosting, and the supporting runtime and messaging components — are part of the client's architecture and are not published here. Neither are table names, column names, internal tool and event names, model identifiers, or configuration defaults. The design decisions above are stated in a way that does not depend on any of them.

**RU:**

TypeScript на Node.js, [Jambonz](https://www.jambonz.org/) в качестве слоя программируемой голосовой связи, Redis для распределённых блокировок и буферизации, MySQL для состояния платформы.

Конкретный выбор поставщиков — оператор связи, внешняя телефонная система, провайдер речевого ИИ, хостинг базы данных, а также вспомогательные компоненты рантайма и обмена сообщениями — относится к архитектуре клиента и здесь не публикуется. Не публикуются и имена таблиц, имена колонок, внутренние имена инструментов и событий, идентификаторы моделей и значения конфигурации по умолчанию. Проектные решения выше сформулированы так, что не зависят ни от одного из них.

## 10. What ASRP delivered / Что поставила ASRP

**EN:**

- The **asymmetric source-of-truth model** and the multi-path convergence design that keeps separate views aligned.
- The full **presence flow** — queue login and logout, device selection with two-sided confirmation, and live status pushed to both individual and supervisor screens.
- **Call correlation** — matching events from an external system to the right call on the platform when no ordering between the two signals is guaranteed — including the buffer-and-replay path that makes it order-independent.
- **Self-healing reconciliation**, including repair in both directions and protection against reconciliation closing state that is genuinely live.
- The **ring-all routing engine** with lock-serialized claiming, layered gating re-checked at three points, and idempotent fallback.
- **Failure-tolerant claiming** — rolling back a local claim when the remote step fails, rather than leaving a false positive on screen.
- **Concurrency-safe credential handling** for the external integration.
- The **voice AI call layer** — channel separation, the ownership boundary, and the structural constraints that keep the model from inventing data.
- A **self-testing framework** for the voice agent, where scripted sessions surface failure modes that manual testing does not reach.
- **Real-time delivery to the interface** for presence, queue, and transcript events.

Across all three subsystems ASRP carried the work from design through implementation to a dedicated hardening cycle, including a self-initiated review-and-remediation pass over the external-integration subsystem.

**RU:**

- **Асимметричная модель источника истины** и многопутевая схема сходимости, удерживающая разные представления согласованными.
- Полный **поток присутствия** — вход и выход из очереди, выбор устройства с двусторонним подтверждением, живой статус на экранах и участника, и супервайзера.
- **Корреляция звонков** — сопоставление событий внешней системы с нужным звонком платформы при отсутствии гарантий порядка между двумя сигналами — включая путь буферизации и повтора, делающий её независимой от порядка.
- **Самовосстанавливающаяся сверка**, включая лечение в обе стороны и защиту от закрытия состояния, которое реально живо.
- **Движок ring-all маршрутизации** с захватом под распределённой блокировкой, многоуровневым гейтингом, перепроверяемым в трёх точках, и идемпотентным fallback.
- **Устойчивое к сбоям взятие звонка** — откат локального захвата при неудаче удалённого шага вместо ложноположительного результата на экране.
- **Конкурентно-безопасная работа с учётными данными** для внешней интеграции.
- **Слой голосового ИИ** — разделение каналов, граница владения и структурные ограничения, не дающие модели выдумывать данные.
- **Фреймворк самотестирования** голосового агента: сценарные сессии выявляют режимы отказа, до которых ручное тестирование не доходит.
- **Доставка в интерфейс в реальном времени** для событий присутствия, очереди и транскрипта.

По всем трём подсистемам ASRP вела работу от проектирования через реализацию до отдельного цикла доведения до устойчивости, включая самостоятельно инициированный проход по анализу и устранению недостатков подсистемы внешней интеграции.

## 11. Honest limits / Честные ограничения

**EN:**

This page claims engineering scope, not business outcomes. No adoption, latency, or utilization figures are given, because none were measured on production-scale traffic during the engagement — those numbers do not exist, and inventing them would be worse than their absence.

Where a subsystem reached a pilot rather than general availability, it is described as a pilot. Known unfinished work is named rather than papered over: answer supervision across every route type (§6.4), and a read/write scoping edge that grows subtler as an organization runs more queues simultaneously.

The engagement concluded in July 2026. ASRP does not claim the current state of any of these subsystems after that date, and does not characterize the client's decisions about them.

**RU:**

Эта страница заявляет инженерный объём работ, а не бизнес-результаты. Никаких показателей внедрения, задержек или загрузки не приводится, поскольку ни один не измерялся на продакшн-трафике в масштабе в течение проекта — этих цифр не существует, и выдумать их было бы хуже, чем их отсутствие.

Там, где подсистема дошла до пилота, а не до общей доступности, она так и описана — как пилот. Известная незавершённая работа названа, а не замята: супервизия ответа на всех типах маршрутов (§6.4) и нюанс разграничения чтения/записи, который становится тоньше по мере роста числа одновременно работающих очередей организации.

Проект завершился в июле 2026 года. ASRP не делает заявлений о текущем состоянии этих подсистем после этой даты и не характеризует решения клиента в их отношении.

## 12. Deeper detail / Более глубокие детали

**EN:**

Architecture diagrams, the correlation mechanism, data models, production failure modes and their fixes, the self-testing framework, and recorded walkthroughs are maintained in ASRP's engineering reference and are available under NDA: **info@asrp.tech**

**RU:**

Диаграммы архитектуры, механизм корреляции, модели данных, продакшн-режимы отказов и их устранение, фреймворк самотестирования и записи разборов поддерживаются в инженерном справочнике ASRP и доступны по NDA: **info@asrp.tech**

## 13. FAQ (for client conversations) / Часто задаваемые вопросы

**EN:**

**Q: Why is the client not named?**
Client identity and implementation detail are covered by confidentiality obligations that survive the engagement. What is published here is ASRP's engineering approach and the class of problem solved. Anything further is available under NDA.

**Q: Why present three subsystems as one case?**
Because they are one problem seen three times. Splitting them made each look like a separate integration task and hid what they have in common — which is the part worth hiring for.

**Q: Two systems each hold state — how do you keep them from diverging?**
An asymmetric source-of-truth model plus several independent convergence paths: the platform performs direct mutations, the external system pushes events that heal the database in near-real-time, and a periodic pass reconciles against the authoritative view to catch anything missed. Healing works in both directions, and no path is a single point of failure.

**Q: What stops two people from both getting the same call?**
A distributed lock keyed to the call. The first answered leg claims it inside the lock; any later leg finds the call already claimed and is hung up. Exactly one winner, deterministically — and if the subsequent transfer fails, the claim is rolled back rather than left standing.

**Q: What was the hardest problem?**
Correlation under a race — specifically, fast-answering queue calls announcing themselves before the platform had written the key needed to correlate the announcement. Solved with buffer-and-replay, which makes correlation order-independent rather than merely faster (§6.1).

**Q: How do you stop a voice model from inventing data?**
Structurally, not by asking it nicely. The model cannot end the call, cannot store business data in its own memory, and cannot report a value that did not come from a backend lookup. Lookups run against a deterministic query path, not a vector store. On top of that, a field-by-field policy forbids filling in anything the caller did not explicitly say.

**Q: What happens if the AI fails mid-call?**
Automatic per-number fallback to the deterministic menu. The whole path is behind a single flag and can be disabled instantly, without a deploy.

**Q: What is actually transferable from this to another platform?**
The approach, not the code. Deciding which system owns which fact, designing convergence so no single path is a point of failure, and making a race resolve deterministically are design problems that recur in any integration where two systems hold live state. The implementations here belong to the client.

**Q: Was any of this measured in production?**
No production-scale figures are claimed. See §11.

**Q: Can you show the system?**
Recorded walkthroughs exist and are available under NDA. They are not published, because they show a client's product.

**RU:**

**В: Почему клиент не назван?**
Личность клиента и детали реализации закрыты обязательствами о конфиденциальности, которые действуют и после завершения проекта. Здесь опубликован инженерный подход ASRP и класс решённых задач. Всё остальное — по NDA.

**В: Почему три подсистемы поданы одним кейсом?**
Потому что это одна задача, увиденная трижды. Разделение делало каждую похожей на отдельную интеграционную работу и скрывало общее — то есть ровно то, ради чего нанимают.

**В: Две системы хранят состояние — как вы не даёте им разойтись?**
Асимметричная модель источника истины плюс несколько независимых путей сходимости: платформа выполняет прямые мутации, внешняя система проталкивает события, лечащие базу почти в реальном времени, а периодическая сверка выравнивает состояние по авторитетному представлению, улавливая пропущенное. Лечение работает в обе стороны, и ни один путь не является единой точкой отказа.

**В: Что не даёт двоим получить один и тот же звонок?**
Распределённая блокировка, привязанная к звонку. Первая ответившая линия захватывает его внутри блокировки; любая более поздняя обнаруживает звонок уже захваченным и завершается. Ровно один победитель, детерминированно — а если последующий перевод не удаётся, захват откатывается, а не остаётся висеть.

**В: Какая задача была самой сложной?**
Корреляция в условиях гонки — конкретно, быстро отвечаемые звонки из очереди объявляли о себе раньше, чем платформа записывала ключ, нужный для сопоставления объявления. Решено буферизацией и повтором, что делает корреляцию независимой от порядка, а не просто более быстрой (§6.1).

**В: Как вы не даёте голосовой модели выдумывать данные?**
Структурно, а не вежливой просьбой. Модель не может завершить звонок, не может хранить бизнес-данные в собственной памяти и не может сообщить значение, не пришедшее из поиска в backend. Поиск идёт по детерминированному пути запросов, а не через векторное хранилище. Сверх того, политика поле за полем запрещает дозаполнять то, что звонящий явно не назвал.

**В: Что происходит, если ИИ сбоит посреди звонка?**
Автоматический откат по номеру к детерминированному меню. Весь путь закрыт единым флагом и может быть выключен мгновенно, без деплоя.

**В: Что из этого реально переносимо на другую платформу?**
Подход, а не код. Решить, какая система каким фактом владеет; спроектировать сходимость так, чтобы ни один путь не был единой точкой отказа; сделать разрешение гонки детерминированным — это проектные задачи, которые повторяются в любой интеграции, где две системы держат живое состояние. Реализации принадлежат клиенту.

**В: Измерялось ли что-то в продакшне?**
Показатели продакшн-масштаба не заявляются. См. §11.

**В: Можно посмотреть систему?**
Записи разборов существуют и доступны по NDA. Они не публикуются, поскольку показывают продукт клиента.

---

**EN:**

*Case study prepared by ASRP. The client is not named and the client's industry is not identified. Proprietary source, internal identifiers, data models, vendor choices, and commercial outcomes are omitted; deeper technical detail is available under NDA.*

**RU:**

*Описание проекта подготовлено ASRP. Клиент не назван, отрасль клиента не указана. Проприетарный исходный код, внутренние идентификаторы, модели данных, выбор поставщиков и коммерческие результаты опущены; более глубокие технические детали — по NDA.*
