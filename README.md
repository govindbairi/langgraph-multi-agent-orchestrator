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
```

## Project Structure
```text
langgraph-multi-agent-orchestrator/
├── main.py             # Complete LangGraph orchestrator with parallel worker fan-out, step guardrails, and SQLite checkpoint recovery demo
├── requirements.txt    # Minimal dependencies (langgraph, langgraph-checkpoint-sqlite)
├── .gitignore          # Ignores cache, virtual environments, and generated SQLite database files
└── README.md           # Project documentation and setup guide
```

## Prerequisites
- **Python 3.10 or higher**
- **pip** (Python package manager)
- **Git**

## Installation & Quickstart

### 1. Clone the repository
```bash
git clone [https://github.com/](https://github.com/)<your-username>/langgraph-multi-agent-orchestrator.git
cd langgraph-multi-agent-orchestrator
```

### 2. Create and activate a virtual environment (Recommended)
**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the orchestrator
```bash
python main.py
```

## Expected Output
Running `main.py` demonstrates two phases:
1. **Run 1 (Simulated Failure):** The Supervisor dispatches all 3 workers, the API Worker hits a simulated timeout, and LangGraph preserves the exact checkpoint in `checkpoints.sqlite`.
2. **Run 2 (Checkpoint Recovery):** The orchestrator resumes directly from the saved state, completes the remaining workers, and outputs the final execution trace.

```text
=== RUN 1: Simulating an API Failure Mid-Workflow ===
[Supervisor] Breaking request into parallel subtasks...
[Research Worker] Gathering background data...
[API Worker] Calling downstream service...
[Validator Worker] Checking policy and data constraints...
[Error Caught] Downstream API timeout during execution!
[Checkpoint Saved] Next pending nodes: ('research_worker', 'api_worker', 'validator_worker')

=== RUN 2: Recovering from Last Saved SQLite Checkpoint ===
[Research Worker] Gathering background data...
[API Worker] Calling downstream service...
[Validator Worker] Checking policy and data constraints...

[Final Status]: COMPLETED
[Total Steps Used]: 4 / 10
[Result]: Task 'Onboard Enterprise Client #409' completed cleanly. Trace: [Supervisor created 3 parallel subtasks. | Research Worker: Context retrieved successfully. | API Worker: External API response received (200 OK). | Validator Worker: All policy checks passed.]
```

## Tech Stack
- **Language:** Python 3.10+
- **Orchestration:** LangGraph (`StateGraph`)
- **State Persistence:** SQLite (`langgraph-checkpoint-sqlite`)
