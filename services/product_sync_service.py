from clients.airtable import AirtableClient
from clients.shopify import ShopifyClient


class ProductSyncService:
    def __init__(self):
        self.airtable = AirtableClient()
        self.shopify = ShopifyClient()

    def sync_record(self, record: dict):
        record_id = record["id"]
        fields = record.get("fields", {})

        lot_number = fields.get("Lot Number")
        sku = fields.get("Product SKU")
        title = fields.get("Coin Name")

        if not title:
            print(f"⏭️ Skip Lot {lot_number}: missing Coin Name")
            return "skipped"

        description = (
            fields.get("Human Description")
            or fields.get("AI Description")
            or ""
        )

        price = (
            fields.get("Manual Price")
            or fields.get("Suggested AI Price")
        )

        weight = fields.get("Weight")

        attachments = fields.get("Obverse Image", [])

        image_urls = [
            attachment["url"]
            for attachment in attachments
            if attachment.get("url")
        ]

        shopify_product_id = fields.get("Shopify Product ID")

        # EXISTING PRODUCT → UPDATE
        if shopify_product_id:
            print(f"🔄 Updating Lot {lot_number} | SKU {sku}")

            product = self.shopify.update_product(
                product_id=shopify_product_id,
                title=title,
                description=description,
                sku=sku,
                price=price,
                lot_number=lot_number,
                weight_grams=weight,
            )

            print("✅ Updated:", product["title"])

            return "updated"

        # NEW PRODUCT → CREATE
        print(f"➕ Creating Lot {lot_number} | SKU {sku}")

        product = self.shopify.create_product(
            title=title,
            description=description,
            sku=sku,
            price=price,
            lot_number=lot_number,
            weight_grams=weight,
            image_urls=image_urls,
        )

        product_id = product["id"]
        handle = product["handle"]

        shopify_url = (
            f"https://{self.shopify.shop}.myshopify.com/"
            f"products/{handle}"
        )

        self.airtable.update_record(
            record_id=record_id,
            fields={
                "Shopify Product ID": product_id,
                "Shopify URL": shopify_url,
            },
        )

        print("✅ Created:", product["title"])
        print("✅ Shopify ID saved to Airtable")

        return "created"