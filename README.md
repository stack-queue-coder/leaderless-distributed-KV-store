# Distributed Session Store (Dynamo-Style)

A lightweight, leaderless distributed key-value store optimized for high-availability session management. This project was built step-by-step to study and implement foundational distributed systems concepts, including quorum consensus, Last-Write-Wins (LWW) conflict resolution, and lazy self-healing (Read Repair).

## 🛠️ Architecture

```
                  ┌─────────────────┐
                  │   curl / Client │
                  └────────┬────────┘
                           │ HTTP Request
                  ┌────────▼────────┐
                  │  Coordinator    │ (coordinator.py: Port 8000)
                  └─┬──────┬──────┬─┘
         ┌──────────┘      │      └──────────┐
         │ HTTP            │ HTTP            │ HTTP
┌────────▼────────┐┌───────▼────────┐┌───────▼────────┐
│     Node A      ││     Node B      ││     Node C      │
│   (Port 8001)   ││   (Port 8002)   ││   (Port 8003)   │
└─────────────────┘└────────────────┘└────────────────┘
```

The system consists of two primary components:
1. **`node.py`**: A stateless storage node exposing a basic HTTP JSON API (`POST`, `GET`, `DELETE`) with an in-memory key-value store.
2. **`coordinator.py`**: The cluster coordinator managing parallel request replication via thread-pools, failure detection, quorum evaluations, conflict resolution, and background repairs.

---

## 🎓 Concepts Implemented

* **Leaderless Replication ($N, W, R$)**: Replicating keys to $N=3$ nodes, enforcing write consensus threshold $W$, and read threshold $R$ to maintain consistent states.
* **Last-Write-Wins (LWW) Conflict Resolution**: Attaching microsecond physical timestamps to version payloads and resolving diverging replica states on reads by selecting the newest write.
* **Lazy Healing via Read Repair**: Detecting stale (out-of-date) or empty replicas during a read operation and triggering asynchronous background updates to synchronize them.
* **CAP Theorem Tradeoffs**: Demonstrating the transition between a strongly consistent **CP** system ($W=2, R=2$) and a highly available **AP** system ($W=1, R=1$) under simulated network partitions.

---

## 🚀 Getting Started

### 1. Run the Database Nodes
Start 3 independent database instances on ports `8001`, `8002`, and `8003`:
```bash
python node.py 8001
python node.py 8002
python node.py 8003
```

### 2. Run the Coordinator
Start the coordinator proxy on port `8000`:
```bash
python coordinator.py
```

### 3. Write a Session
```bash
# Windows / Git Bash
curl -X POST http://localhost:8000/sessions -H "Content-Type: application/json" -d '{"token": "auth_token_123", "data": {"username": "ayush"}}'
```

### 4. Read a Session
```bash
curl -i "http://localhost:8000/sessions?token=auth_token_123"
```

### 5. Delete a Session
```bash
curl -X DELETE "http://localhost:8000/sessions?token=auth_token_123"
```
