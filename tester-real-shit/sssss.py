import sssss

URL = "https://newapi-businessregistration.moc.gov.kh/front/public/search/entity"

all_ids = []

with sssss.Client(timeout=3000) as client:
    for i in range(1, 3770):
        payload = {
            "page": i,
            "limit": 100,
        }
        response = client.post(URL, data=payload)
        response.raise_for_status()
        data = response.json()
        companies = data["data"]["companies"]
        for company in companies:
            all_ids.append(company["_id"])
    print(f"total ids: {len(all_ids)}")

## it reads all the ids and save it but the thing is that the httpx will run one by one and it will take a lot of time to finish