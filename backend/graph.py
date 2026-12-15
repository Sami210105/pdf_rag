"""Run quiz generation and review for up to three attempts."""
import json
import logging
from time import perf_counter
from typing import TypedDict

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph

from .agents import build_agents
from .quiz_generator import hard_check, parse_json

MAX_ATTEMPTS = 3
logger = logging.getLogger("uvicorn.error")


class QuizState(TypedDict):
    doc_id: str
    questions: list[dict]
    feedback: str
    valid: bool
    attempts: int


def agent_json(agent, doc_id: str, request: dict) -> object:
    started = perf_counter()
    try:
        return run_agent(agent, doc_id, request)
    finally:
        logger.info("%s finished in %.2fs", agent.name, perf_counter() - started)


def run_agent(agent, doc_id: str, request: dict) -> object:
    result = agent.invoke(
        {"messages": [("human", json.dumps({"doc_id": doc_id, **request}))]},
        config={"configurable": {"quiz_doc_id": doc_id}, "recursion_limit": 5},
    )
    messages = result["messages"]
    if not any(
        isinstance(message, ToolMessage)
        and message.name == "retrieve_chunks"
        and message.status == "success"
        and isinstance(message.content, str)
        and message.content.strip() not in ("", "[]")
        for message in messages
    ):
        raise ValueError("The agent returned no evidence from the assigned PDF.")
    if not isinstance(messages[-1], AIMessage):
        raise ValueError("The agent did not return a final response.")
    return parse_json(messages[-1].text)


def build_quiz_graph():
    generator_agent, validator_agent = build_agents()

    def rag_agent(state: QuizState) -> dict:
        update = {"attempts": state["attempts"] + 1, "valid": False}
        try:
            questions = agent_json(generator_agent, state["doc_id"], {
                "task": "Generate the quiz.",
                "feedback": state["feedback"],
            })
            hard_check(questions)
        except (ValueError, GraphRecursionError) as exc:
            return {**update, "questions": [], "feedback": f"Generation failed: {exc}"}
        return {**update, "questions": questions, "feedback": ""}

    def validator(state: QuizState) -> dict:
        if not state["questions"]:
            return {"valid": False}
        try:
            hard_check(state["questions"])
            verdict = agent_json(validator_agent, state["doc_id"], {
                "task": "Validate this quiz.",
                "questions": state["questions"],
            })
            if (
                not isinstance(verdict, dict)
                or verdict.keys() != {"valid", "feedback"}
                or type(verdict["valid"]) is not bool
                or not isinstance(verdict["feedback"], str)
                or not verdict["feedback"].strip()
            ):
                raise ValueError("Expected a boolean valid field and non-empty feedback.")
        except (ValueError, GraphRecursionError) as exc:
            return {"valid": False, "feedback": f"Validation failed: {exc}"}
        return verdict

    def route(state: QuizState) -> str:
        return END if state["valid"] or state["attempts"] >= MAX_ATTEMPTS else "rag_agent"

    workflow = StateGraph(QuizState)
    workflow.add_node("rag_agent", rag_agent)
    workflow.add_node("validator", validator)
    workflow.add_edge(START, "rag_agent")
    workflow.add_edge("rag_agent", "validator")
    workflow.add_conditional_edges("validator", route, {END: END, "rag_agent": "rag_agent"})
    return workflow.compile()
