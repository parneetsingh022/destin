from collections.abc import Sequence
from itertools import permutations
from typing import cast


def assert_matches_order[T](
    actual: Sequence[T],
    expected: Sequence[T | tuple[T | list[T], ...]],
) -> None:
    """Assert that actual items match the expected sequence.

    The brackets and parentheses in `expected` describe how to match items:

    - Outer list `[a, b, c]`: match the items from left to right.
    - Tuple `(a, b)`: match both members in either order.
    - List inside a tuple `[a, b]`: match the list as one block. Its items
      must stay adjacent and in the listed order when the block moves.

    Missing or extra items fail the assertion.

    Examples:
        >>> expected = ["build", ("lint", ["unit", "integration"]), "release"]
        >>> assert_matches_order(
        ...     ["build", "lint", "unit", "integration", "release"], expected
        ... )
        >>> assert_matches_order(
        ...     ["build", "unit", "integration", "lint", "release"], expected
        ... )

        The outer list keeps "build" first and "release" last. The tuple
        lets "lint" go before or after the test block. The inner list keeps
        "unit" immediately before "integration".
    """
    actual = list(actual)
    offset = 0

    for item in expected:
        if type(item) is tuple:
            group = cast(tuple[T | list[T], ...], item)
            blocks: list[list[T]] = [
                cast(list[T], part) if type(part) is list else [cast(T, part)]
                for part in group
            ]
            size = sum(len(block) for block in blocks)
            chunk = actual[offset : offset + size]

            assert any(
                chunk == [value for block in order for value in block]
                for order in permutations(blocks)
            ), (
                f"At index {offset}, expected blocks {blocks!r} in any order, got {chunk!r}"
            )

            offset += size
        else:
            assert actual[offset : offset + 1] == [item], (
                f"At index {offset}, expected {item!r}, got {actual[offset : offset + 1]!r}"
            )
            offset += 1

    assert offset == len(actual), f"Unexpected trailing items: {actual[offset:]!r}"
