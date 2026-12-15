import json
import re
import sys
from decimal import Decimal
from playwright.sync_api import sync_playwright


def get_price(page, product):
    page.goto(
        product["url"],
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(5000)

    name = product["name"]

    if "Bambu" in name:
        label = "P2S Combo"
    elif "DJI" in name:
        label = "Osmo Pocket 3 Standard Combo"
    else:
        label = "Snapmaker U1"

    matches = page.get_by_text(label, exact=True)

    for i in range(matches.count()):
        element = matches.nth(i)

        if not element.is_visible():
            continue

        for level in range(1, 4):
            parent = element.locator(
                "xpath=" + "/".join([".."] * level)
            )

            text = parent.inner_text()

            prices = re.findall(
                r"(?:€\s*([\d.,]+)|([\d.,]+)\s*€)",
                text
            )

            values = set()

            for a, b in prices:
                value = a or b

                if "," in value:
                    value = value.replace(".", "")
                    value = value.replace(",", ".")

                try:
                    price = Decimal(value)

                    if price > 0:
                        values.add(price)

                except Exception:
                    pass

            if len(values) == 1:
                return values.pop()

    raise ValueError(
        "Kein eindeutiger Produktpreis gefunden"
    )


def main():
    print("PriceRadar V2 gestartet")

    with open(
        "products.json",
        encoding="utf-8"
    ) as file:
        products = json.load(file)

    errors = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True
        )

        page = browser.new_page(
            locale="de-DE",
            timezone_id="Europe/Berlin"
        )

        for product in products:
            print("=" * 40)
            print(product["name"])

            try:
                price = get_price(page, product)
                target = Decimal(
                    str(product["target"])
                )

                print(f"Aktueller Preis: {price:.2f} EUR")
                print(f"Wunschpreis: {target:.2f} EUR")

                if price <= target:
                    print("PREISALARM!")
                    print("Wunschpreis erreicht!")
                    print(product["url"])
                else:
                    print("Noch zu teuer")

            except Exception as error:
                errors += 1
                print(f"Fehler: {error}")

        browser.close()

    print("=" * 40)
    print(f"Produkte: {len(products)}")
    print(f"Fehler: {errors}")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
