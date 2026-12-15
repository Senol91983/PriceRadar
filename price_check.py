
import json
import re
import sys
from decimal import Decimal
from playwright.sync_api import sync_playwright


def parse_price(value):
    value = str(value).strip()
    value = value.replace("€", "")
    value = value.replace("EUR", "")
    value = re.sub(r"\s+", "", value)

    if "," in value and "." in value:
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "")
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        value = value.replace(",", ".")

    price = Decimal(value)

    if not price.is_finite() or price <= 0:
        raise ValueError("Ungueltiger Preis")

    return price


def find_prices(text):
    values = set()

    matches = re.findall(
        r"(?:€\s*([\d.,]+)|([\d.,]+)\s*(?:€|EUR))",
        text
    )

    for a, b in matches:
        try:
            values.add(parse_price(a or b))
        except Exception:
            pass

    return values


def find_offers(data):
    prices = set()

    if isinstance(data, list):
        for item in data:
            prices.update(find_offers(item))

    elif isinstance(data, dict):
        if (
            data.get("@type") == "Offer"
            and data.get("priceCurrency") == "EUR"
            and "price" in data
        ):
            try:
                prices.add(parse_price(data["price"]))
            except Exception:
                pass

        for value in data.values():
            if isinstance(value, (dict, list)):
                prices.update(find_offers(value))

    return prices


def get_price(page, product):
    response = page.goto(
        product["url"],
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.wait_for_timeout(7000)

    print("Webseite:", page.url)
    print("Titel:", page.title())

    if response and response.status >= 400:
        raise ValueError(
            f"HTTP-Fehler {response.status}"
        )

    name = product["name"]

    if "Bambu" in name:
        labels = [
            "P2S Combo",
            "P2S + AMS",
        ]

    elif "DJI" in name:
        labels = [
            "Osmo Pocket 3 Standard Combo",
            "Osmo Pocket 3 Standard",
        ]

    else:
        labels = ["Snapmaker U1"]

    candidates = set()

    for label in labels:
        matches = page.get_by_text(
            label,
            exact=False
        )

        for i in range(min(matches.count(), 30)):
            element = matches.nth(i)

            if not element.is_visible():
                continue

            for level in range(1, 5):
                try:
                    parent = element.locator(
                        "xpath=" + "/".join([".."] * level)
                    )

                    text = parent.inner_text(timeout=3000)

                    if len(text) > 350:
                        break

                    prices = find_prices(text)

                    if len(prices) == 1:
                        candidates.update(prices)
                        break

                except Exception:
                    continue

    print("Variantenpreise:", sorted(candidates))

    if "Snapmaker" in name:
        structured = set()

        scripts = page.locator(
            'script[type="application/ld+json"]'
        )

        for i in range(scripts.count()):
            try:
                data = json.loads(
                    scripts.nth(i).text_content()
                )
                structured.update(find_offers(data))
            except Exception:
                pass

        print("Strukturierte Preise:", sorted(structured))

        if len(structured) == 1:
            if not candidates or candidates == structured:
                return structured.pop()

    if len(candidates) == 1:
        return candidates.pop()

    body = page.locator("body").inner_text()

    print("Gefundene Seitenpreise:")
    print(sorted(find_prices(body)))

    print("Seitentext zur Diagnose:")
    print(body[:3500])

    raise ValueError(
        "Kein eindeutiger Variantenpreis gefunden"
    )


def main():
    print("PriceRadar V3 gestartet")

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

        for product in products:
            print("=" * 40)
            print("Produkt:", product["name"])

            page = browser.new_page(
                locale="de-DE",
                timezone_id="Europe/Berlin"
            )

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

            finally:
                page.close()

        browser.close()

    print("=" * 40)
    print("Preispruefung abgeschlossen")
    print(f"Produkte: {len(products)}")
    print(f"Erfolgreich: {len(products) - errors}")
    print(f"Fehler: {errors}")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
