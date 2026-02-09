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
    
    # Data Table
    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Nome")),
            ft.DataColumn(ft.Text("IP")),
            ft.DataColumn(ft.Text("Status")),
            ft.DataColumn(ft.Text("Firmware")),
            ft.DataColumn(ft.Text("Usuários")),
        ],
        rows=[],
        border=ft.Border.all(1, ft.Colors.GREY_800),
        vertical_lines=ft.Border.all(1, ft.Colors.GREY_800),
        horizontal_lines=ft.Border.all(1, ft.Colors.GREY_800),
        width=float("inf"), # Expand to max width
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

    def run_update_process(devices, default_user, default_pwd):
        results = []
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(process_ip, d, default_user, default_pwd) for d in devices]
            for future in futures:
                try:
                    res = future.result()
                    if res:
                        results.append(res)
                except Exception as e:
                    print(f"Error processing future: {e}")
        
        table.rows.clear()
        
        for res in results:
            status_color = ft.Colors.GREEN if res["status"] == "Online" else ft.Colors.RED
            fw_text = res["firmware"] if res["status"] == "Online" else "-"
            users_text = str(res["users"]) if res["status"] == "Online" else "-"
            
            table.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(res["name"])),
                    ft.DataCell(ft.Text(res["ip"])),
                    ft.DataCell(ft.Text(res["status"], color=status_color, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(fw_text)),
                    ft.DataCell(ft.Text(users_text)),
                ])
            )
        page.update()

    def on_update_click(e):
        user = txt_user.value
        pwd = txt_pass.value
        if not user or not pwd:
            page.snack_bar = ft.SnackBar(ft.Text("Preencha as credenciais padrão."))
            page.snack_bar.open = True
            page.update()
            return

        devices = []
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
            run_update_process(devices, user, pwd)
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
                
                if valid:
                    if sw_database.value:
                        try:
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
                     # For background updates, we don't show the full blocking progress on main button
                     # But we can show the spinner
                     # And we must be careful with threads spawning threads if not careful
                     # run_update_process spawns threads, which is fine.
                     
                     # We need to run run_update_process in THIS thread? No, it blocks.
                     # But realtime_loop IS a thread. So we can call run_update_process directly.
                     
                     # Visual feedback
                     progress.visible = True
                     page.update()
                     
                     run_update_process(devices, user, pwd)
                     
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
        ft.Text("Resultados", size=20, weight=ft.FontWeight.BOLD),
        ft.Container(
            content=ft.Column([table], scroll=ft.ScrollMode.AUTO),
            expand=True,
            border=ft.Border.all(1, ft.Colors.GREY_900),
            border_radius=5,
        )
    )

if __name__ == "__main__":
    ft.run(main)
