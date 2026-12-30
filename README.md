![PantryMatch bowl and leaves](custom_components/pantrymatch/brand/icon.png)
# PantryMatch · Home Assistant 0.5.0

Choose **Number of meal suggestions** in PantryMatch → Configure (1–10, default 3). The limit applies after filtering. Photos and titles link to Mealie. **I made this** lets administrators enter and confirm quantities in Grocy stock units for exact matches. Check Grocy before retrying interrupted updates; they may be partial.

Find dinner by comparing Mealie recipes with positive Grocy stock. The admin sidebar shows complete matches first, then recipes with the fewest missing ingredients. Search by title or filter by missing count. Open **Review missing**, uncheck anything you already have, and press **Add selected to list**. No automatic writes. Existing open items are checked by name before adding. Test with a disposable list first.

## Try it

Open `preview.html` locally for an offline demo with sample recipes and temporary lists. Reload to reset. The demo substitutes Home Assistant services, not the panel code.

1. Extract the integration ZIP into a test Home Assistant configuration directory. For a GitHub source download copy `custom_components/pantrymatch` into `config/custom_components/`. Verify `config/custom_components/pantrymatch/manifest.json` exists.
2. Restart the test instance. As an administrator go to **Settings → Devices & services → Add integration → PantryMatch**.
3. Supply the Grocy root URL and API key, and Mealie root URL and API token (without `Bearer`). Do not append `/api`. Use trusted HTTPS endpoints accessible from Home Assistant without interactive login or redirects. Keys are stored in the HA config entry; protect backups.
4. Optionally map recipe names to inventory names, one per line, e.g. `milk=lettmelk`. Open **PantryMatch** in the sidebar. Refresh bypasses the five-minute cache. If needed reload the browser.

## Scope

One provider pair per installation. Only Grocy and Mealie ship today. In `providers.py`, register an async `(session, base_url, key)` function in `INVENTORY` returning product names or `RECIPES` returning `(title, ingredient_names)` pairs. Setup reads both registries. Different authentication schemes may need additional configuration fields.

Matches ignore case and extra spaces, not spelling differences. Unstructured recipe lines use best-effort quantity stripping. Recipes without usable ingredients or with blank lines are skipped. Stock is not the product catalogue. No quantity, expiry, dietary safety or substitution checks. Review suggestions before shopping. Empty stock makes all ingredients appear missing.

## Verify from repository root

With Home Assistant Core installed (smoke tested with 2026.12.4):

```sh
PYTHONPATH=. python -m unittest discover -s tests
PYTHONPATH=. python tests/smoke.py
```

With Python Playwright and Chromium installed:

```sh
python tests/preview.py
python tests/browser.py
```

The smoke test isolates provider and transport calls. The browser test uses simulated lists. Neither tests a production installation.
## Settings (0.3.0)
Open **Settings → Devices & services → Integrations → PantryMatch → Configure** as an administrator. Change Grocy and Mealie URLs or credentials (blank keeps the current key for unchanged URLs). Choose a shared default writable to-do list here. The sidebar uses only this destination. Saving does not add items.
Enable **Prioritize stock expiring soon** for earliest dates first, from today through 1–30 days ahead (default 3). Check the Use soon labels and food condition; past dates are not boosted. Matching checks names, not amounts or food safety.

## Mealie filters
In Configure, common English and Norwegian drink categories and tags are hidden by default. Choose meal categories to restrict suggestions to positively labelled recipes. Exclusions override inclusions. Unlabelled drinks cannot be recognised automatically.
