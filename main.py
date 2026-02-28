import flet as ft
from hikvision_client import HikvisionClient
from concurrent.futures import ThreadPoolExecutor
import time
import threading
from database import Database
import os
from dotenv import load_dotenv

load_dotenv()

def main(page: ft.Page):
    page.title = "Hikvision Manager"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 20
    page.window_width = 1000
    page.window_height = 800

    # UI Elements
    txt_ips = ft.TextField(
        label="Lista de IPs (um por linha)",
        multiline=True,
        min_lines=5,
        max_lines=10,
        expand=True,
        hint_text="192.168.1.100\n192.168.1.101"
    )
    txt_user = ft.TextField(label="Usuário", value=os.getenv("DEFAULT_USERNAME", "admin"))
    txt_pass = ft.TextField(label="Senha", value=os.getenv("DEFAULT_PASSWORD", ""), password=True, can_reveal_password=True)
    
    btn_update = ft.Button(content=ft.Text("Atualizar"), icon=ft.Icons.REFRESH)
    sw_realtime = ft.Switch(label="RealTime (10s)")
    sw_database = ft.Switch(label="Usar Banco de Dados", value=False)
    
    # UI Elements related to Stats
    txt_online = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN)
    txt_offline = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.RED)
    txt_high_load = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE)

    stats_row = ft.Row(
        controls=[
            ft.Row([ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.GREEN), ft.Text("Online: "), txt_online]),
            ft.VerticalDivider(width=10),
            ft.Row([ft.Icon(ft.Icons.ERROR, color=ft.Colors.RED), ft.Text("Offline: "), txt_offline]),
            ft.VerticalDivider(width=10),
            ft.Row([ft.Icon(ft.Icons.WARNING, color=ft.Colors.ORANGE), ft.Text("High Load (>90%): "), txt_high_load]),
        ],
        alignment=ft.MainAxisAlignment.CENTER
    )

    # State for sorting results
    current_results = []
    
    def populate_table():
        table.rows.clear()
        
        # Sort logic
        if current_results:
            # Column indices: 0=Name, 1=IP, 2=Status, 3=Firmware, 4=Users
            key = "name"
            if table.sort_column_index == 1: key = "ip"
            elif table.sort_column_index == 2: key = "status"
            elif table.sort_column_index == 3: key = "firmware"
            elif table.sort_column_index == 4: key = "users" # We might need to sort by int value
            
            def sort_key(x):
                val = x.get(key, "")
                if key == "users":
                     # Handle user count sorting safely
                     try:
                         # Provide a secondary sort? 
                         # x["users"] is usually an int from client or "Err" string
                         if isinstance(val, int): return val
                         if str(val).isdigit(): return int(val)
                         return -1 # push errors to bottom/top
                     except:
                         return -1
                return str(val).lower()

            current_results.sort(key=sort_key, reverse=not table.sort_ascending)

        for res in current_results:
            is_online = res["status"] == "Online"
            status_color = ft.Colors.ORANGE if is_online else ft.Colors.RED # User changed Green to Orange
            fw_text = res["firmware"] if is_online else "-"
            
            users_text = "-"
            users_cell_color = None
            
            # Recalculate display logic for each row (it was inside run_update_process before)
            # We need reference_max. It's passed to run_update_process but not stored globally?
            # We should probably store totals in current_results or a global.
            # actually run_update_process calculates reference_max dynamically.
            # To fix this properly, let's store the *processed* display values OR
            # store the raw data and reference_max in a higher scope.
            # Let's attach reference_max to the 'res' dict for simplicity 
            # OR just assume run_update_process already calculated it? 
            # Wait, populate_table is creating rows. We need the "High Load" logic here.
            
            if is_online:
                current_users = int(res["users"]) if str(res["users"]).isdigit() else 0
                max_users = int(res.get("max_users", 0)) # Fallback if not using DB or DB is 0
                reference_max = res.get("reference_max", 0) # We will inject this
                
                users_text = f"{current_users}"
                if reference_max > 0:
                     percentage = (current_users / reference_max) * 100
                     if percentage >= 90:
                         users_text += f" ({percentage:.1f}%)"
                         status_color = ft.Colors.GREEN # User request: High load = Green status
                         users_cell_color = ft.Colors.ORANGE

            table.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(res["name"])),
                    ft.DataCell(ft.Text(res["ip"])),
                    ft.DataCell(ft.Text(res["status"], color=status_color, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(fw_text)),
                    ft.DataCell(ft.Text(users_text, color=users_cell_color)),
                ])
            )
        page.update()

    def on_sort(e: ft.DataColumnSortEvent):
        table.sort_ascending = e.ascending
        table.sort_column_index = e.column_index
        populate_table()

    # Data Table
    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Nome"), on_sort=on_sort),
            ft.DataColumn(ft.Text("IP"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Status"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Firmware"), on_sort=on_sort),
            ft.DataColumn(ft.Text("Usuários"), on_sort=on_sort, numeric=True),
        ],
        rows=[],
        border=ft.Border.all(1, ft.Colors.GREY_800),
        vertical_lines=ft.Border.all(1, ft.Colors.GREY_800),
        horizontal_lines=ft.Border.all(1, ft.Colors.GREY_800),
        width=float("inf"), # Expand to max width
        sort_column_index=0,
        sort_ascending=True,
    )
    
    # Progress Ring
    progress = ft.ProgressRing(visible=False)

    def process_ip(device_data, default_user, default_pwd):
        ip = device_data.get("ip", "").strip()
        if not ip:
            return None
        
        # ALWAYS use default credentials (from UI inputs), ignoring DB
        user = default_user
        pwd = default_pwd
        
        name = device_data.get("name", "-")

        client = HikvisionClient(ip, user, pwd)
        info = client.get_device_info()
        return {"ip": ip, "name": name, **info}

    def run_update_process(devices, default_user, default_pwd, total_db_users=0):
        results = []
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(process_ip, d, default_user, default_pwd) for d in devices]
            for future in futures:
                try:
                    res = future.result()
                    if res:
                        # Inject the reference max for sorting/display usage later
                        res["reference_max"] = total_db_users 
                        results.append(res)
                except Exception as e:
                    print(f"Error processing future: {e}")
        
        # Store in global state
        current_results.clear()
        current_results.extend(results)
        
        # Calculate stats for the stats row (Logic copied from before but simplified)
        online_count = 0
        offline_count = 0
        high_load_count = 0

        for res in results:
            if res["status"] == "Online":
                online_count += 1
                current = int(res["users"]) if str(res["users"]).isdigit() else 0
                ref = res["reference_max"]
                if ref > 0 and (current / ref) >= 0.9:
                    high_load_count += 1
            else:
                offline_count += 1
        
        txt_online.value = str(online_count)
        txt_offline.value = str(offline_count)
        txt_high_load.value = str(high_load_count)
        
        populate_table()

    def on_update_click(e):
        user = txt_user.value
        pwd = txt_pass.value
        if not user or not pwd:
            page.snack_bar = ft.SnackBar(ft.Text("Preencha as credenciais padrão."))
            page.snack_bar.open = True
            page.update()
            return 

        devices = []
        total_users = 0
        
        try:
            # Try connecting to DB to get total users regardless of switch
            # Or should we only do it if valid connection?
            # It's better to try.
            db = Database()
            total_users = db.get_total_entityidentifier()
        except:
             # Ignore if DB is unreachable, total_users remains 0
             pass

        if sw_database.value:
            try:
                db = Database()
                devices = db.get_devices()
                if not devices:
                     page.snack_bar = ft.SnackBar(ft.Text("Nenhum dispositivo encontrado no banco."))
                     page.snack_bar.open = True
                     page.update()
                     return
            except Exception as ex:
                page.snack_bar = ft.SnackBar(ft.Text(f"Erro ao conectar no banco: {ex}"))
                page.snack_bar.open = True
                page.update()
                return
        else:
            ips_text = txt_ips.value
            if not ips_text:
                 page.snack_bar = ft.SnackBar(ft.Text("Adicione IPs."))
                 page.snack_bar.open = True
                 page.update()
                 return
            
            lines = [line.strip() for line in ips_text.split("\n") if line.strip()]
            for ip in lines:
                # Manual entry devices have no name or specific creds
                devices.append({"ip": ip, "name": "-", "username": None, "password": None})

        btn_update.disabled = True
        progress.visible = True
        page.update()

        def task():
            run_update_process(devices, user, pwd, total_users)
            btn_update.disabled = False
            progress.visible = False
            page.update()

        threading.Thread(target=task, daemon=True).start()

    def realtime_loop():
        while True:
            if sw_realtime.value:
                devices = []
                user = txt_user.value
                pwd = txt_pass.value
                
                valid = True
                if not user or not pwd: valid = False
                
                total_users = 0
                # Try getting DB count
                try:
                    db = Database()
                    total_users = db.get_total_entityidentifier()
                except:
                    pass
                
                if valid:
                    if sw_database.value:
                        try:
                            # Re-instantiate db or reuse
                            db = Database()
                            devices = db.get_devices()
                        except:
                            valid = False
                    else:
                        ips_text = txt_ips.value
                        if ips_text:
                            lines = [line.strip() for line in ips_text.split("\n") if line.strip()]
                            for ip in lines:
                                devices.append({"ip": ip, "name": "-", "username": None, "password": None})
                        else:
                            valid = False 
                
                if valid and devices:
                     progress.visible = True
                     page.update()
                     
                     run_update_process(devices, user, pwd, total_users)
                     
                     progress.visible = False
                     page.update()
            
            for _ in range(10):
                if not sw_realtime.value: break
                time.sleep(1)
            
            if not sw_realtime.value:
                time.sleep(1)

    threading.Thread(target=realtime_loop, daemon=True).start()

    btn_update.on_click = on_update_click

    page_monitor = ft.Row([
            ft.Column([
                ft.Text("Credenciais Padrão", size=16, weight=ft.FontWeight.BOLD),
                txt_user, 
                txt_pass, 
            ], width=250),
            ft.VerticalDivider(width=1),
            ft.Column([
                ft.Text("Endereços IP", size=16, weight=ft.FontWeight.BOLD),
                txt_ips
            ], expand=True),
            ft.VerticalDivider(width=1),
            ft.Column([
                ft.Text("Ações", size=16, weight=ft.FontWeight.BOLD),
                sw_database,
                sw_realtime,
                ft.Container(height=10),
                btn_update,
                progress
            ], width=250),
        ], alignment=ft.MainAxisAlignment.START, vertical_alignment=ft.CrossAxisAlignment.START, height=200
    )

    # Layout
    page.add(
        page_monitor,
        ft.Divider(),
        stats_row,
        ft.Divider(),
        ft.Text("Resultados", size=20, weight=ft.FontWeight.BOLD),
        ft.Container(
            content=ft.Column([table], scroll=ft.ScrollMode.AUTO),
            expand=True,
            border=ft.Border.all(1, ft.Colors.GREY_900),
            border_radius=5,
        )
    )

    page.auto_scroll = True

if __name__ == "__main__":
    ft.run(main)
