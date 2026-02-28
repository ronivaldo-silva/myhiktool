from hikvision_client import HikvisionClient
import os
import json
from dotenv import load_dotenv

load_dotenv()

def test_get_users():
    ip = '10.66.192.120'
    user = 'admin'
    pwd = '@ThinKim2020'

    print(f"Connecting to {ip} as {user}...")
    client = HikvisionClient(ip, user, pwd)

    print("\nFetching first page of users (max 5)...")
    try:
        response = client.get_user(position=0, max_results=5, has_face=False)
        print(json.dumps(response, indent=2))
        
        matches = response.get('UserInfoSearch', {}).get('totalMatches', 0)
        print(f"Total Matches: {matches}")
        
    except Exception as e:
        print(f"Error: {e}")

    print("\nTesting filter by name (e.g. 'admin' or something common)...")
    try:
        # Adjust name to something likely to exist or just test the call doesn't crash
        response = client.get_user(position=0, max_results=5, name="RONIVALDO SILVA")
        print(json.dumps(response, indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_get_users()
