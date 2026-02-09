import pandas as pd
from requests.auth import HTTPDigestAuth
import xml.etree.ElementTree as ET
import logging
import requests
import os
from dotenv import load_dotenv

load_dotenv()

class HikvisionClient:
    def __init__(self, ip, username, password):
        self.ip = ip
        self.username = username
        self.password = password
        self.base_url = f"http://{ip}"
        self.timeout = 5  # Seconds

    def _get_request(self, endpoint, data=None, json_data=None):
        url = f"{self.base_url}{endpoint}"
        try:
            if json_data:
                response = requests.post(url, auth=HTTPDigestAuth(self.username, self.password), json=json_data, timeout=self.timeout)
            elif data:
                response = requests.post(url, auth=HTTPDigestAuth(self.username, self.password), data=data, timeout=self.timeout)
            else:
                response = requests.get(url, auth=HTTPDigestAuth(self.username, self.password), timeout=self.timeout)
            
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise Exception("Timeout")
        except requests.exceptions.ConnectionError:
            raise Exception("Offline")
        except requests.exceptions.HTTPError as e:
             raise Exception(f"HTTP Error: {e.response.status_code}")
        except Exception as e:
            raise Exception(str(e))

    def _put_request(self, endpoint, data=None, json_data=None):
        url = f"{self.base_url}{endpoint}"
        try:
            if json_data:
                response = requests.put(url, auth=HTTPDigestAuth(self.username, self.password), json=json_data, timeout=self.timeout)
            elif data:
                response = requests.put(url, auth=HTTPDigestAuth(self.username, self.password), data=data, timeout=self.timeout)
            else:
                response = requests.put(url, auth=HTTPDigestAuth(self.username, self.password), timeout=self.timeout)
            
            response.raise_for_status()
            return response
        except requests.exceptions.Timeout:
            raise Exception("Timeout")
        except requests.exceptions.ConnectionError:
            raise Exception("Offline")
        except requests.exceptions.HTTPError as e:
             raise Exception(f"HTTP Error: {e.response.status_code}")
        except Exception as e:
            raise Exception(str(e))

    def get_firmware_version(self):
        try:
            response = self._get_request("/ISAPI/System/deviceInfo")
            # Parse XML logic
            # Remove namespaces to make parsing easier
            content = response.text
            import re
            content = re.sub(r' xmlns="[^"]+"', '', content, count=1)
            content = re.sub(r' xmlns:[a-zA-Z0-9]+="[^"]+"', '', content)
            
            try:
                root = ET.fromstring(content)
                for child in root:
                    # check tag ending with firmwareVersion in case namespace prefix remains
                    if child.tag.endswith('firmwareVersion'):
                         return child.text
                # If not found in direct children, try finding by tag logic
                el = root.find(".//firmwareVersion")
                if el is not None: return el.text
                
                # Manual search if XML parsing is truly broken for some reason
                if "<firmwareVersion>" in content:
                    start = content.find("<firmwareVersion>") + len("<firmwareVersion>")
                    end = content.find("</firmwareVersion>")
                    return content[start:end]
            except Exception as parse_err:
                 logging.error(f"XML Parse error: {parse_err}")
            
            return "Unknown"
        except Exception as e:
            logging.error(f"Error getting firmware for {self.ip}: {e}")
            raise e

    def get_user_count(self):
        try:
            # Using JSON for Search if available
            payload = {
                "UserInfoSearchCond": {
                    "searchID": "1",
                    "maxResults": 1,
                    "searchResultPosition": 0
                }
            }
            response = self._get_request("/ISAPI/AccessControl/UserInfo/Search?format=json", json_data=payload)
            data = response.json()
            # Depending on structure, usually data['UserInfoSearch']['totalMatches']
            return data.get('UserInfoSearch', {}).get('totalMatches', 0)
        except Exception as e:
             # Fallback to XML if JSON fails or endpoint differs? 
             # But prompt asked for DS-K1T673DX-BR which typically supports modern JSON ISAPI.
             logging.error(f"Error getting user count for {self.ip}: {e}")
             return "Err"

    def get_face_count(self):
        try:
            # Try FaceDataRecord search
            payload = {
                "faceLibType": "blackFD",  # Often 'blackFD' or just searching generic
                "FDID": "1", # Sometimes required
                "FPID": ""
            }
            # The search endpoint for faces often varies. 
            # Let's try the common /ISAPI/Intelligent/FDLib/FaceDataRecord?format=json with POST
            # But specific payload is needed. 
            # A more generic search might be better: /ISAPI/Intelligent/FDLib/Count?format=json ?? No.
            
            # Alternative: /ISAPI/AccessControl/Face/Search?format=json
            # Payload: {"FaceSearchCond": {"searchID": "1", "maxResults": 1}}
            
            payload_face = {
                "FaceSearchCond": {
                     "searchID": "1", 
                     "maxResults": 1,
                     "searchResultPosition": 0
                }
            }
            try:
                response = self._get_request("/ISAPI/AccessControl/Face/Search?format=json", json_data=payload_face)
                data = response.json()
                return data.get('FaceSearch', {}).get('totalMatches', 0)
            except:
                # If that fails, return None or try another method eventually
                pass
            
            return "N/A"

        except Exception as e:
            logging.error(f"Error getting face count for {self.ip}: {e}")
            return "Err"

    def get_device_info(self):
        result = {
            "firmware": "Unknown",
            "users": 0,
            "faces": 0,
            "status": "Online"
        }
        try:
            result["firmware"] = self.get_firmware_version()
            result["users"] = self.get_user_count()
            result["faces"] = self.get_face_count()
        except Exception as e:
            result["status"] = str(e) # e.g. "Offline", "Timeout"
        
        return result

    def get_access_groups(self, id:int = 1):
        """Lista todos os grupos de acesso via ISAPI e retorna uma lista de dicts."""

        data = self._get_request(f"/ISAPI/AccessControl/UserRightPlanTemplate/{id}")
        
        return data.json()

    def get_user_list(self, pagina:int = 1) -> dict:
        try:
            payload = {
                "UserInfoSearchCond": {
                    "searchID": '1',
                    "maxResults": 100,
                    "searchResultPosition": (pagina -1) * 100
                }
            }
            response = self._get_request("/ISAPI/AccessControl/UserInfo/Search?format=json", json_data=payload)
            data = response.json()
            return data
        except Exception as e:
            logging.error(f"Error getting user list for {self.ip}: {e}")
            return "Err"

    def get_user_by_id(self, id: int) -> dict:
        try:
            payload = {
                "UserInfoSearchCond": {
                    "searchID": "1",
                    "maxResults": 1,
                    "searchResultPosition": 0,
                    "EmployeeNoList": [
                        {
                            "employeeNo": str(id)
                        }
                    ]
                }
            }
            response = self._get_request(f"/ISAPI/AccessControl/UserInfo/Search?format=json", json_data=payload)
            data = response.json()
            return data
        except Exception as e:
            logging.error(f"Error getting user by name for {self.ip}: {e}")
            return "Err"

    def get_user_list_to_table(self, pagina:int = 1) -> dict:
        try:
            response = self.get_user_list(pagina)
            data = response

            tabela = pd.DataFrame(data['UserInfoSearch']['UserInfo'])

            tabela['RightPlan'] = tabela['RightPlan'].apply(lambda x: x[0]['planTemplateNo'])
            
            return tabela
        except Exception as e:
            logging.error(f"Error getting user list for {self.ip}: {e}")
            return "Err"

    def insert_rule(self, id_regra: int, nome_regra: str, id_week_plan: int = 1):
        """
        Insere uma regra de acesso (UserRightPlanTemplate).
        Padrão: Acesso Sempre (weekPlanNo = 1).
        """
        endpoint = f"/ISAPI/AccessControl/UserRightPlanTemplate/{id_regra}?format=json"
        
        payload = {
            "UserRightPlanTemplate": {
                "enable": True,
                "templateName": nome_regra,
                "weekPlanNo": id_week_plan,
                "holidayGroupNo": ""
            }
        }
        
        try:
            # PUT is typically used for creating/updating specific ID resources in ISAPI
            response = self._put_request(endpoint, json_data=payload)
            # Response handling logic can be refined if needed, usually returns status in JSON
            return response.json()
        except Exception as e:
            logging.error(f"Error inserting rule {id_regra} for {self.ip}: {e}")
            raise e

    def get_week_plans(self, id):
        plan_url = f"/ISAPI/AccessControl/UserRightWeekPlanCfg/{id}?format=json"
        resp = self._get_request(plan_url)
        return resp.json()

    def get_week_plans_list(self, _ = None):
        """
        Retorna uma lista de Planos Semanais (UserRightWeekPlanCfg).
        Processo: Checa capabilities para pegar o range de IDs e itera GET por ID.
        """
        plans = []
        try:
            # 1. Check Capabilities for range
            cap_url = "/ISAPI/AccessControl/UserRightWeekPlanCfg/capabilities?format=json"
            try:
                cap_resp = self._get_request(cap_url)
                cap_data = cap_resp.json()
                # Finding max planNo. Structure varies, but looking for UserRightWeekPlanCfg -> planNo -> @max
                # Example: {'UserRightWeekPlanCfg': {'planNo': {'@min': '1', '@max': '16'}}}
                max_plans = 16 # Default
                if 'UserRightWeekPlanCfg' in cap_data:
                    plan_no = cap_data['UserRightWeekPlanCfg'].get('planNo', {})
                    if '@max' in plan_no:
                        max_plans = int(plan_no['@max'])
            except Exception as e:
                logging.warning(f"Could not get WeekPlan capabilities, defaulting to 16: {e}")
                max_plans = 16

            # 2. Iterate
            for i in range(1, max_plans + 1):
                try:
                    plan_url = f"/ISAPI/AccessControl/UserRightWeekPlanCfg/{i}?format=json"
                    resp = self._get_request(plan_url)
                    data = resp.json()
                    
                    # Check if enabled/valid
                    # Structure: {'UserRightWeekPlanCfg': {'enable': True, 'weekPlanNo': 1, ...}}
                    if 'UserRightWeekPlanCfg' in data:
                        plan_info = data['UserRightWeekPlanCfg']
                        # Some devices might return plan even if empty/disabled, so we can filter or just add all.
                        # User documentation suggests checking 'enable'.
                        if plan_info.get('enable'):
                             plans.append(plan_info)
                except Exception as iter_err:
                    # If an ID doesn't exist or error, just continue or log
                    # logging.debug(f"Plan {i} not found or error: {iter_err}")
                    continue
            
            return plans

        except Exception as e:
            logging.error(f"Error getting week plans for {self.ip}: {e}")
            return "Err"

    def insert_week_plan(self, id_plan: int, week_config: list = None):
        """
        Insere/Configura um Plano Semanal (UserRightWeekPlanCfg).
        :param id_plan: ID do plano (ex: 1).
        :param week_config: Lista de dicts com a configuração dos dias. Se None, cria padrão 24hs todos os dias.
        """
        endpoint = f"/ISAPI/AccessControl/UserRightWeekPlanCfg/{id_plan}?format=json"

        if week_config is None:
            # Default configuration: Full Access 00:00-23:59:59
            week_config = []
            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            for day in days:
                week_config.append({
                    "week": day,
                    "id": 1,
                    "enable": True,
                    "TimeSegment": {
                        "beginTime": "00:00:00",
                        "endTime": "23:59:59"
                    }
                })

        payload = {
            "UserRightWeekPlanCfg": {
                "enable": True,
                "WeekPlanCfg": week_config
            }
        }

        try:
            response = self._put_request(endpoint, json_data=payload)
            return response.json()
        except Exception as e:
            logging.error(f"Error inserting week plan {id_plan} for {self.ip}: {e}")
            raise e


