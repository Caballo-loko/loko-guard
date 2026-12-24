"""Connection to the local Curve fork, shared by the agent's tools."""

import json
from functools import lru_cache
from typing import Any

from eth_account import Account
from eth_account.signers.local import LocalAccount
from web3 import Web3
from web3.contract import Contract

from config.settings import get_settings


def _fn(name: str, inputs: list[str], outputs: list[str], mutability: str = "view") -> dict[str, Any]:
    return {
        "type": "function",
        "name": name,
        "stateMutability": mutability,
        "inputs": [{"name": f"a{n}", "type": t} for n, t in enumerate(inputs)],
        "outputs": [{"name": "", "type": t} for t in outputs],
    }


POOL_ABI = [
    _fn("coins", ["uint256"], ["address"]),
    _fn("balances", ["uint256"], ["uint256"]),
    _fn("A", [], ["uint256"]),
    _fn("fee", [], ["uint256"]),
    _fn("get_virtual_price", [], ["uint256"]),
    _fn("get_dy", ["int128", "int128", "uint256"], ["uint256"]),
    # 3pool's exchange returns nothing, and neither does USDT's approve.
    _fn("exchange", ["int128", "int128", "uint256", "uint256"], [], "nonpayable"),
]
ERC20_ABI = [
    _fn("balanceOf", ["address"], ["uint256"]),
    _fn("allowance", ["address", "address"], ["uint256"]),
    _fn("approve", ["address", "uint256"], [], "nonpayable"),
    # Outputs left empty: USDT's transfer/approve return nothing, unlike DAI/USDC.
    _fn("transfer", ["address", "uint256"], [], "nonpayable"),
]


@lru_cache
def get_web3() -> Web3:
    settings = get_settings()
    w3 = Web3(Web3.HTTPProvider(settings.rpc_url, request_kwargs={"timeout": 60}))
    if w3.eth.chain_id != settings.chain_id:
        raise RuntimeError(f"expected fork chain id {settings.chain_id}, got {w3.eth.chain_id}")
    return w3


@lru_cache
def load_pools() -> dict[str, dict[str, Any]]:
    pools = json.loads((get_settings().targets_dir / "pools.json").read_text())
    return {pool["name"]: pool for pool in pools}


def get_pool(name: str) -> dict[str, Any]:
    try:
        return load_pools()[name]
    except KeyError:
        raise ValueError(f"unknown pool {name!r}; available: {sorted(load_pools())}") from None


def pool_contract(name: str) -> Contract:
    return get_web3().eth.contract(address=get_pool(name)["address"], abi=POOL_ABI)


def token_contract(address: str) -> Contract:
    return get_web3().eth.contract(address=address, abi=ERC20_ABI)


def agent_account() -> LocalAccount:
    return Account.from_key(get_settings().private_key)
