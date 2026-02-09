import os
import sys

# Add current directory to path
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

print("Checking environment variables...")
print(f"DEFAULT_USERNAME: {os.getenv('DEFAULT_USERNAME')}")
print(f"DEFAULT_PASSWORD: {'*' * len(os.getenv('DEFAULT_PASSWORD', '')) if os.getenv('DEFAULT_PASSWORD') else 'Not Set'}")
print(f"DEFAULT_DEVICE_IP: {os.getenv('DEFAULT_DEVICE_IP')}")
print(f"DB_SERVER: {os.getenv('DB_SERVER')}")

print("\nChecking database module...")
try:
    from database import Database
    db = Database()
    print(f"Database Server: {db.server}")
    print(f"Database Name: {db.database}")
    print(f"Database User: {db.username}")
    print("Database module initialized successfully.")
except Exception as e:
    print(f"Error initializing Database: {e}")

print("\nChecking hikvision_client module...")
try:
    from hikvision_client import HikvisionClient
    client = HikvisionClient(os.getenv('DEFAULT_DEVICE_IP'), os.getenv('DEFAULT_USERNAME'), os.getenv('DEFAULT_PASSWORD'))
    print(f"Client IP: {client.ip}")
    print(f"Client Username: {client.username}")
    print("HikvisionClient module initialized successfully.")
except Exception as e:
    print(f"Error initializing HikvisionClient: {e}")

print("\nVerification complete.")
