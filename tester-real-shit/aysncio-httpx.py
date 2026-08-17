import asyncio
import httpx

URL = "https://newapi-businessregistration.moc.gov.kh/front/public/search/entity"
LIMIT = 100
slave = asyncio.Semaphore(3)


async def fetch_page(client, page):
    async with slave:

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
                print(f"\nPage {page} done")
                print(f"Companies found: {len(companies)}")
                for company in companies[:3]:
                    print(company)
                return data

            except httpx.HTTPStatusError as e:
                print(
                    f"Page {page} failed "
                    f"with {e.response.status_code}, "
                    f"attempt {attempt}/3"
                )

            except httpx.RequestError as e:
                print(
                    f"Page {page} network error: {e}, "
                    f"attempt {attempt}/3"
                )

            await asyncio.sleep(2 * attempt)
        return None

async def main():
    async with httpx.AsyncClient(timeout=200) as client:
        tasks = [
            fetch_page(client, i)
            for i in range(1, 10)
        ]

        results = await asyncio.gather(*tasks)
        successful = [
            result
            for result in results
            if result is not None
        ]

        print("Finished:", len(successful))


asyncio.run(main())