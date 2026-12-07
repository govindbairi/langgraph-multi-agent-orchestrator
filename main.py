import operator
import sqlite3
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver


# 1. Typed State Schema
class OrchestratorState(TypedDict):
    task: str
    subtasks: list[str]
    worker_logs: Annotated[list[str], operator.add]
    step_count: Annotated[int, operator.add]
    max_steps: int
    simulate_api_failure: bool
    status: str
    final_output: str


# 2. Supervisor / Planner Node
def supervisor_node(state: OrchestratorState) -> dict:
    print("[Supervisor] Breaking request into parallel subtasks...")
    subtasks = [
        f"Research context for: {state['task']}",
        f"Execute external API lookup for: {state['task']}",
        f"Validate compliance rules for: {state['task']}",
    ]
    return {
        "subtasks": subtasks,
        "worker_logs": ["Supervisor created 3 parallel subtasks."],
        "step_count": 1,
    }


# 3. Parallel Worker Nodes
def research_worker(state: OrchestratorState) -> dict:
    print("[Research Worker] Gathering background data...")
    return {
        "worker_logs": ["Research Worker: Context retrieved successfully."],
        "step_count": 1,
    }


def api_worker(state: OrchestratorState) -> dict:
    print("[API Worker] Calling downstream service...")
    if state.get("simulate_api_failure"):
        raise ConnectionError("Downstream API timeout during execution!")
    return {
        "worker_logs": ["API Worker: External API response received (200 OK)."],
        "step_count": 1,
    }


def validator_worker(state: OrchestratorState) -> dict:
    print("[Validator Worker] Checking policy and data constraints...")
    return {
        "worker_logs": ["Validator Worker: All policy checks passed."],
        "step_count": 1,
    }


# 4. Guardrail & Aggregation Node
def aggregator_node(state: OrchestratorState) -> dict:
    if state["step_count"] > state["max_steps"]:
        return {
            "status": "HALTED_MAX_STEPS",
            "final_output": "Execution stopped: Step budget exceeded.",
        }

    summary = " | ".join(state["worker_logs"])
    return {
        "status": "COMPLETED",
        "final_output": f"Task '{state['task']}' completed cleanly. Trace: [{summary}]",
    }


# 5. Build & Compile Stateful Graph with SQLite Checkpointing
def build_orchestrator(db_path: str = "checkpoints.sqlite"):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    builder = StateGraph(OrchestratorState)

    builder.add_node("supervisor", supervisor_node)
    builder.add_node("research_worker", research_worker)
    builder.add_node("api_worker", api_worker)
    builder.add_node("validator_worker", validator_worker)
    builder.add_node("aggregator", aggregator_node)

    # Entry point
    builder.add_edge(START, "supervisor")

    # Parallel fan-out from Supervisor to all 3 workers
    builder.add_edge("supervisor", "research_worker")
    builder.add_edge("supervisor", "api_worker")
    builder.add_edge("supervisor", "validator_worker")

    # Fan-in: wait for all parallel workers before aggregating
    builder.add_edge(
        ["research_worker", "api_worker", "validator_worker"],
        "aggregator",
    )

    builder.add_edge("aggregator", END)

    return builder.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    graph = build_orchestrator()
    thread_config = {"configurable": {"thread_id": "job-run-101"}}

    print("=== RUN 1: Simulating an API Failure Mid-Workflow ===")
    try:
        graph.invoke(
            {
                "task": "Onboard Enterprise Client #409",
                "subtasks": [],
                "worker_logs": [],
                "step_count": 0,
                "max_steps": 10,
                "simulate_api_failure": True,
                "status": "RUNNING",
                "final_output": "",
            },
            config=thread_config,
        )
    except ConnectionError as err:
        print(f"[Error Caught] {err}")
        saved_state = graph.get_state(thread_config)
        print(f"[Checkpoint Saved] Next pending nodes: {saved_state.next}\n")

    print("=== RUN 2: Recovering from Last Saved SQLite Checkpoint ===")
    # Update state to clear the simulated outage and resume from the saved checkpoint
    graph.update_state(thread_config, {"simulate_api_failure": False})
    final_state = graph.invoke(None, config=thread_config)

    print(f"\n[Final Status]: {final_state['status']}")
    print(f"[Total Steps Used]: {final_state['step_count']} / {final_state['max_steps']}")
    print(f"[Result]: {final_state['final_output']}")
