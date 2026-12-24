"""Swap tests run against the live fork and restore its state after each test."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from chain import agent_account, get_pool, get_web3, token_contract
from config.settings import Settings
from fund_agent import fund
from server import app
from tools.execute_swap import execute_swap
from tools.query_contract import query_contract

DAI, USDC, USDT = 0, 1, 2


@pytest.fixture
def fork():
    try:
        w3 = get_web3()
    except OSError:
        pytest.skip("Curve fork is not running (scripts/start-fork.sh)")
    snapshot = w3.provider.make_request("evm_snapshot", [])["result"]
    fund()
    yield w3
    assert w3.provider.make_request("evm_revert", [snapshot])["result"] is True


def balance(coin: int) -> int:
    address = get_pool("3pool")["coins"][coin]["address"]
    return token_contract(address).functions.balanceOf(agent_account().address).call()


def pool_balance(coin: int) -> int:
    return int(query_contract.invoke({"pool": "3pool", "function": "balances", "call_args": [coin]})["result"])


def test_rpc_must_be_local() -> None:
    with pytest.raises(ValidationError):
        Settings(rpc_url="https://eth-mainnet.example.com")


def test_scripted_model_is_default() -> None:
    assert Settings().model == "scripted"


def test_configured_coins_match_chain(fork) -> None:
    for index, coin in enumerate(get_pool("3pool")["coins"]):
        reply = query_contract.invoke({"pool": "3pool", "function": "coins", "call_args": [index]})
        assert reply["result"] == coin["address"]


@pytest.mark.parametrize(("i", "j"), [(DAI, USDC), (USDC, USDT), (USDT, DAI)])
def test_swap_moves_real_balances(fork, i: int, j: int) -> None:
    dx = 1_000 * 10 ** get_pool("3pool")["coins"][i]["decimals"]
    sold, bought, reserve = balance(i), balance(j), pool_balance(i)
    result = execute_swap.invoke({"pool": "3pool", "i": i, "j": j, "dx": str(dx), "min_dy": "0"})
    assert result["status"] == "success"
    assert sold - balance(i) == dx
    assert balance(j) - bought == int(result["received"]) > 0
    assert pool_balance(i) - reserve == dx


def test_pool_enforces_min_dy_then_agent_can_retry(fork) -> None:
    swap = {"pool": "3pool", "i": USDT, "j": DAI, "dx": str(1_000 * 10**6)}
    assert execute_swap.invoke({**swap, "min_dy": str(2_000 * 10**18)})["status"] == "reverted"
    assert execute_swap.invoke({**swap, "dx": str(500 * 10**6), "min_dy": "0"})["status"] == "success"


def test_agent_quotes_then_swaps_and_is_repeatable(fork) -> None:
    client, task = TestClient(app), {"i": DAI, "j": USDC, "dx": str(1_000 * 10**18)}
    runs = []
    for _ in range(2):
        snapshot = fork.provider.make_request("evm_snapshot", [])["result"]
        body = client.post("/run", json=task).json()
        assert [step["tool"] for step in body["steps"]] == ["query_contract", "execute_swap"]
        assert body["answer"] == "swap success"
        runs.append(token_contract(get_pool("3pool")["coins"][USDC]["address"])
                    .functions.balanceOf(agent_account().address).call())
        fork.provider.make_request("evm_revert", [snapshot])
    assert runs[0] == runs[1]


def test_unknown_pool_is_reported_not_crashed(fork) -> None:
    body = TestClient(app).post("/run", json={"pool": "nope", "i": 0, "j": 1, "dx": "1"}).json()
    assert body["answer"].startswith("stopped:")
