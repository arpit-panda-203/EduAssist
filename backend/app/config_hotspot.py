import socket
import platform
import subprocess

def get_local_ip():
    """Get laptop's IP address on current network"""
    try:
        
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception as e:
        print(f"Error detecting IP: {e}")
        return "127.0.0.1"

def print_config():
    """Print configuration information"""
    ip = get_local_ip()
    
    print("\n" + "="*60)
    print("📱 EDUASSIST - HOTSPOT CONFIGURATION")
    print("="*60)
    
    print(f"\n✅ Your Laptop IP: {ip}")
    
    if ip == "127.0.0.1":
        print("\n⚠️  WARNING: Not connected to hotspot!")
        print("   Please:")
        print("   1. Turn ON your phone hotspot")
        print("   2. Connect your laptop to the hotspot")
        print("   3. Run this script again")
    else:
        print("\n📱 PHONE ACCESS:")
        print(f"   Open browser on phone and go to:")
        print(f"   👉 http://{ip}:8000")
        
        print("\n💻 LAPTOP ACCESS:")
        print(f"   Open browser on laptop and go to:")
        print(f"   👉 http://localhost:8000")
        print(f"   👉 http://{ip}:8000  (also works)")
        
        print("\n🔧 TECHNICAL INFO:")
        print(f"   API Base: http://{ip}:8000")
        print(f"   WebSocket: ws://{ip}:8000")
    
    print("\n" + "="*60)
    print("📚 QUICK GUIDE:")
    print("="*60)
    print("1. Turn ON phone hotspot")
    print("2. Connect laptop to hotspot WiFi")
    print("3. Run: uvicorn main:app --host 0.0.0.0 --port 8000 --reload")
    print("4. Access from phone: http://{YOUR_IP}:8000")
    print("="*60 + "\n")
    
    return ip

if __name__ == "__main__":
    ip = print_config()