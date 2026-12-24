**English | [Русский](README.ru.md)**

[← Projects](../README.md) · [PDF](pdfs/ai-agent-platform-en.pdf)

# Multi-Tenant AI-Agent Platform

<!-- visual: ai-agent-platform-hero -->
<picture>
<source media="(max-width: 1011px) and (prefers-color-scheme: light)" srcset="../../guide/assets/ai-agent-platform-hero-mobile-light.en.svg">
<source media="(max-width: 1011px)" srcset="../../guide/assets/ai-agent-platform-hero-mobile-dark.en.svg">
<source media="(prefers-color-scheme: light)" srcset="../../guide/assets/ai-agent-platform-hero-light.en.svg">
<img src="../../guide/assets/ai-agent-platform-hero-dark.en.svg" width="100%" alt="Agent as data: an exploded drawing of an AI agent, a brief above four plates on a solid contract">
</picture>

<details><summary>Figure description</summary>

An agent drawn as an assembly. The operator's plain-text brief is the top sheet. Under it lie four plates: purpose, instructions, tools and knowledge. The base is the contract, the explicit definition that lets the platform treat the agent as data. In the animation the brief is written, the plates close into one block and open again.

</details>
<!-- /visual -->

**Delivered by:** ASRP · **Role:** Core engineering: multi-tenant backend, tenant isolation, agent-deployment layer, email pipeline, execution observability, and the agent contract · **Engagement type:** Contract · **Domain:** Multi-tenant SaaS for business AI agents

> **Anonymized case study.** Neither the client, its industry, nor the product is named. This page
> states a class of problem and the engineering approach ASRP applies to it. It does not describe the
> state, defects, or internal detail of any particular system: implementation specifics, data models,
> identifiers, source, operational history, commercial outcomes, and recordings are all excluded.

## 1. Executive summary

A **multi-tenant SaaS platform for building and running AI agents**. A business operator describes an
agent in plain language — its purpose, instructions, tools, knowledge — and the platform turns that
description into a configured, deployable agent, which then runs across several customer-facing
channels: an embeddable website chat widget, an add-in inside the user's mail client, and an
autonomous email processor that works with no human in the loop. The operator never writes code.

The engineering through-line: for prose to become a deployed agent, an agent has to stop being a
deployment artifact and become data with an explicit contract — something the platform can store,
query, compose, isolate per tenant, and reason about without running it.

## 2. Problem

The product thesis: **small and mid-sized businesses want AI agents doing real back-office work —
triaging email, reading documents, answering website visitors — but they can't staff an ML team and
shouldn't have to.** The answer is an operator-facing control plane: describe the job in prose, get a
working agent, deploy it in one click to wherever the work arrives.

Without such a platform, standing up one agent means bespoke prompt engineering, a custom integration
per channel, and a hand-rolled tenant and permissions layer for every customer. The objective was a
**single product** in which agent definition, knowledge ingestion, tool wiring, tenant isolation and
multi-channel deployment are first-class, reusable primitives — so that onboarding a new business is
configuration rather than a new project.

## 3. What was built

<!-- visual: ai-agent-platform-flow -->
<details open><summary>Animated diagram (close this block to hide the motion)</summary>

<picture>
<source media="(max-width: 1011px) and (prefers-color-scheme: light)" srcset="../../guide/assets/ai-agent-platform-flow-mobile-light.en.svg">
<source media="(max-width: 1011px)" srcset="../../guide/assets/ai-agent-platform-flow-mobile-dark.en.svg">
<source media="(prefers-color-scheme: light)" srcset="../../guide/assets/ai-agent-platform-flow-light.en.svg">
<img src="../../guide/assets/ai-agent-platform-flow-dark.en.svg" width="100%" alt="Diagram: one brief in plain text becomes one agent definition that feeds three channels, all within one tenant">
</picture>

</details>

<details><summary>Figure description</summary>

Left to right (top to bottom on a phone), inside the frame of one tenant; on a wide screen the edges behind it are other tenants. A brief in plain text goes to the meta-agent, which hands parts of the work to specialized sub-makers; the dashed one means that there may be others. Their results make one agent definition. The same definition feeds three channels: a website chat widget, a mail-client add-in and an autonomous email agent. In every channel work comes in (square) and a result goes out (dot). In the animation a ring carries the brief through these steps, then work and results begin to move.

</details>
<!-- /visual -->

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

## 4. What ASRP delivered

ASRP worked across the platform's principal codebases: the multi-tenant backend (tenant isolation,
agents, tools, data sources, deployments, the email-processing pipeline), the operator dashboard, and
the agent-deployment layer that fans one definition out to three channels. ASRP also ran the
staging → production release flow, contributed the written architecture-decision practice, and
authored the agent-contract and capabilities design work.

To discuss this work: **info@asrp.tech**
