import PyInstaller.__main__
import os
import sys

def build_exe():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    args = [
        os.path.join(script_dir, "main.py"),
        "--name=CherryPickTool",
        "--onefile",
        "--windowed",
        "--clean",
        f"--add-data={os.path.join(script_dir, 'styles')};styles",
        f"--icon={os.path.join(script_dir, 'icon.ico')}" if os.path.exists(os.path.join(script_dir, 'icon.ico')) else None,
        "--distpath=" + os.path.join(script_dir, "dist"),
        "--workpath=" + os.path.join(script_dir, "build"),
    ]
    
    args = [arg for arg in args if arg is not None]
    
    print("Building CherryPickTool.exe...")
    print(f"Arguments: {args}")
    
    PyInstaller.__main__.run(args)
    
    print("\nBuild completed!")
    print(f"Output: {os.path.join(script_dir, 'dist', 'CherryPickTool.exe')}")

if __name__ == "__main__":
    build_exe()
