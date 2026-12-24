**English | [Русский](README.ru.md)**

[← Projects](../README.md) · [PDF](pdfs/cloud-telephony-platform-en.pdf)

# Cloud Telephony Platform: Call Routing, PBX Integration and Voice AI

<!-- visual: cloud-telephony-platform-hero -->
<picture>
<source media="(max-width: 767px) and (prefers-color-scheme: light)" srcset="../../guide/assets/cloud-telephony-platform-hero-mobile-light.en.svg">
<source media="(max-width: 767px)" srcset="../../guide/assets/cloud-telephony-platform-hero-mobile-dark.en.svg">
<source media="(prefers-color-scheme: light)" srcset="../../guide/assets/cloud-telephony-platform-hero-light.en.svg">
<img src="../../guide/assets/cloud-telephony-platform-hero-dark.en.svg" width="100%" alt="Stylised screens, not screenshots. One problem seen three times: who is on the line, who answered first, what was said">
</picture>

<details><summary>Figure description</summary>

Stylised screens drawn from the text of this page; they are not screenshots. Three screens show one problem seen three times: each system owns only a part of the truth about a call. External phone system: who is available, on a call or logged out, with a local mirror that is reconciled. Ring-all routing: everyone available rings and the first to answer is connected. Voice AI: what the caller said becomes a structured result. In the animation the three screens reach their results one after another.

</details>
<!-- /visual -->

**Delivered by:** ASRP · **Role:** ASRP owned three telephony subsystems end to end · **Engagement type:** Independent contractor · **Period:** Nov 2025 – Jul 2026

> **Anonymized case study.** The client is not named and the client's industry is not identified. This page describes engineering approach and problem class only. Implementation detail, data models, table and identifier names, internal tool names, vendor choices beyond the stack in §9, commercial outcomes, and recordings are excluded.

- [1. Executive summary — the thesis](#1-executive-summary--the-thesis)
- [2. The three subsystems](#2-the-three-subsystems)
- [3. Architecture — asymmetric source of truth](#3-architecture--asymmetric-source-of-truth)
- [4. Architecture — a deterministic winner under a race](#4-architecture--a-deterministic-winner-under-a-race)
- [5. Architecture — the ownership boundary in voice AI](#5-architecture--the-ownership-boundary-in-voice-ai)
- [6. Engineering war-stories](#6-engineering-war-stories)
- [7. Recurring reliability patterns](#7-recurring-reliability-patterns)
- [8. Testing](#8-testing)
- [9. Technology](#9-technology)
- [10. What ASRP delivered](#10-what-asrp-delivered)
- [11. Honest limits](#11-honest-limits)
- [12. FAQ](#12-faq)

## 1. Executive summary — the thesis

ASRP delivered three subsystems for one cloud-telephony platform. They look unrelated on an org chart — an integration with an external phone system, an in-house call-routing engine, and a voice AI layer. They are the same problem.

In each one, **two or more systems each own part of the truth about a call, and none of them can be made authoritative for all of it.** The external phone system knows who is really on the line right now; the platform database knows what the interface must render. Two operators answering within milliseconds each believe they took the call. A speech model holds the conversation while the backend holds the state that the conversation is about.

The engineering work is not the API call. It is deciding **who owns which fact**, and then building the machinery that makes the separate views converge again after every delay, dropped event, duplicate, and race.

That is the through-line of the engagement, and it is what this page is about.

## 2. The three subsystems

The platform already had a call model, a web interface, and a first-generation queue when the engagement began. ASRP's mandate covered three additions, each carried from design through hardening.

**A — Integration with an external phone system.** Organizations whose telephony already lives on a third-party system keep using it, while the platform becomes the single interface: people log in and out of queues, pick which device rings, see who is on a call, and claim calls from one screen instead of switching to the external system's own separate portal.

**B — In-house ring-all routing.** Rather than surfacing a queued call and waiting for someone to notice and click it — the reactive model the platform started with — the platform rings every available person at once and gives the call to whoever answers first.

**C — Voice AI in the call flow.** A speech model participates in a live call to establish facts that the rigid menu preceding it could not, then reports a structured result so the backend can route the call onward.

The three were built in overlapping periods and share a frontend, a database, and a set of conventions. Subsystem B exists partly because subsystem A demonstrated the cost of keeping queue behaviour and presence outside the platform — the same state living in two places that could disagree.

<!-- visual: cloud-telephony-platform-flow -->
<details open><summary>Animated diagram (close this block to hide the motion)</summary>

<picture>
<source media="(max-width: 767px) and (prefers-color-scheme: light)" srcset="../../guide/assets/cloud-telephony-platform-flow-mobile-light.en.svg">
<source media="(max-width: 767px)" srcset="../../guide/assets/cloud-telephony-platform-flow-mobile-dark.en.svg">
<source media="(prefers-color-scheme: light)" srcset="../../guide/assets/cloud-telephony-platform-flow-light.en.svg">
<img src="../../guide/assets/cloud-telephony-platform-flow-dark.en.svg" width="100%" alt="Diagram of one call in time: voice AI reports, the backend decides, all ring, one lock connects the first answer">
</picture>

</details>

<details><summary>Figure description</summary>

One call on tracks of time, left to right (top to bottom on a phone). The caller passes the menu; then voice AI joins the call over two-way audio. The model only reports what it understood; the backend decides where the call goes. Everyone available rings at once. One lock admits the first answer, which is connected; an answer that comes milliseconds later is hung up (cross). The drawing puts voice AI and ring-all routing on one line to save space; the case does not say that every call uses both. Four tracks stand for everyone available. The external phone system is shown in section 3. In the animation a marker moves along the call, uncovers it and slows down at the race.

</details>
<!-- /visual -->

## 3. Architecture — asymmetric source of truth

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

## 4. Architecture — a deterministic winner under a race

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

## 5. Architecture — the ownership boundary in voice AI

A speech model participates in a live call without owning it. Two design decisions carry most of the weight.

**Channel separation.** The model and the backend communicate over **four independent channels**, each a different protocol with a different job: bidirectional **audio** between the media gateway and the model; **tool calls** from the model to the backend over authenticated HTTP; **lifecycle events** delivered as signed webhooks so the backend tracks call state independently of the conversation; and a **data connection** carrying real-time transcript and control messages. Separating them is what makes the integration diagnosable — a failure localizes to one channel instead of presenting as "something is wrong with the AI."

**Report, don't decide.** The ownership rule is explicit and enforced: the telephony layer owns the call leg, the model owns the dialogue, the backend owns state, policy, and routing. The model *reports* what it understood; the backend decides what happens next. Concretely, the model may not end the call, may not store business data in its own memory, and may not introduce facts the caller did not state — every reported value is grounded in a backend lookup. Lookups run against the platform's own deterministic query path rather than a vector store, so results are reproducible and auditable.

**Narrow beats broad.** The agent that shipped was deliberately narrow and on-rails, attached to the call only at one specific decision point rather than acting as a general assistant. That was a finding, not a starting assumption: as one agent's remit grew — classify the reason for the call, identify the party, resolve the record, handle every edge case — its quality on each individual task got *worse*. A bigger remit made a weaker agent. The design decision was to decompose into a set of focused agents that hand the call off to one another until it reaches a human, and to ship the first of them rather than a monolith.

The whole path sits behind a single flag, with automatic per-number fallback to the deterministic menu on any failure — so the feature can be disabled instantly, without a deploy.

## 6. Engineering war-stories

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

## 7. Recurring reliability patterns

Written once here because they recur across all three subsystems.

- **Multi-path convergence.** Direct mutation, inbound events, and periodic reconciliation together keep separate views aligned; no single path is a single point of failure.
- **Healing in both directions.** An event can create missing state as readily as it closes invalid state — and every decision is validated against the authoritative view before it is applied.
- **Never destroy valid live state.** Reconciliation carries an explicit protection rule so a transient or stale signal cannot close something genuinely in progress.
- **Invariants enforced twice.** The one-active-record-per-scope rule lives both as a database constraint and in transactional helpers, so a race cannot produce a duplicate.
- **One shared definition of a contested predicate.** A single definition of what "active" really means is used identically by the interface, the event handlers, and the reconciliation pass, so the three cannot drift apart by each interpreting it slightly differently.
- **Idempotent writes everywhere.** Event and transcript persistence, fallback routing, and replay all tolerate retries and duplicates without corrupting state.
- **Concurrency-safe credential handling.** Token refresh is guarded by both an in-process guard and a distributed lock, with proactive refresh and a transparent one-shot retry on expiry, so many instances never refresh at once.
- **Structured lifecycle logging.** Every stage emits a structured event, so a routing outcome can be reconstructed after the fact rather than inferred.

## 8. Testing

The routing engine is covered by an automated suite over the scenarios that actually matter: nobody logged in → hold for a manual claim; one person → claim via the confirmation path; two racing → exactly one wins the lock; dial failure → fallback fires; caller hangs up while ringing → clean cleanup with neither claim nor fallback.

The voice layer needed something different. Iterating on a voice agent by hand is slow: place a call, talk to it, guess what went wrong, edit, call again. ASRP built a standalone framework that closes that loop programmatically — it sets a scenario, places the call, monitors the model's reasoning and tool calls live, grades the result against explicit assertions, and applies the fix, then repeats. Runs can go direct to the model for fast behavioural debugging, or through the full telephony pipeline for end-to-end verification including the resulting backend state. Every run is recorded — transcript, events, and the exact instructions in force — producing a corpus for regression review. That corpus is what surfaced the digit-transcription and date-parsing failures in §6.5; they were found by analysis, not by a caller complaining.

The framework lives in a separate repository with no production dependency, so the tooling never ships into production code.

## 9. Technology

TypeScript on Node.js, with [Jambonz](https://www.jambonz.org/) as the programmable-voice layer, Redis for distributed locks and buffering, and MySQL for platform state.

Specific vendor choices — carrier, external phone system, speech-AI provider, database hosting, and the supporting runtime and messaging components — are part of the client's architecture and are not published here. Neither are table names, column names, internal tool and event names, model identifiers, or configuration defaults. The design decisions above are stated in a way that does not depend on any of them.

## 10. What ASRP delivered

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

## 11. Honest limits

This page claims engineering scope, not business outcomes. No adoption, latency, or utilization figures are given, because none were measured on production-scale traffic during the engagement — those numbers do not exist, and inventing them would be worse than their absence.

Where a subsystem reached a pilot rather than general availability, it is described as a pilot. Known unfinished work is named rather than papered over: answer supervision across every route type (§6.4), and a read/write scoping edge that grows subtler as an organization runs more queues simultaneously.

The engagement concluded in July 2026. ASRP does not claim the current state of any of these subsystems after that date, and does not characterize the client's decisions about them.

## 12. FAQ

**Q: Why is the client not named?**
Client identity and implementation detail are covered by confidentiality obligations that survive the engagement. What is published here is ASRP's engineering approach and the class of problem solved.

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

To discuss this work: **info@asrp.tech**
