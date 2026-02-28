import streamlit as st
from database import Database
from hikvision_client import HikvisionClient
import logging

# Configure logging to show up in Streamlit or console
logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Hikvision Rule Manager", page_icon="🔒")

st.title("Hikvision Access Rule Manager")

try:
    db = Database()
    devices = db.get_devices()
    banco_conectado = True
    st.success("Banco de dados conectado")
except Exception as e:
    st.error(f"Erro ao conectar ao banco de dados: {e}")
    banco_conectado = False

USER = 'admin'
PASS = '@ThinKim2020'

id_week_plan = st.number_input("ID para Plano Semana Free", min_value=1, max_value=30, value=1)

report = {
    'success': 0,
    'error': 0,
    'devices_error': []
}


if banco_conectado:
    if st.button("Criar regras"):
        len_devices = len(devices)
        for device in devices:
            try:
                client = HikvisionClient(device['ip'], USER, PASS)
                st.info(f"Conectado ao equipamento {device['ip']}")
                progress_bar = st.progress(0)
            except Exception as e:
                st.error(f"Erro ao conectar ao equipamento {device['ip']}: {e}")
                report['error'] += 1
                report['devices_error'].append(device['ip'])
                continue
        
            for rule_id in range(1, 31, 1):
                atual = rule_id
                total = 30

                progress_bar.progress(atual/total)
                try:
                    client.insert_week_plan(id_week_plan)
                    client.insert_rule(rule_id, "tkmain", id_week_plan)
                    report['success'] += 1
                except Exception as e:
                    st.error(f"Erro ao conectar ao equipamento {device['ip']}: {e}")
            
            st.write(report)

    if st.button("Ativar modo advertising (Propaganda)"):
        progress_bar = st.progress(0, text="Iniciando...")
        mensage = st.error
        total = len(devices)
        for atual, device in enumerate(devices):
            try:
                client = HikvisionClient(device['ip'], USER, PASS)
                progress_bar.progress((atual+1)/total, text=f"Conectado ao equipamento {device['ip']}")
                client.set_advertising_mode(mode="advertising", display_type="full", popup_preview=True)
                report['success'] += 1
                mensage(f"Equipamento {device['ip']} ativado")
            except Exception as e:
                report['error'] += 1
                report['devices_error'].append(device['ip'])
                mensage(f"Erro ao conectar ao equipamento {device['ip']}: {e}")
                continue
            
        st.write(report)
