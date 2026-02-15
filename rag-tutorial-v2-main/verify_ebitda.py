import requests
import json
import time

def test_query():
    url = "http://localhost:5000/api/query"
    payload = {
        "question": "Which company has the lowest EBITDA?",
        "user_id": "test_user",
        "department": "Verification"
    }
    headers = {"Content-Type": "application/json"}
    
    print(f"Sending query: {payload['question']}")
    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            data = response.json()
            with open("verify_result.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
            print("Response saved to verify_result.json")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_query()
