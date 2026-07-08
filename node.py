import sys
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler

# In-memory storage dictionary
# Format: { token: data }
SESSION_STORE = {}

class StorageNodeHandler(BaseHTTPRequestHandler):
    
    def do_GET(self):
        # 1. Parse the URL query parameters
        parsed_url = urllib.parse.urlparse(self.path)
        
        # Check if the endpoint is /sessions
        if parsed_url.path == "/sessions":
            # Extract query parameters
            params = urllib.parse.parse_qs(parsed_url.query)
            token = params.get("token", [None])[0]
            
            # TODO: Implement reading from SESSION_STORE
            # - If token exists, return 200 OK with JSON data
            # - If token doesn't exist, return 404 Not Found
            if token and token in SESSION_STORE:
                data = SESSION_STORE[token]

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()

                #send the json data
                response = json.dumps({"token": token, "data":data})
                self.wfile.write(response.encode('utf-8'))
            else:
                self.send_response(404)
                self.send_header('Content-type', 'applicaton/json')
                self.end_headers()
                response = json.dumps({'error':"session not found"})
                self.wfile.write(response.encode('utf-8'))

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/sessions":
            # Read the incoming JSON body
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            body = json.loads(post_data.decode('utf-8'))
            
            token = body.get("token")
            data = body.get("data")
            
            # TODO: Store the token and data in SESSION_STORE
            # - Return 200 or 201 Success
            SESSION_STORE[token] = data
            self.send_response(200, "Success")
            self.send_header('content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"success":"True"}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == "/sessions":
            params = urllib.parse.parse_qs(parsed_url.query)
            token = params.get("token", [None])[0]
            
            # TODO: Delete token from SESSION_STORE if it exists
            # - Return 200 OK or 204 No Content
            if token in SESSION_STORE:
                del SESSION_STORE[token]
                self.send_response(200, "Success")
                self.send_header('content-type', 'application/json')
                self.end_headers()

                self.wfile.write(json.dumps({"success":"True"}).encode('utf-8'))


            else:
                self.send_response(204, "No Content")
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

def run(port):
    server_address = ('', port)
    httpd = HTTPServer(server_address, StorageNodeHandler)
    print(f"Storage Node running on port {port}...")
    httpd.serve_forever()

if __name__ == '__main__':
    # Accept port from command line arguments (default to 8001)
    port = 8001
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    run(port)