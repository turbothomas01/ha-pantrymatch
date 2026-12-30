from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from custom_components.pantrymatch import providers as p


class Matching(IsolatedAsyncioTestCase):
    def test_labels(self):
        food = ("Food", [], {"categories": ["Middag"]})
        rows = [
            food,
            ("Drink", [], {"categories": [" Drikke "]}),
            ("Mixed", [], {"tags": ["Drinks"], "categories": ["Middag"]}),
            ("Unknown", []),
        ]
        self.assertEqual(p.filter_recipes(rows, {}), [food, rows[-1]])
        self.assertEqual(
            p.filter_recipes(rows, {"include_labels": ["category:middag"]}), [food]
        )
        self.assertEqual(
            p.filter_recipes(
                rows, {"hide_drinks": False, "exclude_labels": ["tag:drinks"]}
            ),
            [food, rows[1], rows[-1]],
        )

    def test_rank(self):
        result = p.rank(
            ["Melk", "Eggs"],
            [("Soup", ["milk", "salt", "Salt"]), ("Egg", ["eggs"]), ("Empty", [])],
            {"milk": "melk"},
        )
        self.assertEqual(
            result,
            {
                "stock": 2,
                "skipped": 1,
                "meals": [
                    {"title": "Egg", "have": ["eggs"], "missing": []},
                    {"title": "Soup", "have": ["milk"], "missing": ["Salt"]},
                ],
            },
        )

    def test_parse(self):
        self.assertEqual(p.food_name("1,5 dl melk"), "melk")
        self.assertEqual(p.food_name("1 1/2 cups flour"), "flour")

    async def test_stock(self):
        with patch.object(
            p,
            "get",
            return_value=[
                {"product": {"name": "Milk"}, "amount": "1.0"},
                {"amount": 0},
            ],
        ):
            self.assertEqual(await p.grocy(None, "", ""), [("Milk", None)])

    async def test_pages(self):
        with patch.object(
            p,
            "get",
            side_effect=[
                {"items": [{"slug": "a"}], "total": 2},
                {"name": "A", "recipeIngredient": [{"food": {"name": "Egg"}}]},
                {"items": [{"slug": "b"}], "total": 2},
                {"name": "B", "recipeIngredient": [{"note": "1 dl melk"}]},
            ],
        ) as get:
            self.assertEqual(
                await p.mealie(None, "", ""), [("A", ["Egg"]), ("B", ["melk"])]
            )
            self.assertIn("page=2", get.await_args_list[2].args[1])

    def test_priority(self):
        from datetime import date

        items = [("Rice", "2026-12-28"), ("Milk", "2026-12-31"), ("Eggs", "2026-12-29")]
        recipes = [("A", ["Rice"]), ("B", ["Milk"]), ("C", ["Eggs", "salt"])]
        self.assertEqual(p.rank(items, recipes)["meals"][0]["title"], "A")
        meals = p.rank(items, recipes, today=date(2026, 12, 29), days=2)["meals"]
        self.assertEqual([x["title"] for x in meals], ["C", "B", "A"])
        self.assertTrue(meals[1]["soon"])
        self.assertFalse(meals[2].get("soon"))
