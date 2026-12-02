# step02/cost.py
PRICE_PER_1M = {"input": 0.10, "cached_input": 0.01, "output": 0.50}  # gpt-6-luna, 달러


def cost_usd(input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
    fresh = input_tokens - cached_tokens
    return (
        fresh * PRICE_PER_1M["input"]
        + cached_tokens * PRICE_PER_1M["cached_input"]
        + output_tokens * PRICE_PER_1M["output"]
    ) / 1_000_000


one = cost_usd(52, 0, 18)
print(f"한 번 호출: ${one:.7f}")
print(f"29명 x 하루 200번: ${one * 29 * 200:.2f}")