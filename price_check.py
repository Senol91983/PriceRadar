import json
import urllib.request
from decimal import Decimal
from html.parser import HTMLParser


class PriceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.price = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)

        if tag == "meta":
            if data.get("property") == "product:price:amount" or data.get("itemprop") == "price":
                self.price = data.get("content")


def get_price(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        html = response.read().decode(
            "utf-8", errors="replace"
        )

    parser = PriceParser()
    parser.feed(html)

    if parser.price is None:
        raise ValueError("Kein Preis gefunden")

    return Decimal(parser.price)


def main():
    print("PriceRadar Preisprüfung gestartet")

    with open("products.json", encoding="utf-8") as file:
        products = json.load(file)

    for product in products:
        try:
            price = get_price(product["url"])
            target = Decimal(str(product["target"]))

            print(product["name"])
            print(f"Aktueller Preis: {price} EUR")
            print(f"Wunschpreis: {target} EUR")

            if price <= target:
                print("PREISALARM: Wunschpreis erreicht!")
            else:
                print("Wunschpreis noch nicht erreicht")

        except Exception as error:
            print(f"Preisabfrage fehlgeschlagen: {error}")


if __name__ == "__main__":
    main()
