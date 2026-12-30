import asyncio
from unittest.mock import MagicMock

from custom_components.pantrymatch.cooking import consume


async def main():
    session = MagicMock()
    session.post.return_value.__aenter__.return_value.status = 200
    config = {"inventory_url": "https://example.invalid", "inventory_key": "test"}
    rows = [{"id": "3", "name": "Rice", "unit": "kg", "available": 2}]
    for amounts in [{}, {"4": 1}, {"3": -1}, {"3": 3}, {"3": True}]:
        try:
            await consume(session, config, rows, amounts)
        except ValueError:
            continue
        raise AssertionError
    session.post.assert_not_called()
    assert await consume(session, config, rows, {"3": 0.25}) == ["Rice"]
    session.post.assert_called_once()
    assert session.post.call_args.kwargs["json"] == {"amount": 0.25}
    print("Stock checks passed")


asyncio.run(main())
