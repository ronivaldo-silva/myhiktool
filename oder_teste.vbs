Set objShell = CreateObject("Wscript.Shell")
' Altere ".venv\Scripts\activate" para o caminho correto do seu ambiente virtual
' O comando "&&" garante que o Streamlit só rode se a ativação funcionar
command = "cmd /c ""C:\Thinkim\MyHikTool\.venv\Scripts\activate && streamlit run teste.py --server.port 8500 --server.headless true"""
objShell.Run command, 0, False
