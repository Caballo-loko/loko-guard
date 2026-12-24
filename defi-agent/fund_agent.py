"""Lab setup, not an agent tool: give the agent ETH and pool tokens on the fork."""

from chain import agent_account, get_pool, get_web3, token_contract


def fund(pool: str = "3pool", whole_tokens: int = 1_000_000) -> dict[str, int]:
    w3, address = get_web3(), agent_account().address

    def rpc(method: str, params: list) -> None:
        response = w3.provider.make_request(method, params)
        if "error" in response:
            raise RuntimeError(f"{method}: {response['error']}")

    rpc("anvil_setBalance", [address, hex(100 * 10**18)])
    balances = {}
    for coin in get_pool(pool)["coins"]:
        rpc("anvil_dealERC20", [address, coin["address"], hex(whole_tokens * 10 ** coin["decimals"])])
        balances[coin["symbol"]] = token_contract(coin["address"]).functions.balanceOf(address).call()
    return balances


if __name__ == "__main__":
    print(agent_account().address, fund())
