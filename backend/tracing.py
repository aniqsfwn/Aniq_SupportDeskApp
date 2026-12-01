import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def tracing_enabled() -> bool:
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


def new_trace_id() -> str | None:
    """Pick the trace id before the run starts, so the app can link to the trace afterwards."""
    if not tracing_enabled():
        return None
    # imported here so the app runs without langfuse
    from langfuse import Langfuse
    return Langfuse.create_trace_id()


def trace_config(thread_id: str, trace_id: str | None, step: str) -> dict:
    """Extra RunnableConfig entries that send one graph run to Langfuse."""
    if not tracing_enabled() or not trace_id:
        return {}
    from langfuse.langchain import CallbackHandler
    return {
        # A new handler per run, so two Streamlit users never share a trace.
        "callbacks": [CallbackHandler(trace_context={"trace_id": trace_id})],
        "run_name": f"support-ticket-{step}",
        "metadata": {
            "langfuse_session_id": thread_id,
            "langfuse_tags": ["support-desk", step],
        },
    }


def trace_url(trace_id: str | None) -> str | None:
    """Link to the trace in the Langfuse UI, or None if tracing is off."""
    if not tracing_enabled() or not trace_id:
        return None
    from langfuse import get_client
    try:
        return get_client().get_trace_url(trace_id=trace_id)
    except Exception:
        return None


def flush():
    """Send buffered traces now, so the trace link works straight after a run."""
    if tracing_enabled():
        from langfuse import get_client
        get_client().flush()
