from hikvision_client import HikvisionClient
import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

def test_get_events():
    ip = os.getenv("DEFAULT_DEVICE_IP")
    user = os.getenv("DEFAULT_USERNAME")
    pwd = os.getenv("DEFAULT_PASSWORD")

    print(f"Connecting to {ip} as {user}...")
    client = HikvisionClient(ip, user, pwd)

    # Define time range (e.g., today)
    # Adjust as needed for testing
    start_time = "2024-05-01T08:00:00+08:00" # Example from prompt
    end_time = "2024-05-01T18:00:00+08:00"   # Example from prompt
    
    # Or use current time for realism if device has recent events
    # start_time = datetime.now().strftime("%Y-%m-%dT00:00:00+00:00")
    # end_time = datetime.now().strftime("%Y-%m-%dT23:59:59+00:00")

    print(f"Fetching events from {start_time} to {end_time}...")
    
    try:
        events = client.get_event_access(start_time, end_time, max_results=10)
        print(f"Found {len(events)} events.")
        if events:
            print("First event sample:")
            print(json.dumps(events[0], indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_get_events()
