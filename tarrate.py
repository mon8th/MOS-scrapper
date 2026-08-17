import asyncio
import httpx
import csv
from pathlib import Path

URL = "https://newapi-businessregistration.moc.gov.kh/front/public/search/entity"
LIMIT = 100

workers = asyncio.Semaphore(5)

OUTPUT_DIR = Path("COMPANY")
OUTPUT_DIR.mkdir(exist_ok=True)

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
                    f"Companies found: {len(companies)}"
                )
                return data
            except httpx.HTTPStatusError as e:
                print(
                    f"Page {page} failed "
                    f"with status {e.response.status_code} "
                    f"attempt {attempt}/3"
                )
            except httpx.RequestError as e:
                print(
                    f"Page {page} network error: {e} "
                    f"attempt {attempt}/3"
                )
            await asyncio.sleep(2 * attempt)
        print(f"Page {page} permanently failed")
        return None

def save_scrape_to_csv(data, filename="companies.csv"):
    if not data:
        print("No data to save")
        return
    companies = []
    for result in data:
        if result is None:
            continue
        page_companies = (
            result
            .get("data", {})
            .get("companies", [])
        )
        companies.extend(page_companies)
    if not companies:
        print("No companies found")
        return
    
    fieldnames = [
        "_id"
    ]

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )
        writer.writeheader()
        for company in companies:
            writer.writerow(company)
    print(
        f"Saved {len(companies)} companies "
        f"to {filename}"
    )


async def main():
    async with httpx.AsyncClient(
        timeout=300
    ) as client:
        todo = [
            fetch_page(client, i)
            for i in range(1, 10)
        ]
        results = await asyncio.gather(*todo)
        save_scrape_to_csv(
            results,
            "comp/companies.csv"
        )
        success = [
            result
            for result in results
            if result is not None
        ]
        print(
            f"Successful pages: "
            f"{len(success)}/{len(results)}"
        )
asyncio.run(main())