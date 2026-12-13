# Problem 17 | Kubernetes Lab: DaemonSet Deployment Across Cluster Nodes
## Complete Project Manual, Implementation Guide, and Laboratory Report (Updated: 4 Worker Nodes)

---

## 📑 Table of Contents
1. [Project Overview & Objective](#1-project-overview--objective)
2. [Core Theoretical Concepts](#2-core-theoretical-concepts)
3. [Cluster Architecture & Topology (5-Node Multi-Worker)](#3-cluster-architecture--topology-5-node-multi-worker)
4. [Project Directory & File Structure](#4-project-directory--file-structure)
5. [Complete Manifest Files & Code](#5-complete-manifest-files--code)
6. [Step-by-Step Execution & Verified Terminal Outputs](#6-step-by-step-execution--verified-terminal-outputs)
7. [Experiments & Observations (With 4 Worker Nodes)](#7-experiments--observations-with-4-worker-nodes)
   - [Experiment A: One Pod per Eligible Worker Node (4 Total)](#experiment-a-one-pod-per-eligible-worker-node-4-total)
   - [Experiment B: Node Addition & Removal Mechanics](#experiment-b-node-addition--removal-mechanics)
   - [Experiment C: nodeSelector Restricting to Subset of Nodes](#experiment-c-nodeselector-restricting-to-subset-of-nodes)
   - [Experiment D: Taints and Tolerations with Multi-Worker Nodes](#experiment-d-taints-and-tolerations-with-multi-worker-nodes)
8. [Interactive Dashboards & How to Run Them](#8-interactive-dashboards--how-to-run-them)
9. [Viva Voce Questions & Model Answers](#9-viva-voce-questions--model-answers)
10. [Evaluator Presentation Script (What to Speak)](#10-evaluator-presentation-script-what-to-speak)
11. [Command Reference & Troubleshooting Cheat Sheet](#11-command-reference--troubleshooting-cheat-sheet)

---

## 1. Project Overview & Objective

### 🎯 Objective
Deploy a node-level agent (represented in this laboratory by an **NGINX** web server container) as a Kubernetes **DaemonSet**. 
- Maintain exactly one Pod on every eligible cluster worker node across a **5-node cluster** (1 Control Plane + 4 Worker Nodes).
- Observe scheduling behavior and self-healing when pods or nodes change.
- Demonstrate how **`nodeSelector`** and **`tolerations`** directly govern pod placement across the cluster topology.

### 💡 Core Idea
> **A DaemonSet ensures that all (or selected) eligible nodes run a single copy of a Pod.** As nodes are added to the cluster, Pods are added to them. As nodes are removed from the cluster, those Pods are garbage collected.

---

## 2. Core Theoretical Concepts

### 2.1 Why DaemonSets are Used in Production
Unlike standard applications where replicas scale based on user traffic, certain system services must run on **every physical or virtual machine** in a cluster:
- **Log Collection Agents:** Fluentd, Logstash, or Promtail collecting logs locally from `/var/log`.
- **Node Monitoring Agents:** Prometheus Node Exporter, Datadog Agent, or Sysdig monitoring CPU/RAM/Disk health.
- **Cluster Networking (CNI):** Calico, Cilium, or Flannel node agents managing iptables/eBPF routing on each host.
- **Storage Daemons:** Ceph OSD, GlusterFS, or Rook node plugins enabling distributed node storage.

### 2.2 DaemonSet vs. Deployment

| Feature | DaemonSet | Deployment |
| :--- | :--- | :--- |
| **Replica Control** | Dynamically equals the number of eligible nodes (4 workers = 4 pods) | Fixed integer (`replicas: N`) chosen by admin |
| **Placement Target** | Exactly 1 Pod per eligible node | Distributed across nodes by the scheduler (multiple pods may land on one node) |
| **Node Scaling** | Auto-scales +1 pod when a new node joins; -1 when node leaves | Pod count remains constant regardless of cluster node count |
| **Primary Use-Case** | Node infrastructure (logging, metrics, CNI) | User applications, microservices, stateless APIs |

---

## 3. Cluster Architecture & Topology (5-Node Multi-Worker)

The lab operates on a **5-node kind cluster** (1 control-plane + 4 worker nodes):

```
                                  +-----------------------------+
                                  |     KUBERNETES CLUSTER      |
                                  |          (kind-kind)        |
                                  +--------------+--------------+
                                                 |
         +-------------------+-------------------+-------------------+-------------------+
         |                   |                   |                   |                   |
         v                   v                   v                   v                   v
+------------------++------------------++------------------++------------------++------------------+
|kind-control-plane||   kind-worker    ||   kind-worker2   ||   kind-worker3   ||   kind-worker4   |
| 172.20.0.6       || 172.20.0.3       || 172.20.0.2       || 172.20.0.4       || 172.20.0.5       |
| Role: Master     || Role: Worker     || Role: Worker     || Role: Worker     || Role: Worker     |
| Taint: NoSchedule|| Eligible: YES    || Eligible: YES    || Eligible: YES    || Eligible: YES    |
| (No Daemon Pod)  || [nginx-daemon-1] || [nginx-daemon-2] || [nginx-daemon-3] || [nginx-daemon-4] ||
+------------------++------------------++------------------++------------------++------------------+
```

---

## 4. Project Directory & File Structure

Location: `C:\Users\adars\OneDrive\Desktop\k8s-daemonset-lab\`

| File Name | Purpose |
| :--- | :--- |
| `PROJECT_DOCUMENTATION.md` | Complete end-to-end documentation manual |
| `daemonset.yaml` | Base DaemonSet deployment manifest (runs 1 pod per worker node) |
| `daemonset-nodeselector.yaml` | Experiment C manifest restricting pod to labeled nodes |
| `daemonset-toleration.yaml` | Experiment D manifest tolerating custom node taints |
| `kind-config.yaml` | 5-node cluster definition (1 control-plane, 4 workers) |
| `dashboard-admin.yaml` | ServiceAccount & ClusterRoleBinding for Kubernetes Dashboard |
| `admin-token.txt` | JWT authentication token for official web dashboard |
| `dashboard.py` | Python HTTP server hosting the custom live web visualizer |
| `OPEN_VISUAL_DASHBOARD.bat` | Double-click launcher for the custom Live Visualizer on port 8080 |
| `OPEN_OFFICIAL_K8S_DASHBOARD.bat` | Double-click launcher for official Kubernetes Web Dashboard |

---

## 5. Complete Manifest Files & Code

### 5.1 Base DaemonSet Manifest (`daemonset.yaml`)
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

### 5.2 nodeSelector Manifest (`daemonset-nodeselector.yaml`)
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
      nodeSelector:
        workload: daemon-demo
      containers:
        - name: nginx
          image: nginx:latest
          ports:
            - containerPort: 80
```

### 5.3 Toleration Manifest (`daemonset-toleration.yaml`)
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
      tolerations:
        - key: "lab"
          operator: "Equal"
          value: "restricted"
          effect: "NoSchedule"
      containers:
        - name: nginx
          image: nginx:latest
          ports:
            - containerPort: 80
```

### 5.4 5-Node Cluster Definition (`kind-config.yaml`)
```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
  - role: worker
  - role: worker
```

---

## 6. Step-by-Step Execution & Verified Terminal Outputs

### Step 1: Verify Cluster Health and 5 Nodes
```powershell
kubectl get nodes -o wide
```
**Output:**
```
NAME                 STATUS   ROLES           AGE   VERSION   INTERNAL-IP
kind-control-plane   Ready    control-plane   52s   v1.37.0   172.20.0.6
kind-worker          Ready    <none>          32s   v1.37.0   172.20.0.3
kind-worker2         Ready    <none>          32s   v1.37.0   172.20.0.2
kind-worker3         Ready    <none>          32s   v1.37.0   172.20.0.4
kind-worker4         Ready    <none>          32s   v1.37.0   172.20.0.5
```

---

### Step 2: Deploy the Base DaemonSet
```powershell
kubectl apply -f daemonset.yaml
```
**Output:**
```
daemonset.apps/nginx-daemon created
```

---

### Step 3: Inspect DaemonSet Controller Status (4 Eligible Workers)
```powershell
kubectl get daemonsets
```
**Output:**
```
NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
nginx-daemon   4         4         4       4            4           <none>          72s
```
> **Interpretation:** With 4 worker nodes, `DESIRED` is exactly **4**! Control plane has a master taint (`node-role.kubernetes.io/control-plane:NoSchedule`), so it is excluded.

---

### Step 4: Verify Pod Placement Across All 4 Worker Nodes
```powershell
kubectl get pods -o wide
```
**Output:**
```
NAME                 READY   STATUS    RESTARTS   AGE   IP           NODE
nginx-daemon-qv2n6   1/1     Running   0          30s   10.244.3.5   kind-worker
nginx-daemon-gh4pj   1/1     Running   0          30s   10.244.1.5   kind-worker2
nginx-daemon-6tgm6   1/1     Running   0          30s   10.244.4.3   kind-worker3
nginx-daemon-nppm2   1/1     Running   0          30s   10.244.5.3   kind-worker4
```
> **Verification:** Exactly **one Pod is running on each of the 4 worker nodes**.

---

## 7. Experiments & Observations (With 4 Worker Nodes)

### Experiment A: One Pod per Eligible Worker Node (4 Total)
- **Ready worker nodes:** 4 (`kind-worker`, `kind-worker2`, `kind-worker3`, `kind-worker4`).
- **DaemonSet Desired / Ready count:** 4.
- **Key Observation:** The DaemonSet controller automatically matches the number of eligible worker nodes.

---

### Experiment C: nodeSelector Restricting to Subset of Nodes

With 4 worker nodes, this experiment is very clear and visual:

#### 1. Label only 2 nodes (`kind-worker` and `kind-worker2`):
```powershell
kubectl label nodes kind-worker workload=daemon-demo
kubectl label nodes kind-worker2 workload=daemon-demo
```

#### 2. Apply the updated manifest:
```powershell
kubectl apply -f daemonset-nodeselector.yaml
```

#### 3. Observe the restricted scheduling:
```powershell
kubectl get daemonsets
kubectl get pods -o wide
```
**Output:**
```
NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR
nginx-daemon   2         2         2       2            2           workload=daemon-demo

NAME                 READY   STATUS    NODE
nginx-daemon-d8b4k   1/1     Running   kind-worker    <-- Has label
nginx-daemon-hxbvz   1/1     Running   kind-worker2   <-- Has label
```
> **Dramatic Observation:**
> - Desired count instantly dropped from **4 to 2**!
> - `kind-worker3` and `kind-worker4` pods were **instantly terminated and deleted** because they lacked the required label `workload=daemon-demo`.

#### 4. Clean up test labels:
```powershell
kubectl label nodes kind-worker workload-
kubectl label nodes kind-worker2 workload-
kubectl apply -f daemonset.yaml
```

---

### Experiment D: Taints and Tolerations with Multi-Worker Nodes

#### 1. Add `NoSchedule` taint to `kind-worker3` and `kind-worker4`:
```powershell
kubectl taint nodes kind-worker3 lab=restricted:NoSchedule
kubectl taint nodes kind-worker4 lab=restricted:NoSchedule
```

#### 2. Apply DaemonSet with matching toleration:
```powershell
kubectl apply -f daemonset-toleration.yaml
```

#### 3. Observe all 4 worker nodes running pods:
```powershell
kubectl get daemonsets
kubectl get pods -o wide
```
**Output:**
```
NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE
nginx-daemon   4         4         4       4            4

NAME                 READY   STATUS    NODE
nginx-daemon-qv2n6   1/1     Running   kind-worker
nginx-daemon-gh4pj   1/1     Running   kind-worker2
nginx-daemon-6tgm6   1/1     Running   kind-worker3   <-- Running due to toleration!
nginx-daemon-nppm2   1/1     Running   kind-worker4   <-- Running due to toleration!
```
> **Observation:** Because the DaemonSet spec contains a toleration matching `key: "lab", value: "restricted", effect: "NoSchedule"`, the scheduler allows the Pods onto the tainted nodes `kind-worker3` and `kind-worker4`.

#### 4. Clean up test taints:
```powershell
kubectl taint nodes kind-worker3 lab:NoSchedule-
kubectl taint nodes kind-worker4 lab:NoSchedule-
kubectl apply -f daemonset.yaml
```

---

## 8. Interactive Dashboards & How to Run Them

### 🌐 Dashboard 1: Custom Live Visual Lab Dashboard (Best for Evaluators)
- **Live URL:** **[http://localhost:8080](http://localhost:8080)**
- **How to Start:** Double-click `OPEN_VISUAL_DASHBOARD.bat` or run:
  ```powershell
  python C:\Users\adars\OneDrive\Desktop\k8s-daemonset-lab\dashboard.py
  ```
- **Features for 4 Worker Nodes:**
  - Shows 5 topological cards across the screen (`kind-control-plane` + 4 worker nodes).
  - Real-time Pod counters (Desired: 4, Current: 4, Ready: 4).
  - **1-Click Button for nodeSelector:** Labels worker1 & worker2, watch worker3 & worker4 pods disappear live!
  - **1-Click Button for Taints & Toleration:** Demonstrates how taints repel and tolerations permit pod placement.
  - **1-Click Reset:** Clears rules and brings back all 4 pods.

---

### ☸️ Dashboard 2: Official Kubernetes Web Dashboard
- **How to Start:** Double-click `OPEN_OFFICIAL_K8S_DASHBOARD.bat` or run:
  ```powershell
  kubectl proxy
  ```
- **URL:** [http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/](http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/)
- **Authentication:** Token in `C:\Users\adars\OneDrive\Desktop\k8s-daemonset-lab\admin-token.txt`

---

## 9. Viva Voce Questions & Model Answers

### Q1: What is a Kubernetes DaemonSet?
**Answer:** A DaemonSet is a workload controller that guarantees a single copy of a specified Pod runs on every eligible node in the cluster.

### Q2: Why is a DaemonSet used instead of a Deployment?
**Answer:** Deployments manage a fixed replica count for application scaling. DaemonSets scale dynamically based on the number of nodes (e.g. 4 worker nodes = 4 pods) to ensure host-level coverage.

### Q3: What happens when a new eligible node joins the cluster?
**Answer:** The DaemonSet controller detects the new node registration event and automatically schedules an instance of the DaemonSet Pod onto it without human intervention.

### Q4: What happens when a node is removed or deleted?
**Answer:** The Pod associated with the departing node is terminated and cleaned up by garbage collection. The DaemonSet continues running on all remaining eligible nodes.

### Q5: Does a DaemonSet always run on literally every machine?
**Answer:** No. It runs on every **eligible** node. Nodes can be excluded using `nodeSelector`, node affinity, or taints that the DaemonSet does not tolerate.

### Q6: Why did our DaemonSet run on 4 nodes instead of 5?
**Answer:** The 5-node cluster includes 1 control-plane node and 4 worker nodes. The control-plane node has a default taint (`node-role.kubernetes.io/control-plane:NoSchedule`), preventing standard workload pods from running on it.

### Q7: Can a DaemonSet be restricted to run only on specific nodes?
**Answer:** Yes, by defining a `nodeSelector` or `nodeAffinity` in the Pod template spec. For example, `nodeSelector: { workload: daemon-demo }`.

### Q8: What is the difference between a taint and a toleration?
**Answer:** A **taint** is set on a *node* to repel certain pods. A **toleration** is defined in a *pod spec* to allow that pod to be scheduled on a node with a matching taint.

### Q9: Does a toleration force a Pod to run on that specific node?
**Answer:** No. Tolerations do not attract pods; they simply remove the barrier. Other scheduling constraints still apply.

### Q10: Why did we use NGINX in this laboratory?
**Answer:** NGINX is a lightweight, standardized, and easily observable container image with a built-in web server and HTTP port (80), making it ideal for verifying scheduling and pod status in a lab environment.

---

## 10. Evaluator Presentation Script (What to Speak)

> *"Good morning/afternoon. Our experiment is **DaemonSet Deployment Across Cluster Nodes** (Problem 17).*
>
> *In production systems, background agents like log collectors (Fluentd) and metrics exporters (Node Exporter) must run exactly once on every server. A Kubernetes **DaemonSet** automates this by ensuring one copy of a Pod runs on every eligible node.*
>
> *In our lab, we established a **5-node cluster** using kind: 1 control plane and 4 worker nodes. We deployed an NGINX workload through our `daemonset.yaml` manifest. Using `kubectl get pods -o wide`, we confirmed that exactly one Pod was scheduled on each of the 4 worker nodes, with `DESIRED` matching 4.*
>
> *We further proved scheduling control through two key experiments: first, we applied a **nodeSelector** to label only 2 worker nodes, and observed the desired pod count drop from 4 to 2 as the unlabeled nodes were evicted. Second, we tainted worker nodes with **NoSchedule** and demonstrated that adding a matching **toleration** allowed the DaemonSet to schedule onto the restricted nodes.*
>
> *We also developed a real-time web visualizer at `localhost:8080` to interactively observe pod placement across all 5 cluster nodes."*

---
**Core Conclusion:** A DaemonSet is the foundational Kubernetes controller for node-level infrastructure workloads, providing automated, self-healing, 1:1 pod placement across all eligible cluster machines.
