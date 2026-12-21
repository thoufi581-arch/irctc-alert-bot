import json, os, hashlib, re
from playwright.sync_api import sync_playwright

URL = "https://lakshadweep.irctc.co.in/alert-announcements"
ONESIGNAL_APP_ID = "27da6608-0d50-4819-a2aa-fe50518d111b"
ONESIGNAL_API_KEY = os.environ["ONESIGNAL_API_KEY"]

items = []
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(URL, timeout=60000)
    page.wait_for_timeout(8000)
    text = page.inner_text("body")
    print(f"Page length: {len(text)}")
    
    # Ella links-il ninnu PDF edukku
    links = page.query_selector_all("a")
    pdf_map = {}
    for l in links:
        try:
            href = l.get_attribute("href") or ""
            if ".pdf" in href:
                pdf_map[l.inner_text().strip()[:30]] = href
        except: pass
    
    # Title + Description split cheyyu - IRCTC text-il ninnu
    # Simple: full text-il TICKET ullathu edukku
    if "TICKET" in text.upper():
        title = "Ticket Booking Information"
        description = text[:1000]
        m_upd = re.search(r'(\d{2}/\d{2}/\d{4})', text)
        updated_on = m_upd.group(1) if m_upd else ""
        m_sail = re.search(r'EX-.*?on\s+(\d{2}\.\d{2}\.\d{4})', text)
        sailing = m_sail.group(1) if m_sail else ""
        pdf_url = ""
        for v in pdf_map.values():
            pdf_url = v
            break
        if pdf_url and not pdf_url.startswith("http"):
            pdf_url = "https://lakshadweep.irctc.co.in" + pdf_url
        full = title + "|" + description + "|" + updated_on + "|" + sailing
        item_id = hashlib.md5(full.encode()).hexdigest()
        items.append({"id": item_id, "title": title, "description": description, "sailing_date": sailing, "updated_on": updated_on, "pdf_url": pdf_url})
    browser.close()

try:
    last = json.load(open("last.json"))
except:
    last = []
last_ids = [x["id"] if isinstance(x, dict) else x for x in last]

for item in items:
    if item["id"] not in last_ids:
        print(f"NEW: {item['title']} | Sailing: {item['sailing_date']}")
        requests_post = __import__("requests").post
        requests_post("https://api.onesignal.com/notifications",
            headers={"Authorization": f"Basic {ONESIGNAL_API_KEY}", "Content-Type": "application/json"},
            json={"app_id": ONESIGNAL_APP_ID, "included_segments": ["All"],
                  "headings": {"en": "🚢 New IRCTC Alert"},
                  "contents": {"en": f"{item['title']} - Sailing {item['sailing_date']}"},
                  "url": item["pdf_url"] if item["pdf_url"] else URL,
                  "data": {"pdf_url": item["pdf_url"], "title": item["title"], "sailing_date": item["sailing_date"]}})

json.dump(items, open("last.json","w"))
print(f"Done. Total: {len(items)}")
