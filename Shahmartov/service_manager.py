#!/usr/bin/env python3
"""
Service Manager for TLS SOCKS5 Tunnel
Provides start/stop/status functionality
"""
import os
import sys
import time
import signal
import subprocess
import json
import socket
from pathlib import Path


class ServiceManager:
    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.server_pid_file = self.project_dir / "server.pid"
        self.client_pid_file = self.project_dir / "client.pid"
        self.server_config = self.project_dir / "config" / "server_config.json"
        self.client_config = self.project_dir / "config" / "client_config.json"
        
    def create_valid_certificates(self):
        """Create valid self-signed certificates using OpenSSL"""
        certs_dir = self.project_dir / "certs"
        certs_dir.mkdir(exist_ok=True)
        
        # Try to find OpenSSL
        openssl_cmd = None
        try:
            result = subprocess.run(["where", "openssl"], capture_output=True, text=True)
            if result.returncode == 0:
                openssl_cmd = result.stdout.strip().split('\n')[0]
        except:
            pass
        
        # Try Git for Windows OpenSSL
        if not openssl_cmd:
            git_openssl = r"C:\Program Files\Git\usr\bin\openssl.exe"
            if os.path.exists(git_openssl):
                openssl_cmd = git_openssl
        
        if not openssl_cmd:
            print("❌ OpenSSL not found. Please install Git for Windows or OpenSSL.")
            return False
        
        print(f"🔧 Using OpenSSL: {openssl_cmd}")
        
        try:
            # Generate CA private key
            subprocess.run([
                openssl_cmd, "genrsa", "-out", str(certs_dir / "ca.key"), "2048"
            ], check=True, cwd=self.project_dir)
            
            # Generate CA certificate
            subprocess.run([
                openssl_cmd, "req", "-x509", "-new", "-nodes", "-key", 
                str(certs_dir / "ca.key"), "-sha256", "-days", "3650", 
                "-subj", "/CN=Dev-CA", "-out", str(certs_dir / "ca.crt")
            ], check=True, cwd=self.project_dir)
            
            # Generate server private key
            subprocess.run([
                openssl_cmd, "genrsa", "-out", str(certs_dir / "server.key"), "2048"
            ], check=True, cwd=self.project_dir)
            
            # Generate server certificate request
            subprocess.run([
                openssl_cmd, "req", "-new", "-key", str(certs_dir / "server.key"),
                "-subj", "/CN=localhost", "-out", str(certs_dir / "server.csr")
            ], check=True, cwd=self.project_dir)
            
            # Create extensions file
            ext_content = """basicConstraints = CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names
[alt_names]
DNS.1 = localhost
IP.1 = 127.0.0.1"""
            
            with open(certs_dir / "server.ext", "w") as f:
                f.write(ext_content)
            
            # Generate server certificate
            subprocess.run([
                openssl_cmd, "x509", "-req", "-in", str(certs_dir / "server.csr"),
                "-CA", str(certs_dir / "ca.crt"), "-CAkey", str(certs_dir / "ca.key"),
                "-CAcreateserial", "-out", str(certs_dir / "server.crt"),
                "-days", "825", "-sha256", "-extfile", str(certs_dir / "server.ext")
            ], check=True, cwd=self.project_dir)
            
            print("✅ Certificates generated successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Certificate generation failed: {e}")
            return False
    
    def is_port_in_use(self, port):
        """Check if a port is in use"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return False
        except OSError:
            return True
    
    def get_pid(self, pid_file):
        """Get PID from file"""
        try:
            if pid_file.exists():
                with open(pid_file, 'r') as f:
                    return int(f.read().strip())
        except (ValueError, FileNotFoundError):
            pass
        return None
    
    def is_process_running(self, pid):
        """Check if process is running"""
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False
    
    def start_server(self):
        """Start the TLS server"""
        if self.is_port_in_use(8443):
            print("⚠️  Server port 8443 is already in use")
            return False
        
        # Check if server is already running
        server_pid = self.get_pid(self.server_pid_file)
        if server_pid and self.is_process_running(server_pid):
            print("⚠️  Server is already running (PID: {})".format(server_pid))
            return True
        
        print("🚀 Starting TLS server...")
        try:
            # Start server in background
            process = subprocess.Popen([
                sys.executable, "server.py", "--config", str(self.server_config)
            ], cwd=self.project_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # Save PID
            with open(self.server_pid_file, 'w') as f:
                f.write(str(process.pid))
            
            # Wait a moment and check if it started successfully
            time.sleep(2)
            if process.poll() is None:
                print("✅ Server started successfully (PID: {})".format(process.pid))
                return True
            else:
                stdout, stderr = process.communicate()
                print("❌ Server failed to start:")
                try:
                    print(stderr.decode('utf-8', errors='replace') if stderr else stdout.decode('utf-8', errors='replace'))
                except:
                    print("Error output contains invalid characters")
                return False
                
        except Exception as e:
            print(f"❌ Failed to start server: {e}")
            return False
    
    def start_client(self):
        """Start the SOCKS5 client"""
        if self.is_port_in_use(1081):
            print("⚠️  Client port 1081 is already in use")
            return False
        
        # Check if client is already running
        client_pid = self.get_pid(self.client_pid_file)
        if client_pid and self.is_process_running(client_pid):
            print("⚠️  Client is already running (PID: {})".format(client_pid))
            return True
        
        print("🚀 Starting SOCKS5 client...")
        try:
            # Start client in background
            process = subprocess.Popen([
                sys.executable, "client.py", "--config", str(self.client_config)
            ], cwd=self.project_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            # Save PID
            with open(self.client_pid_file, 'w') as f:
                f.write(str(process.pid))
            
            # Wait a moment and check if it started successfully
            time.sleep(2)
            if process.poll() is None:
                print("✅ Client started successfully (PID: {})".format(process.pid))
                return True
            else:
                stdout, stderr = process.communicate()
                print("❌ Client failed to start:")
                try:
                    print(stderr.decode('utf-8', errors='replace') if stderr else stdout.decode('utf-8', errors='replace'))
                except:
                    print("Error output contains invalid characters")
                return False
                
        except Exception as e:
            print(f"❌ Failed to start client: {e}")
            return False
    
    def stop_server(self):
        """Stop the TLS server"""
        server_pid = self.get_pid(self.server_pid_file)
        if not server_pid:
            print("⚠️  Server PID file not found")
            return False
        
        if not self.is_process_running(server_pid):
            print("⚠️  Server is not running")
            self.server_pid_file.unlink(missing_ok=True)
            return False
        
        try:
            os.kill(server_pid, signal.SIGTERM)
            time.sleep(1)
            
            if self.is_process_running(server_pid):
                os.kill(server_pid, signal.SIGKILL)
                time.sleep(1)
            
            if not self.is_process_running(server_pid):
                print("✅ Server stopped successfully")
                self.server_pid_file.unlink(missing_ok=True)
                return True
            else:
                print("❌ Failed to stop server")
                return False
                
        except Exception as e:
            print(f"❌ Error stopping server: {e}")
            return False
    
    def stop_client(self):
        """Stop the SOCKS5 client"""
        client_pid = self.get_pid(self.client_pid_file)
        if not client_pid:
            print("⚠️  Client PID file not found")
            return False
        
        if not self.is_process_running(client_pid):
            print("⚠️  Client is not running")
            self.client_pid_file.unlink(missing_ok=True)
            return False
        
        try:
            os.kill(client_pid, signal.SIGTERM)
            time.sleep(1)
            
            if self.is_process_running(client_pid):
                os.kill(client_pid, signal.SIGKILL)
                time.sleep(1)
            
            if not self.is_process_running(client_pid):
                print("✅ Client stopped successfully")
                self.client_pid_file.unlink(missing_ok=True)
                return True
            else:
                print("❌ Failed to stop client")
                return False
                
        except Exception as e:
            print(f"❌ Error stopping client: {e}")
            return False
    
    def status(self):
        """Show service status"""
        print("📊 Service Status:")
        print("=" * 50)
        
        # Check server
        server_pid = self.get_pid(self.server_pid_file)
        if server_pid and self.is_process_running(server_pid):
            print("🟢 Server: RUNNING (PID: {})".format(server_pid))
        else:
            print("🔴 Server: STOPPED")
        
        # Check client
        client_pid = self.get_pid(self.client_pid_file)
        if client_pid and self.is_process_running(client_pid):
            print("🟢 Client: RUNNING (PID: {})".format(client_pid))
        else:
            print("🔴 Client: STOPPED")
        
        # Check ports
        print("\n📡 Port Status:")
        print("Port 8443 (Server): {}".format("🟢 IN USE" if self.is_port_in_use(8443) else "🔴 FREE"))
        print("Port 1081 (Client): {}".format("🟢 IN USE" if self.is_port_in_use(1081) else "🔴 FREE"))
        
        # Check certificates
        print("\n🔐 Certificates:")
        cert_files = ["ca.crt", "server.crt", "server.key"]
        for cert_file in cert_files:
            cert_path = self.project_dir / "certs" / cert_file
            if cert_path.exists():
                print("✅ {}".format(cert_file))
            else:
                print("❌ {}".format(cert_file))
    
    def start(self):
        """Start both services"""
        print("🚀 Starting TLS SOCKS5 Tunnel Services...")
        print("=" * 50)
        
        # Ensure certificates exist
        if not (self.project_dir / "certs" / "server.crt").exists():
            print("🔧 Generating certificates...")
            if not self.create_valid_certificates():
                return False
        
        # Start server first
        if not self.start_server():
            return False
        
        # Start client
        if not self.start_client():
            self.stop_server()  # Cleanup if client fails
            return False
        
        print("\n✅ All services started successfully!")
        print("📡 SOCKS5 proxy available at: 127.0.0.1:1081")
        print("🔐 Server listening on: 0.0.0.0:8443")
        return True
    
    def stop(self):
        """Stop both services"""
        print("🛑 Stopping TLS SOCKS5 Tunnel Services...")
        print("=" * 50)
        
        client_stopped = self.stop_client()
        server_stopped = self.stop_server()
        
        if client_stopped and server_stopped:
            print("\n✅ All services stopped successfully!")
        else:
            print("\n⚠️  Some services may not have stopped properly")
        
        return client_stopped and server_stopped
    
    def restart(self):
        """Restart both services"""
        print("🔄 Restarting TLS SOCKS5 Tunnel Services...")
        print("=" * 50)
        
        self.stop()
        time.sleep(2)
        return self.start()


def main():
    if len(sys.argv) < 2:
        print("TLS SOCKS5 Tunnel Service Manager")
        print("=" * 40)
        print("Usage:")
        print("  python service_manager.py start    - Start services")
        print("  python service_manager.py stop     - Stop services")
        print("  python service_manager.py restart  - Restart services")
        print("  python service_manager.py status   - Show status")
        print("  python service_manager.py certs    - Generate certificates")
        return
    
    manager = ServiceManager()
    command = sys.argv[1].lower()
    
    if command == "start":
        manager.start()
    elif command == "stop":
        manager.stop()
    elif command == "restart":
        manager.restart()
    elif command == "status":
        manager.status()
    elif command == "certs":
        manager.create_valid_certificates()
    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: start, stop, restart, status, certs")


if __name__ == "__main__":
    main()
