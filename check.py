import json, os, hashlib
import requests

URL = "https://lakshadweep.irctc.co.in/alert-announcements"
API = "https://lakshadweep.irctc.co.in/api/v1/alert?isActive=true&announcementType=ALERTS&page=0&limit=10"
ONESIGNAL_APP_ID = "27da6608-0d50-4819-a2aa-fe50518d111a"
ONESIGNAL_API_KEY = os.environ["ONESIGNAL_API_KEY"]

items = []
try:
    res = requests.get(API, headers={
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Referer": URL
    }, timeout=60)
    data = res.json()
    alert_list = data.get("data", {}).get("alertList", [])
    print(f"Alerts found: {len(alert_list)}")

    for item in alert_list:
        title = (item.get("title") or "").strip()
        if not title:
            continue
        description = (item.get("description") or "").strip()
        pdf_url = item.get("documentUrl") or ""
        updated_on = item.get("updatedAt") or item.get("visibleFrom") or ""
        # id: IRCTC id + updated time - puthiyathu / update aayal notification varum
        raw_id = str(item.get("id") or "") + "|" + title + "|" + str(updated_on)
        item_id = hashlib.md5(raw_id.encode()).hexdigest()
        items.append({
            "id": item_id,
            "title": title,
            "description": description[:1000],
            "pdf_url": pdf_url,
            "updated_on": str(updated_on)
        })
        print(f"- {title}")
except Exception as e:
    print(f"API error: {e}")

try:
    last = json.load(open("last.json"))
except:
    last = []
last_ids = [x["id"] if isinstance(x, dict) else x for x in last]

for item in items:
    if item["id"] not in last_ids:
        print(f"NEW: {item['title']}")
                r = requests.post("https://api.onesignal.com/notifications",
            headers={"Authorization": f"Basic {ONESIGNAL_API_KEY}", "Content-Type": "application/json"},
            json={"app_id": ONESIGNAL_APP_ID, "included_segments": ["All"],
                  "headings": {"en": "🚢 New IRCTC Alert"},
                  "contents": {"en": item["title"]},
                  "data": {"pdf_url": item["pdf_url"], "title": item["title"]}})
                print("OneSignal:", r.status_code, r.text)

json.dump(items, open("last.json", "w"))
print(f"Done. Total: {len(items)}")
