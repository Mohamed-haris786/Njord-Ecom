from decimal import Decimal, InvalidOperation
import re
import csv
from django.core.management.base import BaseCommand
from napp.models import Category, Product

def clean_decimal(value, default="0"):
    if value is None:
        return Decimal(default)

    value = value.strip()

    if not value:
        return Decimal(default)

    # Remove currency symbols, commas, and other formatting.
    value = re.sub(r"[$₹€£,\s]", "", value)

    try:
        return Decimal(value)
    except InvalidOperation:
        return Decimal(default)

class Command(BaseCommand):
    help = "Import products from the Product_Details CSV (categories are created automatically)"
    
    def add_arguments(self, parser):
        parser.add_argument("products_csv")
        parser.add_argument("--categories", help="optional Categories.csv (only name, description, status are used)")

    def handle(self, *args, **opts):
        if opts["categories"]:
            with open(opts["categories"], newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    Category.objects.update_or_create(
                        name=r["name"].strip(),
                        defaults={"description": r.get("description", ""),
                                  "status": r.get("status", "1").strip() == "1"})
        cats = {c.name: c for c in Category.objects.all()}
        products = []
        with open(opts["products_csv"], newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                name = r["categories"].strip()
                if name not in cats:
                    cats[name] = Category.objects.create(name=name)
                products.append(Product(
                    category=cats[name], name=r["name"], image=r["Image"], vendor=r["vendor"],
                    product_code=r["product"], quantity=int(float(r["quantity"])),
                    original_price=clean_decimal(r["original_price"]),
                    selling_price=clean_decimal(r["selling_price"]),
                    offer_percentage = int(float(r["offer_percentage"].strip().replace("%", "") or 0)), description=r["description"],
                    status=r["status"].strip() == "1", trending=r["trending"].strip() == "1",
                    source_db=r["source_db"]))
        Product.objects.bulk_create(products, batch_size=500, ignore_conflicts=True)
        self.stdout.write(f"Read {len(products)} rows. Products in database now: {Product.objects.count()}")
