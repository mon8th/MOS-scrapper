import asyncio
import csv
import json
import httpx
from pathlib import Path


INPUT_CSV = Path(
    "companies.csv"
)

URL = (
    "https://newapi-businessregistration.moc.gov.kh/"
    "front/public/search"
)

workers = asyncio.Semaphore(5)

OUTPUT_DIR = Path(
    "Companies-info-after-scrape"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

OUTPUT_FILE = (
    OUTPUT_DIR / "company_details.jsonl"
)

def create_id():
    ids=[]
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
                response = await client.get(
                    f'{URL}/{company_id}'
                )
                
                response.raise_for_status()
                data = response.json()
                print(f'done: {company_id}')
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
    ids = ids[:10]
    async with httpx.AsyncClient(timeout=200) as client:
        tasks= [
            fetch_id_companies(client, company_id) for company_id in ids
        ]
        results = await asyncio.gather(*tasks)
        
        with open(OUTPUT_FILE, "w", encoding="utf-8-sig") as f:
            for result in results:
                if result is not None:
                    f.write(json.dumps(
                        result, ensure_ascii=False
                    )+ "\n" ) 
        print(f'printed to {OUTPUT_FILE}')
        
asyncio.run(main())