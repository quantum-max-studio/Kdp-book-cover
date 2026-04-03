import os
import subprocess
import sys

def build_app():
    print("="*60)
    print("🚀 Compiling KDP Automation Studio into a Windows EXE 🚀")
    print("="*60)
    print("\n[1/3] Ensuring build dependencies are installed...")
    
    # Check if pyinstaller and pywebview are installed, if not, install them
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller", "pywebview"])
    
    print("\n[2/3] Packing application files...")
    # The command to build the executable
    # --noconsole hides the black terminal window so it looks like a real app
    # --onefile packs everything into a single .exe
    # --add-data includes our HTML/CSS/JS frontend files
    
    separator = ";" if os.name == 'nt' else ":"
    
    cmd = [
        "pyinstaller",
        "--noconfirm",
        "--noconsole",
        "--onefile",
        f"--add-data=static{separator}static",
        "--name=KDP_Automation_Studio",
        "desktop_app.py"
    ]
    
    print(f"\nRunning command: {' '.join(cmd)}")
    subprocess.check_call(cmd)
    
    print("\n[3/3] Build Complete!")
    print(f"Your portable EXE is ready! You can find it inside the 'dist' folder:")
    print(f"--> {os.path.abspath('dist/KDP_Automation_Studio.exe')}")

if __name__ == "__main__":
    build_app()
