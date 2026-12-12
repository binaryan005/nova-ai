"""Local Nova Institute Marketing Automation dashboard entry point."""
import subprocess, sys

def run_pipeline():
    """Compatibility entry point: launch the local-first Streamlit app."""
    subprocess.run([sys.executable,"-m","streamlit","run","app.py"],check=True)

if __name__ == "__main__": run_pipeline()
