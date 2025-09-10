"""
Web Server for Kochi Metro AI Decision Support System
Serves the static web interface and integrates with FastAPI backend
"""
import os
import logging
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
import threading
import time
from datetime import datetime

from config import api_config
from api_server import app
import uvicorn

logger = logging.getLogger(__name__)

class KochiMetroHTTPRequestHandler(SimpleHTTPRequestHandler):
    """Custom HTTP request handler for serving the web interface"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory='static', **kwargs)
    
    def do_GET(self):
        """Handle GET requests"""
        try:
            # Parse the URL
            parsed_url = urlparse(self.path)
            path = parsed_url.path
            
            # Serve static files
            if path == '/' or path == '/index.html':
                self.serve_index()
            elif path.endswith(('.html', '.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg')):
                self.serve_static_file(path)
            else:
                # For API routes, proxy to FastAPI
                self.proxy_to_fastapi()
                
        except Exception as e:
            logger.error(f"Error handling GET request: {e}")
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def do_POST(self):
        """Handle POST requests - proxy to FastAPI"""
        try:
            self.proxy_to_fastapi()
        except Exception as e:
            logger.error(f"Error handling POST request: {e}")
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def serve_index(self):
        """Serve the main index.html file"""
        try:
            index_path = os.path.join('static', 'index.html')
            if os.path.exists(index_path):
                with open(index_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Inject configuration into the HTML
                config_script = f"""
                <script>
                    window.KOCHI_METRO_CONFIG = {{
                        apiBaseUrl: 'http://localhost:{api_config.PORT}/api/v1',
                        systemName: 'Kochi Metro AI Decision Support System',
                        version: '1.0.0',
                        timestamp: '{datetime.now().isoformat()}'
                    }};
                </script>
                """
                
                # Insert config before closing head tag
                content = content.replace('</head>', f'{config_script}</head>')
                
                self.send_response(200)
                self.send_header('Content-type', 'text/html; charset=utf-8')
                self.send_header('Content-length', str(len(content.encode('utf-8'))))
                # Add cache control headers to prevent caching
                self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                self.send_header('Pragma', 'no-cache')
                self.send_header('Expires', '0')
                self.end_headers()
                self.wfile.write(content.encode('utf-8'))
            else:
                self.send_error(404, "Index file not found")
                
        except Exception as e:
            logger.error(f"Error serving index: {e}")
            self.send_error(500, f"Error serving index: {str(e)}")
    
    def serve_static_file(self, path):
        """Serve static files with cache control headers"""
        try:
            # Remove leading slash from path
            file_path = path.lstrip('/')
            full_path = os.path.join('static', file_path)
            
            if os.path.exists(full_path):
                with open(full_path, 'rb') as f:
                    content = f.read()
                
                # Determine content type
                content_type = 'text/plain'
                if path.endswith('.html'):
                    content_type = 'text/html; charset=utf-8'
                elif path.endswith('.css'):
                    content_type = 'text/css; charset=utf-8'
                elif path.endswith('.js'):
                    content_type = 'application/javascript; charset=utf-8'
                elif path.endswith(('.png', '.jpg', '.jpeg', '.gif')):
                    content_type = 'image/' + path.split('.')[-1]
                elif path.endswith('.svg'):
                    content_type = 'image/svg+xml'
                elif path.endswith('.ico'):
                    content_type = 'image/x-icon'
                
                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.send_header('Content-length', str(len(content)))
                # Add cache control headers to prevent caching for JS/CSS
                if path.endswith(('.js', '.css')):
                    self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
                    self.send_header('Pragma', 'no-cache')
                    self.send_header('Expires', '0')
                self.end_headers()
                self.wfile.write(content)
            else:
                self.send_error(404, f"File not found: {path}")
                
        except Exception as e:
            logger.error(f"Error serving static file {path}: {e}")
            self.send_error(500, f"Error serving file: {str(e)}")
    
    def proxy_to_fastapi(self):
        """Proxy requests to FastAPI backend"""
        try:
            # For now, we'll serve a simple message
            # In a production setup, you'd use a proper reverse proxy like nginx
            # or integrate FastAPI directly into this server
            
            response_data = {
                "message": "API requests should be made directly to the FastAPI server",
                "api_url": f"http://localhost:{api_config.PORT}/api/v1",
                "docs_url": f"http://localhost:{api_config.PORT}/docs",
                "timestamp": datetime.now().isoformat()
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
            self.end_headers()
            
            response_json = json.dumps(response_data, indent=2)
            self.wfile.write(response_json.encode('utf-8'))
            
        except Exception as e:
            logger.error(f"Error proxying to FastAPI: {e}")
            self.send_error(500, f"Proxy error: {str(e)}")
    
    def log_message(self, format, *args):
        """Override to use our logger"""
        logger.info(f"{self.address_string()} - {format % args}")

class KochiMetroWebServer:
    """Main web server class"""
    
    def __init__(self, port=3000):
        self.port = port
        self.server = None
        self.server_thread = None
        self.running = False
    
    def start(self):
        """Start the web server"""
        try:
            logger.info(f"Starting Kochi Metro web server on port {self.port}")
            
            # Create server
            self.server = HTTPServer(('0.0.0.0', self.port), KochiMetroHTTPRequestHandler)
            
            # Start server in a separate thread
            self.server_thread = threading.Thread(target=self._run_server, daemon=True)
            self.server_thread.start()
            
            self.running = True
            logger.info(f"Web server started successfully on http://localhost:{self.port}")
            
        except Exception as e:
            logger.error(f"Error starting web server: {e}")
            raise
    
    def _run_server(self):
        """Run the HTTP server"""
        try:
            self.server.serve_forever()
        except Exception as e:
            logger.error(f"Error in web server: {e}")
    
    def stop(self):
        """Stop the web server"""
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            
            self.running = False
            logger.info("Web server stopped")
            
        except Exception as e:
            logger.error(f"Error stopping web server: {e}")

def start_fastapi_server():
    """Start the FastAPI server in a separate thread"""
    try:
        logger.info("Starting FastAPI server...")
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=api_config.PORT,
            log_level="info",
            access_log=False
        )
    except Exception as e:
        logger.error(f"Error starting FastAPI server: {e}")

def main():
    """Main entry point"""
    try:
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        logger.info("Starting Kochi Metro AI Web Server")
        
        # Start FastAPI server in background
        fastapi_thread = threading.Thread(target=start_fastapi_server, daemon=True)
        fastapi_thread.start()
        
        # Give FastAPI server time to start
        time.sleep(2)
        
        # Start web server
        web_server = KochiMetroWebServer(port=3000)
        web_server.start()
        
        logger.info("=" * 60)
        logger.info("Kochi Metro AI Decision Support System")
        logger.info("=" * 60)
        logger.info(f"Web Interface: http://localhost:3000")
        logger.info(f"API Server: http://localhost:{api_config.PORT}")
        logger.info(f"API Documentation: http://localhost:{api_config.PORT}/docs")
        logger.info("=" * 60)
        logger.info("Press Ctrl+C to stop the servers")
        
        # Keep main thread alive
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
            web_server.stop()
            
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise

if __name__ == "__main__":
    main()
