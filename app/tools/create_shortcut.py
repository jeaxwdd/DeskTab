import os
import sys

def create_shortcut():
    try:
        import win32com.client
    except ImportError:
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "pywin32"], check=True)
        import win32com.client

    target_bat = sys.argv[1] if len(sys.argv) > 1 else ""
    working_dir = sys.argv[2] if len(sys.argv) > 2 else ""
    icon_path = sys.argv[3] if len(sys.argv) > 3 else ""

    shell = win32com.client.Dispatch("WScript.Shell")
    desktop = shell.SpecialFolders("Desktop")
    shortcut_path = os.path.join(desktop, "DeskTab.lnk")

    shortcut = shell.CreateShortcut(shortcut_path)
    shortcut.TargetPath = os.path.abspath(target_bat)
    shortcut.WorkingDirectory = os.path.abspath(working_dir)
    if icon_path and os.path.exists(icon_path):
        shortcut.IconLocation = f"{os.path.abspath(icon_path)},0"
    shortcut.Description = "DeskTab - Turn Your PC Screen into a Mobile Tablet (by jeaxwdd)"
    shortcut.Save()
    print(f"[+] Desktop shortcut successfully created: {shortcut_path}")
    print(f"[+] Icon assigned: {icon_path}")

if __name__ == "__main__":
    create_shortcut()
