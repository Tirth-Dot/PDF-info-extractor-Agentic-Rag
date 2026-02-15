import requests
import json
import sys

def test_query():
    url = "http://localhost:5000/api/query"
    payload = {
        "question": "Compare Infosys and TCS revenue per employee",
        "user_id": "test_user",
        "department": "Verification"
    }
    headers = {"Content-Type": "application/json"}
    
    print(f"Sending query: {payload['question']}")
    try:
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            print("\n" + "="*50)
            print("RESPONSE:")
            print("="*50)
            print(response_text)
            print("="*50)
            
            if "Detailed Analysis" in response_text:
                print("\n❌ FAILURE: 'Detailed Analysis' section found in output.")
            else:
                print("\n✅ SUCCESS: 'Detailed Analysis' section NOT found.")
                
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_query()
