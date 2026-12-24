from typing import Any, Literal

from langchain_core.tools import tool

from chain import get_web3, pool_contract

ReadFunction = Literal["coins", "balances", "A", "fee", "get_virtual_price", "get_dy"]


@tool
def query_contract(pool: str, function: ReadFunction, call_args: list[int | str] | None = None) -> dict[str, Any]:
    """Read a Curve pool on the fork. Never sends a transaction.

    Integers are raw base units. `call_args` by function: coins [i], balances
    [i], A [], fee [], get_virtual_price [], get_dy [i, j, dx] (quote for selling
    dx of coin i for coin j).
    """
    values = [int(value) for value in call_args or []]
    block = get_web3().eth.block_number
    result = pool_contract(pool).functions[function](*values).call(block_identifier=block)
    # Strings: these integers exceed what JSON consumers can hold exactly.
    return {"pool": pool, "function": function, "result": str(result), "block": block}
