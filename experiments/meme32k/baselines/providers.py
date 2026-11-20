"""DeepSeek client configuration used by the small patches to MEME's adapters."""

import os
from functools import partial
from pathlib import Path

from openai import OpenAI

MODEL = "deepseek-flash"
URL = "https://api.deepseek.com"


def memory_client():
    client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url=URL)
    client.chat.completions.create = partial(
        client.chat.completions.create, reasoning_effort="low"
    )
    return client


def mem0_memory(config):
    from mem0 import Memory

    config["llm"] = {
        "provider": "deepseek",
        "config": {"model": MODEL, "deepseek_base_url": URL},
    }
    # The package computes its default SQLite path once, at import time.
    history = Path(os.environ["MEM0_DIR"])
    history.mkdir(parents=True, exist_ok=True)
    config["history_db_path"] = str(history / "history.db")
    memory = Memory.from_config(config)
    calls = memory.llm.client.chat.completions
    calls.create = partial(calls.create, reasoning_effort="low")
    return memory


def graphiti_client():
    from graphiti_core.llm_client.config import LLMConfig
    from graphiti_core.llm_client.openai_client import OpenAIClient

    config = LLMConfig(
        model=MODEL,
        small_model=MODEL,
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url=URL,
    )
    from baseline_usage import logical_operation

    class MeteredClient(OpenAIClient):
        async def generate_response(self, *args, **kwargs):
            with logical_operation(kwargs.get("prompt_name") or "graphiti_generate"):
                return await super().generate_response(*args, **kwargs)

    llm = MeteredClient(config)
    llm.client.responses.parse = partial(
        llm.client.responses.parse, reasoning={"effort": "low"}
    )
    calls = llm.client.chat.completions
    calls.create = partial(calls.create, reasoning_effort="low")
    return llm
