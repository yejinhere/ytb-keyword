# Streamlit Cloud entry point — src/khunter/ui/app.py를 그대로 실행.
# Streamlit Cloud는 루트의 streamlit_app.py를 기본 진입점으로 인식.
import runpy
from pathlib import Path

app_file = Path(__file__).parent / "src" / "khunter" / "ui" / "app.py"
runpy.run_path(str(app_file), run_name="__main__")
