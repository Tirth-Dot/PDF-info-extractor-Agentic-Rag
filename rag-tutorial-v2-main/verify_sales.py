import requests
import json

def test_sales_query():
    url = "http://localhost:5000/api/query"
    payload = {
        "question": "Which company has the highest Sales?",
        "user_id": "debug_user",
        "department": "Debug"
    }
    headers = {"Content-Type": "application/json"}
    
    print(f"Sending query: {payload['question']}")
    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            data = response.json()
            with open("verify_sales_result.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
            print("Response saved to verify_sales_result.json")
            print("Response Preview:", data.get("response")[:200])
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_sales_query()
