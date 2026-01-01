"""
Simple HTTP server for dashboard
Serves static files with CORS enabled
"""
from http.server import HTTPServer, SimpleHTTPRequestHandler
import os
from pathlib import Path

class CORSRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler with CORS headers"""
    
    def end_headers(self):
        """Add CORS headers to all responses"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests for CORS preflight"""
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[Dashboard] {self.address_string()} - {format % args}")

def main():
    """Run dashboard server"""
    # Change to dashboard directory
    dashboard_dir = Path(__file__).parent
    os.chdir(dashboard_dir)
    
    port = 8080
    server_address = ('', port)
    
    print("=" * 60)
    print("ITMS Dashboard Server")
    print("=" * 60)
    print(f"\nServing at: http://localhost:{port}")
    print(f"Directory: {dashboard_dir}")
    print("\nOpen in browser: http://localhost:8080")
    print("\nPress Ctrl+C to stop\n")
    print("=" * 60)
    
    try:
        httpd = HTTPServer(server_address, CORSRequestHandler)
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        httpd.shutdown()
        print("Server stopped")

if __name__ == "__main__":
    main()
