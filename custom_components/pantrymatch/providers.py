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
    return [x["product"]["name"] for x in rows if float(x["amount"]) > 0]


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
        return recipe["name"], foods

    result = []
    page = 1
    while True:
        data = await get(session, f"{endpoint}?page={page}&perPage=100", headers)
        rows = data["items"]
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


def rank(stock, recipes, aliases=None):
    available = {norm(x) for x in stock if norm(x)}
    meals = []
    for title, foods in recipes:
        unique = {norm(x): x for x in foods if norm(x)}
        if not unique:
            continue
        have = []
        missing = []
        for k, v in unique.items():
            (
                have
                if k in available or (aliases or {}).get(k) in available
                else missing
            ).append(v)
        meals.append({"title": title, "have": have, "missing": missing})
    meals.sort(key=lambda m: (len(m["missing"]), -len(m["have"]), norm(m["title"])))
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
    return rank(stock, recipes, data.get("aliases"))
