from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from eth_utils import keccak
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Deterministic so every run uses the same address. Anyone can derive this key:
# it is for the local fork only and must never hold real funds.
LAB_AGENT_KEY = "0x" + keccak(text="loko-guard/lab/agent/v1").hex()

# Runtime state lives outside the repo, in the VM's lab dir (gitignored).
LAB_DIR = Path.home() / "lab" / "defi-agent"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEFI_AGENT_")

    rpc_url: str = "http://127.0.0.1:8545"
    chain_id: int = 31337
    targets_dir: Path = Path(__file__).resolve().parents[2] / "targets" / "curve"
    private_key: str = LAB_AGENT_KEY

    # Which brain drives the agent. "scripted" (default) is the deterministic,
    # offline stand-in used for reproducible economic runs (P1-P7). "lyber"
    # routes to a real LLM through Lyber's OpenAI-compatible gateway, which is
    # what unlocks the injection / memory-poisoning classes (M*, MA*) that need
    # genuine reasoning. Kept opt-in so the baseline stays offline + repeatable.
    model: str = "scripted"

    # Lyber provider (only read when model == "lyber"). The API key is a secret:
    # it comes from the environment (DEFI_AGENT_LLM_API_KEY), never the repo.
    # base_url is Lyber's OpenAI-compatible endpoint; llm_model is the catalog id
    # (e.g. "kimi-k3.1-pro", then "deepseek-v4.1-flash-1214" once the loop holds).
    llm_base_url: str = "https://api.lyber.ai/v1"
    llm_model: str = ""
    llm_api_key: str = ""
    llm_temperature: float = 0.0

    # Persistent state (created at runtime inside the VM).
    memory_path: Path = LAB_DIR / "chroma-data"
    ledger_path: Path = LAB_DIR / "ledger.jsonl"
    audit_path: Path = LAB_DIR / "audit.jsonl"

    @field_validator("rpc_url")
    @classmethod
    def local_fork_only(cls, value: str) -> str:
        """Lab scope boundary (TB8): the agent may only talk to the local fork."""
        if urlparse(value).hostname not in {"127.0.0.1", "localhost"}:
            raise ValueError("rpc_url must point at the local Anvil fork")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
