import requests, json, os, hashlib, re
from bs4 import BeautifulSoup

URL = "https://lakshadweep.irctc.co.in/alert-announcements"
ONESIGNAL_APP_ID = "27da6608-0d50-4819-a2aa-fe50518d111b"
ONESIGNAL_API_KEY = os.environ["ONESIGNAL_API_KEY"]

# 1. Page edukkuka
headers = {"User-Agent": "Mozilla/5.0"}
html = requests.get(URL, headers=headers, timeout=30).text
soup = BeautifulSoup(html, 'html.parser')

# Alert cards - IRCTC structure
cards = soup.select('.announcement-card, .alert-card, .card') or soup.find_all('div')[:20]

items = []
for card in cards:
    text = card.get_text(" ", strip=True)
    if len(text) < 30 or "TICKET" not in text.upper():
        continue
    
    # Title - first line
    title = text.split("Updated")[0].strip()[:120]
    
    # Description - full text
    description = text[:1000]
    
    # Updated On
    m_upd = re.search(r'Updated On.*?(\d{2}/\d{2}/\d{4})', text)
    updated_on = m_upd.group(1) if m_upd else ""
    
    # PDF Link - View More / .pdf link
    pdf_url = ""
    for a in card.find_all("a", href=True):
        href = a["href"]
        if ".pdf" in href:
            pdf_url = href if href.startswith("http") else "https://lakshadweep.irctc.co.in" + href
            break
    
    # Sailing Date - EX- Kochi on 22.12.2026 pattern
    sailing = ""
    m_sail = re.search(r'EX-.*?on\s+(\d{2}\.\d{2}\.\d{4})', text)
    if m_sail:
        sailing = m_sail.group(1)
    else:
        # Backup: first DD.MM.YYYY in text
        m2 = re.search(r'(\d{2}\.\d{2}\.\d{4})', text)
        sailing = m2.group(1) if m2 else ""
    
    # FIX: Title alla, Full Content vechu ID
    full = title + "|" + description + "|" + updated_on + "|" + sailing
    item_id = hashlib.md5(full.encode()).hexdigest()
    
    items.append({
        "id": item_id,
        "title": title,
        "description": description,
        "sailing_date": sailing,
        "updated_on": updated_on,
        "pdf_url": pdf_url
    })
    if len(items) >= 5:
        break

# 2. Last seen nokku
try:
    last = json.load(open("last_seen.json"))
except:
    last = []
last_ids = [x["id"] if isinstance(x, dict) else x for x in last]

# 3. Pudiyathu undo?
for item in items:
    if item["id"] not in last_ids:
        print(f"NEW: {item['title']} | Sailing: {item['sailing_date']}")
        requests.post("https://api.onesignal.com/notifications",
            headers={"Authorization": f"Basic {ONESIGNAL_API_KEY}", "Content-Type": "application/json"},
            json={
                "app_id": ONESIGNAL_APP_ID,
                "included_segments": ["All"],
                "headings": {"en": "🚢 New IRCTC Alert"},
                "contents": {"en": f"{item['title']} - Sailing {item['sailing_date']}"},
                "url": item["pdf_url"] if item["pdf_url"] else URL,
                "data": {"pdf_url": item["pdf_url"], "title": item["title"], "sailing_date": item["sailing_date"]}
            })

# 4. Save cheyyu
json.dump(items, open("last_seen.json","w"))
print(f"Done. Total: {len(items)}")
