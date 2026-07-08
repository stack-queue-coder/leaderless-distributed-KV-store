import json
import urllib.request

# The test payload for Node C
node_url = "http://localhost:8003"
payload = {
    "token": "Heal2",
    "data": {
        "username": "arya",
        "_timestamp": 1783459576.854829
    }
}

req = urllib.request.Request(f"{node_url}/sessions", method="POST")
req.add_header('Content-Type', 'application/json')
data_bytes = json.dumps(payload).encode('utf-8')

try:
    print(f"Sending POST to {node_url}/sessions...")
    with urllib.request.urlopen(req, data=data_bytes, timeout=1.0) as response:
        print(f"Status Code: {response.status}")
        print(f"Response Body: {response.read().decode('utf-8')}")
except Exception as e:
    import traceback
    print("Failed with exception:")
    traceback.print_exc()
