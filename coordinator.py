import json
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from concurrent.futures import ThreadPoolExecutor
import time
import node
import urllib.error  # Add this at the top of the file!

# Ports of our 3 storage nodes
NODES = ["http://localhost:8001", "http://localhost:8002", "http://localhost:8003"]
W = 1
R = 1

# Thread pool for making concurrent HTTP calls to nodes
executor = ThreadPoolExecutor(max_workers=3)

def send_to_node(method, url, data=None):
    req = urllib.request.Request(url, method=method)
    if data:
        req.add_header('Content-Type', 'application/json')
        data_bytes = json.dumps(data).encode('utf-8')
    else:
        data_bytes = None

    try:
        with urllib.request.urlopen(req, data=data_bytes, timeout=1.0) as response:
            return response.status, response.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        # The node is online, but returned an error status (like 404)
        return e.code, e.read().decode('utf-8')
    except Exception as e:
        # The node is truly offline/timed out
        return None, str(e)

class CoordinatorHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        success_count = 0
        if self.path == "/sessions":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            body = json.loads(post_data.decode('utf-8'))
            body['data']['_timestamp'] = time.time()  # Add timestamp for conflict resolution
            
            # TODO: Replicate the session to all 3 nodes.
            # 1. We want to call `send_to_node` for each node in parallel.
            #    Example: executor.submit(send_to_node, "POST", f"{node}/sessions", body)
            # 2. For now, wait for all calls to finish.
            # 3. Return a success message back to the client.
            futures = [executor.submit(send_to_node, "POST", f"{node}/sessions", body) for node in NODES]
            for future in futures:
                status, response = future.result()
                if status == 200:
                    success_count += 1
            if success_count >= W:
                self.send_response(200, "Success")
                self.send_header('content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"Success":"True"}).encode('utf-8'))
            else:
                self.send_response(503, "Service Unavailable")
                self.send_header('content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"Success":"False"}).encode('utf-8'))   
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        response_count = 0
        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == "/sessions":
            # Extract token from query params
            params = urllib.parse.parse_qs(parsed_url.query)
            token = params.get("token", [None])[0]
            
            futures = [executor.submit(send_to_node, "GET", f"{node}/sessions?token={token}") for node in NODES]
            node_responses = [] # list of (node_url, status, response)
            latest_session_data = None
            latest_timestamp = 0
            for i,future in enumerate(futures):
                node_url = NODES[i]
                status, response = future.result()
                node_responses.append((node_url, status, response))
                if status is not None:
                    response_count += 1
                    if status == 200:
                        response_json = json.loads(response)
                        response_timestamp = response_json["data"]["_timestamp"]
                        if response_timestamp > latest_timestamp:
                            latest_timestamp = response_timestamp
                            latest_session_data = response
            # verify Quorum
            if response_count >= R:
                if latest_session_data is not None:
                    self.send_response(200, "Success")
                    self.send_header('content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(latest_session_data.encode('utf-8'))

                    # repair any nodes that have stale data
                    latest_session_json = json.loads(latest_session_data)
                    # Print what the coordinator saw from each node
                    print(f"DEBUG: node_responses = {node_responses}")
                    for node_url, status, response in node_responses:
                        if status is not None:  # Only repair nodes that are currently online
                            is_stale = False
                            if status == 404:
                                is_stale = True  # Node is missing the session completely
                            elif status == 200:
                                r_json = json.loads(response)
                                r_timestamp = r_json["data"]["_timestamp"]
                                if r_timestamp < latest_timestamp:
                                    is_stale = True
                            
                            if is_stale:    
                                # send the latest session data to this node
                                print(f"DEBUG: Node {node_url} is stale! Sending repair...")
                                future_repair = executor.submit(send_to_node, "POST", f"{node_url}/sessions", json.loads(latest_session_data))

                                # Let's define a helper to print the result when it finishes
                                def check_repair(f):
                                    try:
                                        status, resp = f.result()
                                        print(f"[REPAIR LOG] Tried to repair Node {node_url}. Status: {status}, Response: {resp}")
                                    except Exception as e:
                                        print(f"[REPAIR ERROR] Failed to repair Node {node_url}: {e}")
                                        
                                future_repair.add_done_callback(check_repair)

                else:
                    self.send_response(404, "Not Found")
                    self.send_header('content-type', 'application/json')
                    self.end_headers()
            else:
                self.send_response(503, "Service Unavailable")
                self.send_header('content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"Success":"False"}).encode('utf-8'))
        else:
            self.send_response(404, "Not Found")
            self.end_headers()

    def do_DELETE(self):

        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == "/sessions":
            # Extract token from query params
            params = urllib.parse.parse_qs(parsed_url.query)
            token = params.get("token", [None])[0]
            if token is not None:
                # TODO: Implement DELETE
                # Send a DELETE request to all 3 nodes in parallel.
                futures = [executor.submit(send_to_node, "DELETE", f"{node}/sessions?token={token}") for node in NODES]
                for future in futures:
                    future.result()
                self.send_response(200, "Success")
                self.send_header('content-type', 'application/json')  
                self.end_headers()
                self.wfile.write(json.dumps({"Success": "True"}).encode('utf-8'))
            else:
                self.send_response(404, "Not Found")
                self.send_header('content-type', 'application/json')
                self.end_headers()

        else:
            self.send_response(404, "Not Found")
            self.send_header('content-type', 'application/json')
            self.end_headers()

def run(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, CoordinatorHandler)
    print(f"Coordinator running on port {port}...")
    httpd.serve_forever()

if __name__ == '__main__':
    run()
