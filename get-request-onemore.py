import asyncio
import csv
import json
import httpx
from pathlib import Path

INPUT_CSV = Path("COMPANY/companies.csv")
BATCH_SIZE = 50
URL = "https://newapi-businessregistration.moc.gov.kh/" "front/public/search"

workers = asyncio.Semaphore(5)

OUTPUT_DIR = Path("Companies-info-after-scrape")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def save_batch(results, batch_nums):
    output_file = (OUTPUT_DIR / f"details_50_id_({batch_nums}).json")
    clean_results = [
        result
        for result in results
        if result is not None
    ]

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            clean_results,
            f,
            ensure_ascii=False,
            indent=2
        )
    print(
        f"Saved {len(clean_results)} records "
        f"to {output_file}"
    )


def create_id():
    ids = []
    with open(INPUT_CSV, "r", newline="", encoding="utf-8-sig") as c:
        reader = csv.DictReader(c)
        for row in reader:
            company_id = row.get("_id")

            if company_id:
                ids.append(company_id)
    return ids


async def fetch_id_companies(client, company_id):
    async with workers:
        for attempt in range(1, 4):
            try:
                response = await client.get(f"{URL}/{company_id}")

                response.raise_for_status()
                data = response.json()
                print(f"done: {company_id}")
                return {"ids": company_id, "data": data}

            except httpx.HTTPStatusError as e:
                print(
                    f"Page {company_id} failed"
                    f"with {e.response.status_code}, "
                    f"attempt {attempt}/3"
                )
            await asyncio.sleep(2 * attempt)
        return None


async def main():
    ids = create_id()
    ids = ids[:900]
    async with httpx.AsyncClient(timeout=300) as client:
        for start in range(0, len(ids), BATCH_SIZE):
            batch_ids = ids[start:start + BATCH_SIZE]
            batch_nums = (start//BATCH_SIZE) + 1
            tasks = [
                fetch_id_companies(client, company_id)
                for company_id in batch_ids
            ]
            results = await asyncio.gather(*tasks)
            save_batch(results, batch_nums)
            
asyncio.run(main())
