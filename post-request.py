import asyncio
import httpx
import csv
from pathlib import Path

URL = "https://newapi-businessregistration.moc.gov.kh/front/public/search/entity"
LIMIT = 100

workers = asyncio.Semaphore(3)

OUTPUT_DIR = Path("COMPANY")
OUTPUT_DIR.mkdir(exist_ok=True)

BATCH_SIZE = 5


async def fetch_page(client, page):
    async with workers:
        for attempt in range(1, 4):
            try:
                response = await client.post(
                    URL,
                    json={
                        "page": page,
                        "limit": LIMIT
                    }
                )
                response.raise_for_status()
                data = response.json()
                companies = data["data"]["companies"]
                print(
                    f"Page {page} done | "
                    f"{len(companies)} companies"
                )
                return companies
            
            except httpx.HTTPStatusError as e:
                print(
                    f"Page {page} failed "
                    f"{e.response.status_code} "
                    f"attempt {attempt}/3"
                )
            except httpx.RequestError as e:
                print(
                    f"Page {page} network error "
                    f"attempt {attempt}/3"
                )
            await asyncio.sleep(2 * attempt)
        return []


def save_batch(companies, batch_num):
    filename = OUTPUT_DIR / f"companies_{batch_num}.csv"

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=["_id"],
            extrasaction="ignore"
        )
        writer.writeheader()
        
        for company in companies:
            writer.writerow(company)
    print(
        f"Saved {len(companies)} IDs "
        f"to {filename}"
    )

async def main():
    total_pages = 383
    batch_num = 1

    async with httpx.AsyncClient(
        timeout=300
    ) as client:

        for start in range(
            1,
            total_pages + 1,
            BATCH_SIZE
        ):

            end = min(
                start + BATCH_SIZE,
                total_pages + 1
            )

            todo = [
                fetch_page(client, i)
                for i in range(start, end)
            ]
            results = await asyncio.gather(*todo)
            companies = []
            for result in results:
                companies.extend(result)
            save_batch(
                companies,
                batch_num
            )
            batch_num += 1


asyncio.run(main())