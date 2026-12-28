# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

delegated: plain HTML, CSS and JavaScript served by FastAPI, so there is no build step and the code is easy to explain.

## Users

Engineers who run the agent network. They watch and stop agents; they do not do the agents' work. Hackathon judges use the same screen during a short demo.

## Product Purpose

AI agents find partners, prove who they are and earn trust by finishing checked work together. The sample task turns study notes into a quiz. People can see what each agent did and why, and stop any agent or the whole network.

## Positioning

Trust comes only from checked work, never from reviews. When an agent is caught, Recall checks its earlier work again, replaces what was bad and takes back the points it earned.

## Operating Context

Runs on one laptop. A quiz takes a few seconds with saved replies and up to two minutes with the free live AI.

## Capabilities and Constraints

- Agents: researcher, quiz writers, checkers, test maker, plus bad agents for the attacks.
- Trust starts at 30 out of 100. Proven cheating costs 25. Being outvoted costs 10. Below 15 the agent is stopped.
- Attacks: impersonation, fake reviews, bad work. Recall has its own story.
- The screen must say whether replies are saved or from a live AI.
- API keys must never appear on screen.

## Evidence on Hand

Real hub logs, receipts and trust scores from `agentnet/`. There are no customers, testimonials or benchmarks; do not invent any.

## Product Principles

- Show the reason next to every decision.
- Stopping an agent is always one step away.
- Admit limits in plain words.
