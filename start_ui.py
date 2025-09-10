"""
Startup script for Kochi Metro AI Decision Support System
Launches both the API server and web interface
"""
import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    try:
        import fastapi
        import uvicorn
        import pandas
        import numpy
        print("✅ All required dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def check_static_files():
    """Check if static files exist"""
    static_files = ['static/index.html', 'static/styles.css', 'static/app.js']
    missing_files = []
    
    for file_path in static_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing static files: {', '.join(missing_files)}")
        return False
    
    print("✅ All static files are present")
    return True

def create_directories():
    """Create necessary directories"""
    directories = ['static', 'logs', 'backups', 'exports', 'data']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    print("✅ All directories created")

def start_system():
    """Start the complete system"""
    print("🚀 Starting Kochi Metro AI Decision Support System...")
    print("=" * 60)
    
    # Check prerequisites
    if not check_dependencies():
        return False
    
    if not check_static_files():
        return False
    
    create_directories()
    
    print("\n🌐 Starting web servers...")
    print("📊 API Server: http://localhost:8000")
    print("🎨 Web Interface: http://localhost:3000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("\n⏳ Please wait for servers to start...")
    
    try:
        # Start the web server (which includes the API server)
        subprocess.run([sys.executable, 'web_server.py'], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down servers...")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error starting servers: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    """Main entry point"""
    print("🚇 Kochi Metro AI Decision Support System")
    print("🎯 Interactive UI/UX Demo")
    print("=" * 60)
    
    # Check if we're in the right directory
    if not os.path.exists('config.py'):
        print("❌ Please run this script from the project root directory")
        print("   (The directory containing config.py)")
        return 1
    
    # Start the system
    success = start_system()
    
    if success:
        print("\n✅ System shutdown complete")
        return 0
    else:
        print("\n❌ System startup failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
