import requests, json, os, re
from bs4 import BeautifulSoup

URL = "https://lakshadweep.irctc.co.in/alert-announcements"
APP_ID = "27da6608-0d50-4819-a2aa-fe50518d111b"
API_KEY = os.environ["ONESIGNAL_API_KEY"]

html = requests.get(URL, headers={"User-Agent":"Mozilla/5.0"}, timeout=30).text
soup = BeautifulSoup(html, 'html.parser')
# Page-il ulla ellam headings edukkuka
titles = []
for t in soup.find_all(['h2','h3','h4']):
    txt = t.get_text(strip=True)
    if len(txt) > 10:
        titles.append(txt)
titles = titles[:10]

try:
    last = json.load(open("last.json"))
except:
    last = []

new = [t for t in titles if t not in last]
print("New:", new)

for item in new:
    requests.post("https://api.onesignal.com/notifications",
        headers={"Authorization": f"Basic {API_KEY}", "Content-Type":"application/json"},
        json={"app_id": APP_ID, "included_segments":["All"],
              "headings":{"en":"🚢 New IRCTC Alert"},
              "contents":{"en":item}, "url": URL})
    print("Sent:", item)

json.dump(titles, open("last.json","w"))
