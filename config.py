import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    shopify_shop: str
    shopify_client_id: str
    shopify_client_secret: str

    airtable_token: str
    airtable_base_id: str
    airtable_table_name: str

    @classmethod
    def from_env(cls) -> "Settings":
        values = {
            "SHOPIFY_SHOP": os.getenv("SHOPIFY_SHOP"),
            "SHOPIFY_CLIENT_ID": os.getenv("SHOPIFY_CLIENT_ID"),
            "SHOPIFY_CLIENT_SECRET": os.getenv("SHOPIFY_CLIENT_SECRET"),
            "AIRTABLE_TOKEN": os.getenv("AIRTABLE_TOKEN"),
            "AIRTABLE_BASE_ID": os.getenv("AIRTABLE_BASE_ID"),
            "AIRTABLE_TABLE_NAME": os.getenv("AIRTABLE_TABLE_NAME"),
        }

        missing = [
            name
            for name, value in values.items()
            if not value
        ]

        if missing:
            raise RuntimeError(
                f"Missing environment variables: {', '.join(missing)}"
            )

        return cls(
            shopify_shop=values["SHOPIFY_SHOP"],
            shopify_client_id=values["SHOPIFY_CLIENT_ID"],
            shopify_client_secret=values["SHOPIFY_CLIENT_SECRET"],
            airtable_token=values["AIRTABLE_TOKEN"],
            airtable_base_id=values["AIRTABLE_BASE_ID"],
            airtable_table_name=values["AIRTABLE_TABLE_NAME"],
        )


settings = Settings.from_env()