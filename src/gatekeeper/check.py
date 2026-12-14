"""Setup check: one tiny real call per provider whose key is in .env, a Supabase database login, and the tau2
airline data (no model calls). Run: uv run python -m gatekeeper.check

It calls the providers directly, skipping the cache, so a broken key can never hide behind an old cached
answer. A key not set yet prints MISSING; anything that fails prints FAIL and the exit code is 1.
"""

import os
import sys

import openai
import psycopg
from dotenv import load_dotenv

import gatekeeper  # noqa: F401  Points tau2 at data/ before tau2 is imported.
from gatekeeper.llm import MODEL_PROVIDER, PROVIDERS, OpenAICompatibleProvider

HINTS = {
    "nvidia": "Key from https://build.nvidia.com (Get API Key) into NVIDIA_API_KEY in .env",
    "gemini": "Key from a NEW free AI Studio project (https://aistudio.google.com/apikey) into GEMINI_API_KEY",
    "groq": "Key from https://console.groq.com/keys into GROQ_API_KEY in .env",
}


def check_model(provider: OpenAICompatibleProvider, model: str) -> str:
    name = MODEL_PROVIDER[model]
    key_name = PROVIDERS[name][1]
    if not os.environ.get(key_name):
        print(f"MISSING {model}: {key_name} is empty. {HINTS[name]}")
        return "MISSING"
    try:
        reply = provider(model, [{"role": "user", "content": "Reply with the single word: ready"}], 0.0, None, None)
    except Exception as error:
        print(f"FAIL    {model}: {error!r}\n        {HINTS[name]}")
        if isinstance(error, openai.NotFoundError):  # A wrong model id is the likely cause: show the real ones.
            print(f"        Model ids this key can use: {[m.id for m in provider._client(name).models.list()]}")
        return "FAIL"
    print(f"OK      {model}: {reply.text.strip()[:40]!r} ({reply.input_tokens} in, {reply.output_tokens} out)")
    return "OK"


def check_supabase() -> str:
    url = os.environ.get("SUPABASE_DB_URL")
    if not url:
        print("MISSING supabase: SUPABASE_DB_URL is empty. Session pooler string, see SETUP.md step 3")
        return "MISSING"
    try:
        with psycopg.connect(url, connect_timeout=10) as db:
            version = db.execute("SHOW server_version").fetchone()
    except Exception as error:
        print(f"FAIL    supabase: {type(error).__name__}. Use the session pooler string with your DB password")
        return "FAIL"  # The error text can hold the connection string, so it is not printed.
    print(f"OK      supabase: connected, Postgres {version[0] if version else '?'}")
    return "OK"


def check_tau2() -> str:
    from tau2.domains.airline.environment import get_environment, get_tasks, get_tasks_split

    try:
        tasks, tools = get_tasks(), get_environment().get_tools()
        splits = {name: len(ids) for name, ids in get_tasks_split().items()}
    except Exception as error:
        print(f"FAIL    tau2: {error!r}")
        return "FAIL"
    status = "OK" if len(tasks) == 50 else "FAIL"
    print(f"{status:<8}tau2 airline: {len(tasks)} tasks (expect 50), {len(tools)} tools, splits {splits}")
    return status


def main() -> None:
    load_dotenv(override=True)  # .env wins over stale shell variables
    provider = OpenAICompatibleProvider()
    results = [check_model(provider, model) for model in MODEL_PROVIDER] + [check_supabase(), check_tau2()]
    print(f"\n{results.count('OK')} OK, {results.count('MISSING')} missing, {results.count('FAIL')} failed")
    sys.exit(1 if "FAIL" in results else 0)


if __name__ == "__main__":
    main()
