import streamlit as st
import pandas as pd
from hikvision_client import HikvisionClient
from datetime import datetime, timedelta, time
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Relatório de Acessos Hikvision", page_icon="📋", layout="wide")

st.title("📋 Relatório de Eventos de Acesso")

# Sidebar Configuration
st.sidebar.header("Configurações")

# Date Range
today = datetime.now().date()
yesterday = today - timedelta(days=1)
start_date = st.sidebar.date_input("Data Inicial", today)
end_date = st.sidebar.date_input("Data Final", today)

start_time_input = st.sidebar.time_input("Hora Inicial", time(0, 0))
end_time_input = st.sidebar.time_input("Hora Final", time(23, 59, 59))

# Credentials
st.sidebar.subheader("Credenciais")
default_user = os.getenv("DEFAULT_USERNAME", "admin")
# Handle None password
default_pass_env = os.getenv("DEFAULT_PASSWORD")
default_pass_val = default_pass_env if default_pass_env is not None else ""

username = st.sidebar.text_input("Usuário", value=default_user)
password = st.sidebar.text_input("Senha", value=default_pass_val, type="password")

# IPs
st.sidebar.subheader("Dispositivos")
default_ips = os.getenv("DEFAULT_DEVICE_IP", "192.168.100.20")
ips_input = st.sidebar.text_area("Lista de IPs (um por linha)", value=default_ips, height=150)

# Filters
st.sidebar.subheader("Filtros Opcionais")
filter_name = st.sidebar.text_input("Nome")
filter_employee_id = st.sidebar.text_input("Matrícula (ID)")
filter_card = st.sidebar.text_input("Cartão")

if st.button("Gerar Relatório", type="primary"):
    if not ips_input or not username or not password:
        st.error("Preencha IPs e Credenciais.")
        st.stop()
    
    # Process ISO times
    # Hikvision expects: YYYY-MM-DDTHH:mm:ss+TZ
    # We will assume local time or similar. The prompt example used +08:00.
    # We might need to handle timezone correctly. For now, let's format simply.
    # Note: Hikvision usually requires a timezone offset in the string.
    # Let's try to infer system timezone or default to a fixed one if needed.
    # For now, let's format as "YYYY-MM-DDTHH:mm:ss" and maybe add +00:00 or local offset if needed.
    # Prompt example: "2024-05-01T08:00:00+08:00"
    
    # Construct datetime objects
    dt_start = datetime.combine(start_date, start_time_input)
    dt_end = datetime.combine(end_date, end_time_input)
    
    # Simple ISO format. Python isoformat() might be enough if device accepts it.
    # Ideally should add timezone info. 
    # Let's append -03:00 (Brazil) as default since user likely in Brazil (Docs path)
    # Or just use "YYYY-MM-DDTHH:mm:ss" if device accepts local time.
    iso_start = dt_start.strftime("%Y-%m-%dT%H:%M:%S") + "-03:00"
    iso_end = dt_end.strftime("%Y-%m-%dT%H:%M:%S") + "-03:00"
    
    ip_list = [ip.strip() for ip in ips_input.split('\n') if ip.strip()]
    
    all_records = []
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    total_ips = len(ip_list)
    
    for i, ip in enumerate(ip_list):
        status_text.text(f"Processando {ip} ({i+1}/{total_ips})...")
        try:
            client = HikvisionClient(ip, username, password)
            events = client.get_event_access(
                start_time=iso_start,
                end_time=iso_end,
                name=filter_name if filter_name else None,
                employee_no=filter_employee_id if filter_employee_id else None,
                card_no=filter_card if filter_card else None
            )
            
            # Enrich data with IP
            for event in events:
                event['DeviceIP'] = ip
                all_records.append(event)
                
        except Exception as e:
            st.error(f"Erro em {ip}: {e}")
            
        progress_bar.progress((i + 1) / total_ips)
        
    status_text.text("Concluído!")
    
    if all_records:
        df = pd.DataFrame(all_records)
        
        # Reorder columns to show important stuff first
        # Common fields: time, name, employeeNoString, cardNo, minor, major, etc.
        # Check available columns
        cols = df.columns.tolist()
        priority_cols = ['time', 'name', 'employeeNoString', 'cardNo', 'DeviceIP', 'minor', 'major']
        
        # Filter existing priority cols
        final_cols = [c for c in priority_cols if c in cols] + [c for c in cols if c not in priority_cols]
        
        df = df[final_cols]
        
        st.success(f"Foram encontrados {len(df)} registros.")
        st.dataframe(df, use_container_width=True)
        
        # CSV Download
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            "Baixar CSV",
            csv,
            "relatorio_hikvision.csv",
            "text/csv",
            key='download-csv'
        )
    else:
        st.warning("Nenhum registro encontrado no período.")

