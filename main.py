from clients.airtable import AirtableClient
from services.product_sync_service import ProductSyncService


PAGE_SIZE = 50
MAX_RECORDS = 1


def main():
    airtable = AirtableClient()
    sync_service = ProductSyncService()

    processed_count = 0
    created_count = 0
    updated_count = 0
    failed_count = 0

    offset = None
    page_number = 1

    while processed_count < MAX_RECORDS:
        print(f"\n📄 Reading Airtable page {page_number}...")

        page = airtable.get_page(
            page_size=PAGE_SIZE,
            offset=offset,
        )

        records = page["records"]
        offset = page["offset"]

        if not records:
            break

        for record in records:
            if processed_count >= MAX_RECORDS:
                break

            processed_count += 1

            try:
                result = sync_service.sync_record(record)

                if result == "created":
                    created_count += 1

                elif result == "updated":
                    updated_count += 1

            except Exception as error:
                failed_count += 1
                print(f"❌ Failed: {error}")

        if not offset:
            break

        page_number += 1

    print("\n==============================")
    print("SYNC FINISHED")
    print("==============================")
    print("Processed:", processed_count)
    print("Created:", created_count)
    print("Updated:", updated_count)
    print("Failed:", failed_count)


if __name__ == "__main__":
    main()