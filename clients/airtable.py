import requests

from config import settings


class AirtableClient:
    def __init__(self):
        self.token = settings.airtable_token
        self.base_id = settings.airtable_base_id
        self.table_name = settings.airtable_table_name

        self.base_url = (
            f"https://api.airtable.com/v0/"
            f"{self.base_id}/{self.table_name}"
        )

    def get_page(
        self,
        page_size: int = 50,
        offset: str | None = None,
    ):
        params = {
            "pageSize": page_size,
        }

        if offset:
            params["offset"] = offset

        response = requests.get(
            self.base_url,
            headers={
                "Authorization": f"Bearer {self.token}",
            },
            params=params,
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        return {
            "records": data.get("records", []),
            "offset": data.get("offset"),
        }

    def update_record(
        self,
        record_id: str,
        fields: dict,
    ):
        url = f"{self.base_url}/{record_id}"

        response = requests.patch(
            url,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            json={
                "fields": fields,
            },
            timeout=30,
        )

        response.raise_for_status()

        return response.json()