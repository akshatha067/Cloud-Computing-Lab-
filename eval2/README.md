<div align="center">

# Evaluation 2 — DaemonSet Deployment Across Cluster Nodes (Problem 17)
### Kubernetes Lab · 5-Node `kind` Cluster · `nodeSelector` · Taints & Tolerations · Live Web Dashboard

**Course:** Cloud Computing Laboratory  
**Cluster:** 5-Node `kind` Cluster (`1 control-plane` + `4 workers`, Kubernetes `v1.37.0`)  
**Tools:** `kubectl` · `kind` (`v0.33.0`) · Docker Desktop · Python HTTP Live Visualizer

![Nodes](https://img.shields.io/badge/Cluster-1%20Control%20Plane%20%2B%204%20Workers-2563eb)
![Kubernetes](https://img.shields.io/badge/Kubernetes-v1.37.0-326ce5)
![DaemonSet](https://img.shields.io/badge/DaemonSet-nginx--daemon%20(4%2F4%20Ready)-16a34a)
![Scheduling](https://img.shields.io/badge/Scheduling-nodeSelector%20%26%20Tolerations-ea580c)

</div>

---

## Table of Contents

1. [Project Objective](#1-project-objective)
2. [Why DaemonSets Are Used](#2-why-daemonsets-are-used)
3. [Cluster Topology](#3-cluster-topology)
4. [Repository Structure](#4-repository-structure)
5. [Manifests Overview](#5-manifests-overview)
6. [Step-by-Step Deployment & Verification](#6-step-by-step-deployment--verification)
7. [Experiments & Observations](#7-experiments--observations)
8. [Interactive Dashboards](#8-interactive-dashboards)
9. [Viva Questions & Answers](#9-viva-questions--answers)
10. [Command Reference & Cleanup](#10-command-reference--cleanup)

---

## 1. Project Objective

Deploy a node-level agent (represented in this lab by an **NGINX** container) as a Kubernetes **DaemonSet** (`nginx-daemon`). The goals are to:

- Maintain **one Pod on every eligible cluster node**.
- Observe how the DaemonSet controller behaves when nodes/pods change.
- Demonstrate how **`nodeSelector`** restricts DaemonSet Pod placement to labeled nodes.
- Demonstrate how **taints and tolerations** control scheduling on restricted nodes.

> **Core Idea:** A DaemonSet maintains one Pod on every **eligible** node (determined by labels, taints, tolerations, affinity, and readiness).

---

## 2. Why DaemonSets Are Used

Unlike a `Deployment` (which manages a fixed number of replicas), a `DaemonSet` ensures node-level coverage across the cluster:

| Feature | DaemonSet | Deployment |
| :--- | :--- | :--- |
| **Replica Target** | 1 Pod per eligible node (scales automatically with cluster size) | Fixed integer (`replicas: N`) |
| **Use Cases** | Log collectors (Fluentd), node monitoring (Prometheus Node Exporter), CNI networking, storage daemons | Web servers, APIs, stateless/stateful microservices |
| **Node Join / Leave** | Automatically schedules a Pod on new eligible nodes; removes Pods when nodes leave | Keeps total replica count unchanged across remaining nodes |

---

## 3. Cluster Topology

The lab runs on a **5-node `kind` cluster** (`1 control-plane` + `4 worker` nodes) on Kubernetes `v1.37.0`:

```text
                            +-----------------------------+
                            |     KUBERNETES CLUSTER      |
                            |         (kind-kind)         |
                            +--------------+--------------+
                                           |
       +-------------------+---------------+---------------+-------------------+
       |                   |               |               |                   |
       v                   v               v               v                   v
+--------------+    +-------------+ +-------------+ +-------------+     +-------------+
|control-plane |    | kind-worker | |kind-worker2 | |kind-worker3 |     |kind-worker4 |
|  172.20.0.6  |    | 172.20.0.3  | | 172.20.0.2  | | 172.20.0.4  |     | 172.20.0.5  |
|Taint:        |    | Eligible    | | Eligible    | | Eligible    |     | Eligible    |
| NoSchedule   |    | [nginx pod] | | [nginx pod] | | [nginx pod] |     | [nginx pod] |
+--------------+    +-------------+ +-------------+ +-------------+     +-------------+
```

Because `kind-control-plane` carries the default control-plane `NoSchedule` taint, the base DaemonSet schedules **4 Pods**—one on each worker node.

---

## 4. Repository Structure

```text
eval2/
├── README.md                        # Project overview, experiments, and reproduction guide
├── PROJECT_DOCUMENTATION.md         # Full lab report, viva prep, and evaluation script
├── daemonset.yaml                   # Base NGINX DaemonSet manifest
├── daemonset-nodeselector.yaml      # Experiment C: DaemonSet with nodeSelector
├── daemonset-toleration.yaml        # Experiment D: DaemonSet with tolerations
├── kind-config.yaml                 # 5-node kind cluster config (1 control-plane, 4 workers)
├── dashboard.py                     # Live web dashboard server (http://localhost:8080)
├── dashboard-admin.yaml             # ServiceAccount & ClusterRoleBinding for K8s Dashboard
├── OPEN_VISUAL_DASHBOARD.bat        # Windows launcher for the custom Live Visual Dashboard
└── OPEN_OFFICIAL_K8S_DASHBOARD.bat  # Windows launcher for the official Kubernetes Dashboard
```

---

## 5. Manifests Overview

### `daemonset.yaml` (Base DaemonSet)

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: nginx-daemon
spec:
  selector:
    matchLabels:
      app: nginx
  template:
    metadata:
      labels:
        app: nginx
    spec:
      containers:
        - name: nginx
          image: nginx:latest
          ports:
            - containerPort: 80
```

| Field | Purpose |
| :--- | :--- |
| `apiVersion: apps/v1` | Uses the Kubernetes `apps/v1` API group |
| `kind: DaemonSet` | Declares a DaemonSet workload controller |
| `metadata.name` | Names the DaemonSet `nginx-daemon` |
| `selector.matchLabels` | Selects Pods managed by this DaemonSet (`app: nginx`) |
| `template.metadata.labels` | Assigns matching `app: nginx` label to created Pods |
| `containers[].image` | Container image (`nginx:latest`) |

---

## 6. Step-by-Step Deployment & Verification

### 1. Create the 5-Node Cluster (if not already running)

```powershell
kind create cluster --name kind --config kind-config.yaml
kubectl cluster-info --context kind-kind
kubectl get nodes -o wide
```

**Observed Output:**
```text
NAME                 STATUS   ROLES           AGE   VERSION   INTERNAL-IP   OS-IMAGE
kind-control-plane   Ready    control-plane   52s   v1.37.0   172.20.0.6    Debian GNU/Linux 13 (trixie)
kind-worker          Ready    <none>          32s   v1.37.0   172.20.0.3    Debian GNU/Linux 13 (trixie)
kind-worker2         Ready    <none>          32s   v1.37.0   172.20.0.2    Debian GNU/Linux 13 (trixie)
kind-worker3         Ready    <none>          32s   v1.37.0   172.20.0.4    Debian GNU/Linux 13 (trixie)
kind-worker4         Ready    <none>          32s   v1.37.0   172.20.0.5    Debian GNU/Linux 13 (trixie)
```

### 2. Deploy the DaemonSet

```powershell
kubectl apply -f daemonset.yaml
kubectl get daemonsets
kubectl get pods -o wide
```

**Observed Output:**
```text
NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
nginx-daemon   4         4         4       4            4           <none>          72s

NAME                 READY   STATUS    RESTARTS   AGE   IP           NODE
nginx-daemon-422m4   1/1     Running   0          72s   10.244.5.2   kind-worker4
nginx-daemon-ckdqf   1/1     Running   0          72s   10.244.3.2   kind-worker
nginx-daemon-hxbvz   1/1     Running   0          72s   10.244.1.2   kind-worker2
nginx-daemon-l82n8   1/1     Running   0          72s   10.244.4.2   kind-worker3
```

### 3. Inspect DaemonSet, Pod Details & Logs

```powershell
kubectl describe daemonset nginx-daemon
kubectl describe pod <POD_NAME>
kubectl logs <POD_NAME>
```

---

## 7. Experiments & Observations

### Experiment A — One Pod per Eligible Node
- **Check:** Compare `Ready` worker nodes (`4`) against `kubectl get daemonsets` (`DESIRED: 4`, `READY: 4`).
- **Observation:** Exactly one `nginx-daemon` Pod runs on each of the 4 eligible worker nodes.

### Experiment B — Node Addition & Removal
- **Node Added:** When a new worker node joins and reaches `Ready`, the DaemonSet controller automatically schedules a new Pod onto it.
- **Node Removed / Drained:** When a node is drained or removed, its associated DaemonSet Pod is removed while remaining nodes continue running their Pods.
- **Pod Deleted:** Deleting a DaemonSet Pod manually triggers immediate replacement by the controller.

### Experiment C — Restrict Placement with `nodeSelector`

Label only `kind-worker` and `kind-worker2`, then apply `daemonset-nodeselector.yaml`:

```powershell
kubectl label nodes kind-worker workload=daemon-demo
kubectl label nodes kind-worker2 workload=daemon-demo
kubectl apply -f daemonset-nodeselector.yaml
kubectl get daemonsets
kubectl get pods -o wide
```

**Observed Output:**
```text
NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR
nginx-daemon   2         2         2       2            2           workload=daemon-demo
```
- **Observation:** `DESIRED` drops from **4 to 2**—Pods run only on `kind-worker` and `kind-worker2`; `kind-worker3` and `kind-worker4` become ineligible.

Cleanup label:
```powershell
kubectl label nodes kind-worker workload-
kubectl label nodes kind-worker2 workload-
kubectl apply -f daemonset.yaml
```

### Experiment D — Taints and Tolerations

Apply a `NoSchedule` taint to a worker node (`lab=restricted:NoSchedule`), then apply `daemonset-toleration.yaml` which includes:

```yaml
tolerations:
  - key: "lab"
    operator: "Equal"
    value: "restricted"
    effect: "NoSchedule"
```

```powershell
kubectl taint nodes kind-worker3 lab=restricted:NoSchedule
kubectl taint nodes kind-worker4 lab=restricted:NoSchedule
kubectl apply -f daemonset-toleration.yaml
kubectl get pods -o wide
```

- **Observation:** With the matching toleration, the DaemonSet Pod is allowed to schedule onto the tainted nodes (`toleration` permits scheduling; it does not force placement).

Cleanup taint:
```powershell
kubectl taint nodes kind-worker3 lab:NoSchedule-
kubectl taint nodes kind-worker4 lab:NoSchedule-
kubectl apply -f daemonset.yaml
```

---

## 8. Interactive Dashboards

### 1. Custom Live Visual Dashboard (`http://localhost:8080`)
Provides live 2-second auto-syncing cards for all 5 cluster nodes, Pod status/IPs, DaemonSet metrics, and 1-click buttons to trigger **Base State**, **Experiment C (`nodeSelector`)**, **Experiment D (Taints & Tolerations)**, and **Reset**:

```powershell
python dashboard.py
```
Or double-click `OPEN_VISUAL_DASHBOARD.bat`.

### 2. Official Kubernetes Web Dashboard
1. Deploy the official dashboard and admin RBAC:
   ```powershell
   kubectl apply -f https://raw.githubusercontent.com/kubernetes/dashboard/v2.7.0/aio/deploy/recommended.yaml
   kubectl apply -f dashboard-admin.yaml
   ```
2. Generate an authentication token (save locally to `admin-token.txt`, ignored by Git):
   ```powershell
   kubectl -n kubernetes-dashboard create token admin-user > admin-token.txt
   ```
3. Start the proxy (or run `OPEN_OFFICIAL_K8S_DASHBOARD.bat`):
   ```powershell
   kubectl proxy
   ```
4. Open: `http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/` and sign in with the generated token.

---

## 9. Viva Questions & Answers

1. **What is a DaemonSet?**  
   A Kubernetes workload controller that ensures one copy of a Pod runs on every eligible node.
2. **Why is a DaemonSet used?**  
   To run node-level services such as log collectors, monitoring agents, CNI networking, and storage daemons.
3. **What happens when a new eligible node joins?**  
   The DaemonSet controller automatically schedules a Pod onto the new node.
4. **What happens when a node is removed?**  
   The Pod on that node is removed, and the DaemonSet continues maintaining Pods on the remaining eligible nodes.
5. **Difference between Deployment and DaemonSet?**  
   A Deployment maintains a fixed number of replicas; a DaemonSet aims for one Pod per eligible node.
6. **Can a DaemonSet run on selected nodes only?**  
   Yes, via `nodeSelector` or `nodeAffinity`.
7. **What is a taint vs. a toleration?**  
   A **taint** on a node repels Pods; a **toleration** on a Pod allows it to schedule onto nodes with a matching taint (without guaranteeing placement).
8. **Why use NGINX in this lab?**  
   It is a lightweight, easy-to-verify demonstration container representing a node-level workload.

---

## 10. Command Reference & Cleanup

```powershell
# Inspect cluster & DaemonSet
kubectl get nodes -o wide
kubectl get nodes --show-labels
kubectl get daemonsets
kubectl get pods -o wide
kubectl describe daemonset nginx-daemon

# Cleanup DaemonSet resources
kubectl delete -f daemonset.yaml
kubectl get daemonsets
kubectl get pods -o wide
```

---

For complete lab notes, evaluation speaking script, and full walkthroughs, see [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md).
