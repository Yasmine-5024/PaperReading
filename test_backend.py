import requests
import time
import os

BASE_URL = "http://localhost:8000"

def test_pipeline():
    # 1. Ingest
    print("Ingesting PDF...")
    with open("test_verification.pdf", "rb") as f:
        files = {"file": f}
        res = requests.post(f"{BASE_URL}/ingest", files=files)
    
    if res.status_code != 200:
        print(f"Ingest failed: {res.text}")
        return
        
    paper_id = res.json()["paper_id"]
    print(f"Paper ID: {paper_id}")
    
    # 2. Generate
    print("Generating notes... (this may take a moment)")
    res = requests.post(f"{BASE_URL}/generate/{paper_id}")
    
    if res.status_code != 200:
        print(f"Generation failed: {res.text}")
        # Print full traceback if available in response
        try:
            print(res.json())
        except:
            pass
        return

    print("Generation successful!")
    print(str(res.json())[:500])

    # 3. Export
    print("Exporting notes...")
    res = requests.get(f"{BASE_URL}/export/{paper_id}")
    
    if res.status_code != 200:
        print(f"Export failed: {res.text}")
        return

    print("Export successful!")
    print(res.text[:200])

    # 4. Test PDF Endpoint
    print("Testing PDF endpoint...")
    res = requests.get(f"{BASE_URL}/papers/{paper_id}/pdf")
    if res.status_code != 200:
        print(f"PDF Endpoint failed: {res.status_code}")
    else:
        print("PDF Endpoint working.")

    # 5. Test JSON Endpoint
    print("Testing JSON endpoint...")
    res = requests.get(f"{BASE_URL}/papers/{paper_id}/json")
    if res.status_code != 200:
        print(f"JSON Endpoint failed: {res.status_code}")
    else:
        print("JSON Endpoint working.")
        # print(str(res.json())[:200])

if __name__ == "__main__":
    test_pipeline()
