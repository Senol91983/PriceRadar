import json
import urllib.request
from decimal import Decimal
from html.parser import HTMLParser


class PriceParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.prices = []
        self.json_data = []
        self.in_json = False
        self.buffer = ""

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)

        if tag == "meta":
            if (
                data.get("property") == "product:price:amount"
                or data.get("itemprop") == "price"
                or data.get("property") == "og:price:amount"
            ):
                value = data.get("content")
                if value:
                    self.prices.append(value)

        if tag == "script":
            if data.get("type") == "application/ld+json":
                self.in_json = True
                self.buffer = ""

    def handle_data(self, data):
        if self.in_json:
            self.buffer += data

    def handle_endtag(self, tag):
        if tag == "script" and self.in_json:
            self.in_json = False

            try:
                self.json_data.append(json.loads(self.buffer))
            except ValueError:
                pass


def find_offers(data):

    if isinstance(data, dict):

        if data.get("@type") == "Offer":
            if data.get("priceCurrency") == "EUR":
                if "price" in data:
                    yield data["price"]

        for value in data.values():
            yield from find_offers(value)

    elif isinstance(data, list):
        for item in data:
            yield from find_offers(item)


def get_price(url):

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "de-DE,de;q=0.9"
        }
    )

    with urllib.request.urlopen(
        request, timeout=30
    ) as response:

        html = response.read().decode(
            "utf-8", errors="replace"
        )

    parser = PriceParser()
    parser.feed(html)

    candidates = []

    for data in parser.json_data:
        candidates.extend(find_offers(data))

    if not candidates:
        candidates = parser.prices

    prices = set()

    for value in candidates:
        try:
            price = Decimal(str(value).replace(",", "."))

            if price.is_finite() and price > 0:
                prices.add(price)

        except Exception:
            pass

    if not prices:
        raise ValueError("Kein Preis gefunden")

    if len(prices) > 1:
        raise ValueError(
            "Mehrere Preise gefunden. Produktvariante unklar."
        )

    return prices.pop()


def main():

    print("=" * 40)
    print("PriceRadar Preisueberwachung")
    print("=" * 40)

    with open("products.json", encoding="utf-8") as file:
        products = json.load(file)

    if not products:
        print("Keine Produkte eingetragen")
        return

    errors = 0

    for product in products:

        print()
        print("-" * 40)
        print("Produkt:", product["name"])

        try:

            price = get_price(product["url"])
            target = Decimal(str(product["target"]))

            print(f"Aktueller Preis: {price:.2f} EUR")
            print(f"Wunschpreis: {target:.2f} EUR")

            if price <= target:
                print("PREISALARM!")
                print("Wunschpreis erreicht!")
                print(product["url"])
            else:
                print("Wunschpreis noch nicht erreicht")

        except Exception as error:
            errors += 1
            print(f"Preisabfrage fehlgeschlagen: {error}")

    print()
    print("=" * 40)
    print("Preispruefung abgeschlossen")
    print(f"Produkte: {len(products)}")
    print(f"Fehler: {errors}")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
