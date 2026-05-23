import requests
import sys

url = "https://www.qmjianli.com/cvs/26568V74UM70JFNO"

try:
    r = requests.get(url, timeout=30)
    print(f"Status: {r.status_code}")
    print(f"Content-Type: {r.headers.get('content-type')}")
    print(f"Content length: {len(r.text)}")
    print("---FIRST 3000 CHARS---")
    print(r.text[:3000])
    print("---END PREVIEW---")
except Exception as e:
    print(f"Error: {e}")