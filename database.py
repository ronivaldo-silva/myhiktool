import pyodbc
import logging
import os
from dotenv import load_dotenv

load_dotenv()

class Database:
    def __init__(self):
        self.server = os.getenv('DB_SERVER', '10.66.176.14')
        self.database = os.getenv('DB_NAME', 'Falcon')
        self.username = os.getenv('DB_USER', 'sa')
        self.password = os.getenv('DB_PASSWORD', 'S0l1d3fs')
        self.connection_string = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={self.server};DATABASE={self.database};UID={self.username};PWD={self.password}'

    def get_devices(self):
        devices = []
        try:
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            # Select relevant columns. Assuming 'Name' is the description.
            query = "SELECT Name, IP, Username, Password FROM hardware WHERE IP IS NOT NULL AND IP <> '' AND HardwareType = 7 ORDER BY IP"
            cursor.execute(query)
            
            for row in cursor.fetchall():
                devices.append({
                    "name": row.Name,
                    "ip": row.IP,
                    "username": row.Username,
                    "password": row.Password
                })
            
            conn.close()
        except Exception as e:
            logging.error(f"Database error: {e}")
            raise e
            
        return devices

    def get_total_entityidentifier(self):
        try:
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            cursor.execute("SELECT count(*) FROM dbo.entityidentifier")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception as e:
            logging.error(f"Database error getting user count: {e}")
            return 0
