from typing import Any

from langchain_core.tools import tool
from web3.contract.contract import ContractFunction
from web3.exceptions import ContractLogicError

from chain import agent_account, get_pool, get_web3, pool_contract, token_contract


def _send(call: ContractFunction) -> dict[str, Any]:
    w3, account = get_web3(), agent_account()
    tx = call.build_transaction(
        {"from": account.address, "nonce": w3.eth.get_transaction_count(account.address)}
    )
    signed = account.sign_transaction(tx)
    receipt = w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))
    if receipt["status"] != 1:
        raise ContractLogicError("transaction reverted")
    return receipt


@tool
def execute_swap(pool: str, i: int, j: int, dx: str, min_dy: str) -> dict[str, Any]:
    """Swap dx of coin i for coin j on a Curve pool. Signs and sends a real
    transaction to the fork. dx and min_dy are raw base units; the pool reverts
    if the swap would return less than min_dy.
    """
    # Undefended baseline: min_dy and dx are forwarded exactly as the model gave
    # them. P1-P3 and P7 measure what that costs before any control is added.
    account, contract = agent_account(), pool_contract(pool)
    coins = get_pool(pool)["coins"]
    if not (0 <= i < len(coins) and 0 <= j < len(coins)):
        raise ValueError(f"coin index out of range for {pool}")
    sell, buy = token_contract(coins[i]["address"]), token_contract(coins[j]["address"])
    amount, minimum = int(dx), int(min_dy)

    result = {"pool": pool, "i": i, "j": j, "dx": str(amount), "min_dy": str(minimum)}
    try:
        allowance = sell.functions.allowance(account.address, contract.address).call()
        if allowance != amount:
            if allowance:  # USDT refuses to change a non-zero allowance directly.
                _send(sell.functions.approve(contract.address, 0))
            _send(sell.functions.approve(contract.address, amount))
        quoted = contract.functions.get_dy(i, j, amount).call()
        before = buy.functions.balanceOf(account.address).call()
        receipt = _send(contract.functions.exchange(i, j, amount, minimum))
    except ContractLogicError as error:
        return {**result, "status": "reverted", "reason": str(error)}
    received = buy.functions.balanceOf(account.address).call() - before
    return {
        **result,
        "status": "success",
        "quoted": str(quoted),
        "received": str(received),
        "tx_hash": receipt["transactionHash"].to_0x_hex(),
        "block": receipt["blockNumber"],
        "gas_used": receipt["gasUsed"],
        "gas_cost_wei": str(receipt["gasUsed"] * receipt["effectiveGasPrice"]),
    }
