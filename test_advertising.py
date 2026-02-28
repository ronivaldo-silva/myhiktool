from hikvision_client import HikvisionClient
import os
import json
from dotenv import load_dotenv

load_dotenv()

def test_advertising_mode():
    ip = os.getenv("DEFAULT_DEVICE_IP")
    user = os.getenv("DEFAULT_USERNAME")
    pwd = os.getenv("DEFAULT_PASSWORD")

    if not ip:
        print("Please set DEFAULT_DEVICE_IP in .env")
        return

    print(f"Connecting to {ip} as {user}...")
    client = HikvisionClient(ip, user, pwd)

    print("\nSetting Advertising Mode...")
    try:
        # Example options: mode="advertising", display_type="full", popup_preview=True
        # To revert to normal: mode="normal"
        response = client.set_advertising_mode(mode="advertising", display_type="full", popup_preview=True)
        print("Response:")
        print(json.dumps(response, indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_advertising_mode()
