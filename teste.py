import streamlit as st
import hikvision_client

facial_ip = st.text_input('IP', '192.168.100.23')

facial1 = hikvision_client.HikvisionClient(facial_ip, "admin", "@ThinKim2020")

user_count = facial1.get_user_count()

st.write(f'Total de usuários: {user_count}')

user_id = st.text_input('User ID')
if st.button('Buscar'):
    st.write(facial1.get_user_by_id(user_id))


selecao = st.selectbox('Selecione uma opção', ['grupos', 'usuarios', 'weekplans'])
id = st.number_input('Id', min_value=1, max_value=255, value=1, step=1, format="%d")


dados = {
    'grupos': facial1.get_access_groups,
    'usuarios': facial1.get_user_list_to_table,
    'weekplans': facial1.get_week_plans
}
resultado = dados[selecao](id)

st.write(resultado)