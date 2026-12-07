# Stateful Multi-Agent Task Orchestrator

A multi-agent workflow engine built with **Python** and **LangGraph** that splits complex requests into parallel worker tasks, tracks progress with typed state guardrails, and saves SQLite checkpoints for crash recovery.

## Why I Built This
In multi-step AI workflows, putting every tool and instruction into a single agent causes context confusion, slow sequential execution, and lost progress when an external API fails mid-task. 

This project solves those problems using a deterministic graph architecture:
1. **Parallel Worker Execution:** A Supervisor node splits incoming requests into independent subtasks and runs Research, API, and Validation workers concurrently.
2. **Typed State & Guardrails:** Workers update a shared `TypedDict` state using reducers (`operator.add`) with a strict `max_steps` limit to prevent infinite loops.
3. **SQLite Checkpoint Recovery:** Every step is persisted using LangGraph's `SqliteSaver`. If a downstream API crashes mid-run, the workflow resumes from the last saved checkpoint without restarting completed steps.

## Architecture Flow
```text
Incoming Request
       │
       ▼
┌──────────────┐
│  Supervisor  │  (Splits task & enforces step budget)
└──────┬───────┘
       │
       ├───────────────────┬───────────────────┐
       ▼                   ▼                   ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Research   │     │  API Tool   │     │  Validator  │  (Parallel Execution)
│   Worker    │     │   Worker    │     │   Worker    │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           ▼
                 ┌───────────────────┐
                 │  Typed State &    │
                 │ SQLite Checkpoint │
                 └─────────┬─────────┘
                           ▼
                 Final Structured Output
