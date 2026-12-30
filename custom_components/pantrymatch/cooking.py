"""Review stock in Grocy units before consuming it."""

from .providers import get, norm


async def plan(session, config, meal):
    base = config["inventory_url"].rstrip("/") + "/api"
    headers = {"GROCY-API-KEY": config["inventory_key"]}
    stock = await get(session, base + "/stock", headers)
    units = {
        str(u["id"]): u["name"]
        for u in await get(session, base + "/objects/quantity_units", headers)
    }
    rows = []
    seen = set()
    for food in meal["have"]:
        matches = [x for x in stock if norm(x["product"]["name"]) == norm(food)]
        if len(matches) != 1:
            continue
        row = matches[0]
        product = row["product"]
        pid = str(int(product["id"]))
        unit = units.get(str(product.get("qu_id_stock")))
        amount = float(row["amount"])
        if unit and pid not in seen and 0 < amount < float("inf"):
            rows.append(
                {"id": pid, "name": product["name"], "unit": unit, "available": amount}
            )
            seen.add(pid)
    return rows


async def consume(session, config, rows, amounts):
    if not amounts or not amounts.keys() <= {x["id"] for x in rows}:
        raise ValueError
    for row in rows:
        if row["id"] in amounts:
            value = amounts[row["id"]]
            if type(value) not in (int, float) or not 0 < value <= row["available"]:
                raise ValueError
    done = []
    for row in rows:
        pid = row["id"]
        if pid not in amounts:
            continue
        url = config["inventory_url"].rstrip("/") + f"/api/stock/products/{pid}/consume"
        async with session.post(
            url,
            headers={"GROCY-API-KEY": config["inventory_key"]},
            json={"amount": amounts[pid]},
            allow_redirects=False,
            timeout=15,
        ) as response:
            if not 200 <= response.status < 300:
                raise ValueError
            done.append(row["name"])
    return done
