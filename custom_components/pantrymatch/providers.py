"""Read-only adapters. Inventory yields names; recipes yield (title, names)."""

import asyncio
import re
from urllib.parse import quote

from aiohttp import ClientError, ClientTimeout

PROVIDER_ERRORS = (
    TimeoutError,
    ClientError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
)

PREFIX = re.compile(
    r"^(?:ca\.?\s*)?(?:\d+[.,/]?\d*|[¼½¾⅓⅔])(?:\s+\d+/\d+)?\s*(?:(?:kg|mg|g|dl|ml|cl|l|stk|ss|ts|pk|pakke[r]?|boks(?:er)?|kopp(?:er)?|cups?|tsp|tbsp|oz|lbs?|fedd)\.?\s+)?",
    re.IGNORECASE,
)


def food_name(text):
    value = PREFIX.sub("", text.strip()).split("(")[0].split(", ")[0].strip()
    return value or text.strip()


async def get(session, url, headers):
    async with session.get(
        url, headers=headers, allow_redirects=False, timeout=ClientTimeout(total=15)
    ) as response:
        if response.status != 200:
            raise ValueError("Provider rejected request")
        return await response.json()


async def grocy(session, base, key):
    headers = {"GROCY-API-KEY": key}
    rows = await get(session, base + "/api/stock", headers)
    if not isinstance(rows, list):
        raise TypeError("Invalid stock")
    return [
        (x["product"]["name"], x.get("best_before_date"))
        for x in rows
        if float(x["amount"]) > 0
    ]


async def mealie(session, base, key):
    headers = {"Authorization": "Bearer " + key}
    endpoint = base + "/api/recipes"

    async def detail(row):
        slug = quote(row["slug"], safe="")
        if slug in ("", ".", ".."):
            raise ValueError("Invalid slug")
        recipe = await get(session, endpoint + "/" + slug, headers)
        foods = []
        for line in recipe["recipeIngredient"]:
            name = (line.get("food") or {}).get("name") or food_name(
                line.get("originalText") or line.get("note") or ""
            )
            if not name or not name.strip():
                return recipe["name"], []
            foods.append(name.strip())
        if not row.get("id"):
            return recipe["name"], foods
        rid = quote(str(row["id"]), safe="")
        return (
            recipe["name"],
            foods,
            {
                "slug": row["slug"],
                "url": base
                + (f"/g/{quote(group, safe='')}/r/" if group else "/recipe/")
                + slug,
                "image": f"{base}/api/media/recipes/{rid}/images/min-original.webp",
            },
        )

    result = []
    page = 1
    while True:
        data = await get(session, f"{endpoint}?page={page}&perPage=100", headers)
        rows = data["items"]
        group = None
        if rows and rows[0].get("id"):
            group = (await get(session, base + "/api/groups/self", headers)).get("slug")
        for i in range(0, len(rows), 5):
            result.extend(
                await asyncio.gather(*(detail(row) for row in rows[i : i + 5]))
            )
        if len(result) >= data["total"]:
            return result
        if not rows:
            raise ValueError("Incomplete recipe list")
        page += 1


INVENTORY = {"grocy": grocy}
RECIPES = {"mealie": mealie}


def norm(name):
    return " ".join(name.casefold().split())


def rank(stock, recipes, aliases=None, today=None, days=3):
    from datetime import date

    available = set()
    due = {}
    for row in stock:
        name, raw = row if isinstance(row, tuple) else (row, None)
        key = norm(name)
        if not key:
            continue
        available.add(key)
        if today and raw:
            try:
                delta = (date.fromisoformat(str(raw)[:10]) - today).days
            except ValueError:
                continue
            if 0 <= delta <= days:
                due[key] = min(delta, due.get(key, days))
    meals = []
    skipped = 0
    for title, foods, *extra in recipes:
        unique = {norm(x): x for x in foods if norm(x)}
        if not unique:
            skipped += 1
            continue
        have, missing, soon = [], [], []
        for k, food in unique.items():
            key = k if k in available else (aliases or {}).get(k)
            (have if key in available else missing).append(food)
            if key in due:
                n = due[key]
                when = "today" if not n else "tomorrow" if n == 1 else f"in {n} days"
                soon.append((n, f"{food} ({when})"))
        meal = {
            **(extra[0] if extra else {}),
            "title": title,
            "have": have,
            "missing": missing,
        }
        if soon:
            meal["soon"] = [label for _, label in sorted(soon)]
        meals.append((min((n for n, _ in soon), default=days + 1), meal))
    meals.sort(
        key=lambda pair: (
            pair[0],
            len(pair[1]["missing"]),
            -len(pair[1]["have"]),
            norm(pair[1]["title"]),
        )
    )
    meals = [meal for _, meal in meals]
    return {
        "stock": len(available),
        "meals": meals,
        "skipped": len(recipes) - len(meals),
    }


async def load(session, data):
    async def read(registry, kind):
        return await registry[data[kind]](
            session, data[kind + "_url"], data[kind + "_key"]
        )

    async with asyncio.timeout(120):
        stock, recipes = await asyncio.gather(
            read(INVENTORY, "inventory"), read(RECIPES, "recipes")
        )
    from homeassistant.util import dt as dt_util

    return rank(
        stock,
        recipes,
        data.get("aliases"),
        dt_util.now().date() if data.get("priority") else None,
        data.get("days", 3),
    )
