import requests

from config import settings


class ShopifyClient:
    def __init__(self):
        self.shop = settings.shopify_shop
        self.client_id = settings.shopify_client_id
        self.client_secret = settings.shopify_client_secret

        self.base_url = f"https://{self.shop}.myshopify.com"
        self.access_token = None

    def authenticate(self) -> None:
        url = f"{self.base_url}/admin/oauth/access_token"

        response = requests.post(
            url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "access_token" not in data:
            raise RuntimeError("Shopify did not return an access token.")

        self.access_token = data["access_token"]

    def get_products(self, limit: int = 5):
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        query = """
        query GetProducts($first: Int!) {
            products(first: $first) {
                nodes {
                    id
                    title
                    status
                }
            }
        }
        """

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={
                "query": query,
                "variables": {
                    "first": limit,
                },
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        return data["data"]["products"]["nodes"]

    def get_access_scopes(self):
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        query = """
        {
            currentAppInstallation {
                accessScopes {
                    handle
                }
            }
        }
        """

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={"query": query},
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        scopes = data["data"]["currentAppInstallation"]["accessScopes"]

        return [scope["handle"] for scope in scopes]

    def create_product(
        self,
        title: str,
        description: str,
        sku: str | None = None,
        price: float | None = None,
        lot_number: str | None = None,
        weight_grams: float | None = None,
        image_urls: list[str] | None = None,
    ):
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        mutation = """
        mutation CreateProduct(
            $product: ProductCreateInput!,
            $media: [CreateMediaInput!]
        ) {
            productCreate(
                product: $product,
                media: $media
            ) {
                product {
                    id
                    title
                    handle
                    variants(first: 1) {
                        nodes {
                            id
                        }
                    }
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """

        product_input = {
            "title": title,
            "descriptionHtml": description,
            "status": "DRAFT",
            "productType": "Ancient Coin",
            "vendor": "Ancient Coin Manager",
        }

        if lot_number:
            product_input["metafields"] = [
                {
                    "namespace": "custom",
                    "key": "lot_number",
                    "type": "single_line_text_field",
                    "value": str(lot_number),
                }
            ]

        media = [
            {
                "originalSource": image_url,
                "mediaContentType": "IMAGE",
                "alt": title,
            }
            for image_url in image_urls or []
        ]

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={
                "query": mutation,
                "variables": {
                    "product": product_input,
                    "media": media,
                },
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        result = data["data"]["productCreate"]

        if result["userErrors"]:
            raise RuntimeError(result["userErrors"])

        product = result["product"]

        variant_id = product["variants"]["nodes"][0]["id"]

        self.update_variant(
            product_id=product["id"],
            variant_id=variant_id,
            sku=sku,
            price=price,
            weight_grams=weight_grams,
        )

        return product
    

    def update_variant(
        self,
        product_id: str,
        variant_id: str,
        sku: str | None = None,
        price: float | None = None,
        weight_grams: float | None = None,
    ):
        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        mutation = """
        mutation UpdateVariant(
            $productId: ID!,
            $variants: [ProductVariantsBulkInput!]!
        ) {
            productVariantsBulkUpdate(
                productId: $productId,
                variants: $variants
            ) {
                productVariants {
                    id
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """

        variant = {
            "id": variant_id,
        }

        if price is not None:
            variant["price"] = str(price)

        inventory_item = {}

        if sku:
            inventory_item["sku"] = str(sku)

        if weight_grams is not None:
            inventory_item["measurement"] = {
                "weight": {
                    "value": float(weight_grams),
                    "unit": "GRAMS",
                }
            }

        if inventory_item:
            variant["inventoryItem"] = inventory_item

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={
                "query": mutation,
                "variables": {
                    "productId": product_id,
                    "variants": [variant],
                },
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        result = data["data"]["productVariantsBulkUpdate"]

        if result["userErrors"]:
            raise RuntimeError(result["userErrors"])

    def get_product_for_update(self, product_id: str):
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        query = """
        query GetProduct($id: ID!) {
            product(id: $id) {
                id
                variants(first: 1) {
                    nodes {
                        id
                    }
                }
            }
        }
        """

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={
                "query": query,
                "variables": {
                    "id": product_id,
                },
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        return data["data"]["product"]


    def update_product(
        self,
        product_id: str,
        title: str,
        description: str,
        sku: str | None = None,
        price: float | None = None,
        lot_number: str | None = None,
        weight_grams: float | None = None,
    ):
        if not self.access_token:
            self.authenticate()

        url = f"{self.base_url}/admin/api/2026-07/graphql.json"

        mutation = """
        mutation UpdateProduct($product: ProductUpdateInput!) {
            productUpdate(product: $product) {
                product {
                    id
                    title
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """

        product_input = {
            "id": product_id,
            "title": title,
            "descriptionHtml": description,
        }

        if lot_number:
            product_input["metafields"] = [
                {
                    "namespace": "custom",
                    "key": "lot_number",
                    "type": "single_line_text_field",
                    "value": str(lot_number),
                }
            ]

        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.access_token,
            },
            json={
                "query": mutation,
                "variables": {
                    "product": product_input,
                },
            },
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise RuntimeError(data["errors"])

        result = data["data"]["productUpdate"]

        if result["userErrors"]:
            raise RuntimeError(result["userErrors"])

        product = self.get_product_for_update(product_id)

        variant_id = product["variants"]["nodes"][0]["id"]

        self.update_variant(
            product_id=product_id,
            variant_id=variant_id,
            sku=sku,
            price=price,
            weight_grams=weight_grams,
        )

        return result["product"]