import streamlit as st
from hikvision_client import HikvisionClient
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging to show up in Streamlit or console
logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Hikvision Rule Manager", page_icon="🔒")

st.title("Hikvision Access Rule Manager")

st.markdown("""
Use este formulário para criar regras de acesso (UserRightPlanTemplate) no equipamento facial.
A regra criada terá permissão **"Acesso Sempre"** por padrão.
""")

# Sidebar for connection details
st.sidebar.header("Conexão")
ip = st.sidebar.text_input("IP do Equipamento", value=os.getenv("DEFAULT_DEVICE_IP", "192.168.100.20"))
username = st.sidebar.text_input("Usuário", value=os.getenv("DEFAULT_USERNAME", "admin"))
password = st.sidebar.text_input("Senha", type="password", value=os.getenv("DEFAULT_PASSWORD"))

# Main form
st.header("Nova Regra de Acesso")

with st.form("rule_form"):
    col1, col2 = st.columns(2)
    
    with col1:
        id_regra = st.number_input("ID da Regra", min_value=1, max_value=255, value=2, step=1, help="ID único para o UserRightPlanTemplate")
    
    with col2:
        nome_regra = st.text_input("Nome da Regra", value="tkmain", help="Nome descritivo para a regra")
        
    submitted = st.form_submit_button("Criar Regra")

if submitted:
    if not ip or not username or not password:
        st.error("Por favor, preencha todos os dados de conexão na barra lateral.")
    elif not nome_regra:
        st.error("O nome da regra é obrigatório.")
    else:
        client = HikvisionClient(ip, username, password)
        try:
            with st.spinner(f"Conectando a {ip} e criando regra {id_regra}..."):
                # Call the insert_rule function
                result = client.insert_rule(id_regra, nome_regra)
                
            st.success(f"Regra '{nome_regra}' (ID: {id_regra}) criada com sucesso!")
            st.json(result)
            
        except Exception as e:
            st.error(f"Erro ao criar regra: {e}")
            logging.error(e)