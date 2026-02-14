import os
import sys
import subprocess
import shutil

def setup_environment():
    print("🚀 Initializing WhatsApp Bulk Sender PRO Setup...")

    # 1. Create Directories
    dirs = [
        "templates",
        "static/css",
        "static/js",
        "uploads",
        "media",
        "logs",
        "whatsapp_session"
    ]
    
    print("\n📂 Creating necessary directories...")
    for d in dirs:
        try:
            os.makedirs(d, exist_ok=True)
            print(f"   ✅ Created: {d}")
        except Exception as e:
            print(f"   ❌ Error creating {d}: {e}")

    # 2. Install Dependencies
    print("\n📦 Installing Python dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("   ✅ Dependencies installed successfully!")
    except subprocess.CalledProcessError:
        print("   ❌ Failed to install dependencies. Please run 'pip install -r requirements.txt' manually.")

    # 3. Create Launch Scripts
    print("\n📝 Creating launch scripts...")
    
    # Windows Batch File
    with open("run.bat", "w") as f:
        f.write('@echo off\n')
        f.write('echo Starting WhatsApp Bulk Sender PRO...\n')
        f.write('echo Please wait while the application loads...\n')
        f.write(f'"{sys.executable}" app.py\n')
        f.write('pause\n')
    print("   ✅ Created run.bat")

    print("\n🎉 Setup Complete!")
    print("👉 To start the application, double-click 'run.bat' or run 'python app.py'")

if __name__ == "__main__":
    setup_environment()
