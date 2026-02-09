Set objShell = CreateObject("Wscript.Shell")
' Altere ".venv\Scripts\activate" para o caminho correto do seu ambiente virtual
' O comando "&&" garante que o Streamlit só rode se a ativação funcionar
command = "cmd /c ""C:\Thinkim\MyHikTool\.venv\Scripts\activate && streamlit run form.py --server.port 8502 --server.headless true"""
objShell.Run command, 0, False
