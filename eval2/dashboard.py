import http.server
import socketserver
import subprocess
import json
import os
import sys

PORT = 8080
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKERS = ["kind-worker", "kind-worker2", "kind-worker3", "kind-worker4"]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Kubernetes DaemonSet Live Dashboard - Problem 17</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        @keyframes pulse-slow {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .pulse-live { animation: pulse-slow 2s infinite ease-in-out; }
    </style>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen font-sans">
    <!-- Navbar -->
    <header class="bg-slate-800/90 backdrop-blur border-b border-slate-700 sticky top-0 z-50 px-6 py-4 flex flex-wrap justify-between items-center gap-4">
        <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
                <i class="fa-solid fa-dharmachakra text-2xl text-white"></i>
            </div>
            <div>
                <h1 class="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                    DaemonSet Deployment Across Cluster Nodes
                    <span class="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-blue-500/20 text-blue-400 border border-blue-500/30">Problem 17</span>
                </h1>
                <p class="text-xs text-slate-400">Kubernetes Multi-Node Cluster Visualizer • 1 Control Plane + 4 Worker Nodes</p>
            </div>
        </div>
        
        <div class="flex items-center gap-4 text-sm">
            <div class="flex items-center gap-2 bg-slate-900/80 px-3 py-1.5 rounded-lg border border-slate-700">
                <span class="w-2.5 h-2.5 rounded-full bg-emerald-500 pulse-live"></span>
                <span class="text-slate-300 text-xs">Live Sync (2s)</span>
            </div>
            <button onclick="refreshData()" class="px-3 py-1.5 bg-slate-700 hover:bg-slate-600 rounded-lg text-xs font-medium transition flex items-center gap-1.5">
                <i class="fa-solid fa-arrows-rotate"></i> Refresh
            </button>
        </div>
    </header>

    <main class="max-w-[1600px] mx-auto p-6 space-y-6">
        <!-- DaemonSet Summary Card -->
        <section class="bg-slate-800/60 border border-slate-700/80 rounded-2xl p-6 shadow-xl backdrop-blur">
            <div class="flex flex-wrap items-center justify-between gap-4 mb-4">
                <div>
                    <h2 class="text-lg font-bold text-white flex items-center gap-2">
                        <i class="fa-solid fa-cubes-stacked text-blue-400"></i> Workload Controller: <span id="ds-name" class="font-mono text-cyan-400">nginx-daemon</span>
                    </h2>
                    <p class="text-xs text-slate-400 mt-0.5">Automated 1-Pod-per-eligible-node scheduling</p>
                </div>
                <div class="flex items-center gap-2">
                    <span id="ds-badge" class="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                        Active Controller
                    </span>
                </div>
            </div>

            <div class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Desired</span>
                    <p id="ds-desired" class="text-2xl font-bold text-blue-400 mt-1">-</p>
                </div>
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Current</span>
                    <p id="ds-current" class="text-2xl font-bold text-indigo-400 mt-1">-</p>
                </div>
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Ready</span>
                    <p id="ds-ready" class="text-2xl font-bold text-emerald-400 mt-1">-</p>
                </div>
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Up-to-Date</span>
                    <p id="ds-uptodate" class="text-2xl font-bold text-purple-400 mt-1">-</p>
                </div>
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Available</span>
                    <p id="ds-available" class="text-2xl font-bold text-teal-400 mt-1">-</p>
                </div>
                <div class="bg-slate-900/70 border border-slate-700/60 rounded-xl p-3 text-center">
                    <span class="text-xs text-slate-400 font-medium">Node Selector</span>
                    <p id="ds-selector" class="text-xs font-mono font-semibold text-amber-400 mt-2 truncate">&lt;none&gt;</p>
                </div>
            </div>
        </section>

        <!-- Interactive Lab Demonstration Buttons -->
        <section class="bg-slate-800/40 border border-slate-700/60 rounded-2xl p-5 shadow-lg">
            <h3 class="text-sm font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-2">
                <i class="fa-solid fa-flask text-amber-400"></i> Interactive Demonstrations (Live Trigger Buttons)
            </h3>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <button onclick="runExperiment('base')" class="p-3 bg-slate-700/60 hover:bg-slate-700 border border-slate-600 rounded-xl text-left transition group">
                    <div class="flex items-center justify-between mb-1">
                        <span class="text-xs font-bold text-white group-hover:text-blue-400">1. Base State (4 Pods)</span>
                        <i class="fa-solid fa-play text-xs text-blue-400"></i>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">Schedules 1 pod on all 4 worker nodes (Desired: 4).</p>
                </button>

                <button onclick="runExperiment('nodeselector')" class="p-3 bg-slate-700/60 hover:bg-slate-700 border border-slate-600 rounded-xl text-left transition group">
                    <div class="flex items-center justify-between mb-1">
                        <span class="text-xs font-bold text-white group-hover:text-amber-400">2. Exp C: nodeSelector</span>
                        <i class="fa-solid fa-tags text-xs text-amber-400"></i>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">Labels Worker 1 & 2 only. Worker 3 & 4 pods terminate (4 &rarr; 2)!</p>
                </button>

                <button onclick="runExperiment('taint')" class="p-3 bg-slate-700/60 hover:bg-slate-700 border border-slate-600 rounded-xl text-left transition group">
                    <div class="flex items-center justify-between mb-1">
                        <span class="text-xs font-bold text-white group-hover:text-rose-400">3. Exp D: Taints & Toleration</span>
                        <i class="fa-solid fa-shield-halved text-xs text-rose-400"></i>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">Taints Worker 3 & 4 with NoSchedule; tolerations keep pods running.</p>
                </button>

                <button onclick="runExperiment('reset')" class="p-3 bg-slate-700/60 hover:bg-slate-700 border border-slate-600 rounded-xl text-left transition group">
                    <div class="flex items-center justify-between mb-1">
                        <span class="text-xs font-bold text-white group-hover:text-emerald-400">4. Reset All Rules</span>
                        <i class="fa-solid fa-rotate-left text-xs text-emerald-400"></i>
                    </div>
                    <p class="text-[11px] text-slate-400 leading-snug">Removes all custom taints & labels. Restores full 4-pod state.</p>
                </button>
            </div>
            <div id="action-status" class="mt-3 text-xs text-cyan-300 font-mono hidden"></div>
        </section>

        <!-- Cluster Nodes & Pod Placement Topology -->
        <section>
            <div class="flex items-center justify-between mb-4">
                <h2 class="text-lg font-bold text-white flex items-center gap-2">
                    <i class="fa-solid fa-network-wired text-indigo-400"></i> Cluster Nodes & Pod Placement Topology
                </h2>
                <span id="node-count-badge" class="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                    Loading nodes...
                </span>
            </div>

            <div id="nodes-container" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
                <!-- Node Cards rendered by JS -->
            </div>
        </section>
    </main>

    <footer class="text-center py-6 text-xs text-slate-500 border-t border-slate-800 mt-12">
        Kubernetes DaemonSet Lab Dashboard • Problem 17 • 1 Control-Plane + 4 Worker Nodes
    </footer>

    <script>
        async function fetchStatus() {
            try {
                const res = await fetch('/api/status');
                const data = await res.json();
                renderUI(data);
            } catch (err) {
                console.error("Error fetching cluster status:", err);
            }
        }

        function renderUI(data) {
            // Update DaemonSet Summary
            if (data.daemonset) {
                const ds = data.daemonset;
                document.getElementById('ds-desired').innerText = ds.desiredNumberScheduled !== undefined ? ds.desiredNumberScheduled : 0;
                document.getElementById('ds-current').innerText = ds.currentNumberScheduled !== undefined ? ds.currentNumberScheduled : 0;
                document.getElementById('ds-ready').innerText = ds.numberReady !== undefined ? ds.numberReady : 0;
                document.getElementById('ds-uptodate').innerText = ds.updatedNumberScheduled !== undefined ? ds.updatedNumberScheduled : 0;
                document.getElementById('ds-available').innerText = ds.numberAvailable !== undefined ? ds.numberAvailable : 0;
                
                const sel = ds.nodeSelector;
                if (sel && Object.keys(sel).length > 0) {
                    document.getElementById('ds-selector').innerText = Object.entries(sel).map(([k,v]) => `${k}=${v}`).join(', ');
                } else {
                    document.getElementById('ds-selector').innerText = '<none>';
                }
            }

            // Update Nodes & Pods
            const container = document.getElementById('nodes-container');
            container.innerHTML = '';

            const nodes = data.nodes || [];
            const pods = data.pods || [];

            // Sort nodes: control plane first, then workers
            nodes.sort((a,b) => {
                if (a.metadata.name.includes('control-plane')) return -1;
                if (b.metadata.name.includes('control-plane')) return 1;
                return a.metadata.name.localeCompare(b.metadata.name);
            });

            document.getElementById('node-count-badge').innerText = `${nodes.length} Nodes in Cluster (1 Master + ${nodes.length - 1} Workers)`;

            nodes.forEach(node => {
                const nodeName = node.metadata.name;
                const isControlPlane = nodeName.includes('control-plane');
                const labels = node.metadata.labels || {};
                const taints = node.spec.taints || [];
                const internalIP = (node.status.addresses || []).find(a => a.type === 'InternalIP')?.address || 'N/A';
                
                // Find pods running on this node
                const nodePods = pods.filter(p => p.spec.nodeName === nodeName);

                const card = document.createElement('div');
                card.className = "bg-slate-800/80 border border-slate-700/80 rounded-2xl overflow-hidden shadow-xl flex flex-col justify-between";

                let headerBg = isControlPlane ? "bg-amber-500/10 border-b border-amber-500/20" : "bg-blue-500/10 border-b border-blue-500/20";
                let roleIcon = isControlPlane ? "fa-brain text-amber-400" : "fa-hard-drive text-blue-400";
                let roleTitle = isControlPlane ? "Control-Plane" : "Worker Node";

                let taintsHtml = taints.map(t => 
                    `<span class="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 border border-rose-500/30">
                        <i class="fa-solid fa-ban text-[8px]"></i> ${t.key}:${t.effect}
                    </span>`
                ).join(' ');

                let demoLabel = labels['workload'] ? 
                    `<span class="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30 font-bold">
                        <i class="fa-solid fa-tag text-[8px]"></i> workload=${labels['workload']}
                    </span>` : '';

                card.innerHTML = `
                    <div>
                        <div class="p-3.5 ${headerBg} flex items-center justify-between">
                            <div class="flex items-center gap-2">
                                <i class="fa-solid ${roleIcon}"></i>
                                <div>
                                    <h3 class="text-xs font-bold text-white font-mono">${nodeName}</h3>
                                    <p class="text-[10px] text-slate-400">${roleTitle} • ${internalIP}</p>
                                </div>
                            </div>
                            <span class="px-2 py-0.5 text-[9px] font-semibold rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                                Ready
                            </span>
                        </div>

                        <div class="p-3.5 space-y-3">
                            <!-- Taints & Labels -->
                            <div class="space-y-1">
                                <span class="text-[10px] font-semibold text-slate-400 uppercase tracking-wider">Taints & Labels:</span>
                                <div class="flex flex-wrap gap-1 pt-0.5">
                                    ${taintsHtml || '<span class="text-[10px] text-slate-500 italic">No taints</span>'}
                                    ${demoLabel}
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Scheduled Pods -->
                    <div class="p-3.5 pt-2 border-t border-slate-700/60 bg-slate-900/30">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                                <i class="fa-solid fa-cube text-cyan-400"></i> Pod Status
                            </span>
                            <span class="text-[10px] px-2 py-0.5 rounded-full ${nodePods.length > 0 ? 'bg-emerald-500/20 text-emerald-300 font-bold' : 'bg-slate-800 text-slate-400'}">
                                ${nodePods.length} Pod${nodePods.length === 1 ? '' : 's'}
                            </span>
                        </div>

                        ${nodePods.length === 0 ? `
                            <div class="bg-slate-900/60 border border-dashed border-slate-700/80 rounded-xl p-3 text-center text-xs text-slate-500">
                                <i class="fa-regular fa-circle-xmark mr-1"></i> No Pod (Ineligible)
                            </div>
                        ` : nodePods.map(p => `
                            <div class="bg-slate-900/90 border border-slate-700/80 rounded-xl p-2.5 space-y-1">
                                <div class="flex items-center justify-between">
                                    <span class="font-mono text-[11px] font-semibold text-cyan-300 truncate max-w-[140px]" title="${p.metadata.name}">${p.metadata.name}</span>
                                    <span class="text-[9px] px-1.5 py-0.2 rounded font-medium ${p.status.phase === 'Running' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-amber-500/20 text-amber-300'}">
                                        ${p.status.phase}
                                    </span>
                                </div>
                                <div class="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                                    <span>IP: ${p.status.podIP || 'allocating'}</span>
                                    <span>Port: 80</span>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                `;

                container.appendChild(card);
            });
        }

        async function runExperiment(type) {
            const statusEl = document.getElementById('action-status');
            statusEl.classList.remove('hidden');
            statusEl.innerText = `[Running] Executing action: ${type}...`;

            try {
                const res = await fetch(`/api/experiment?type=${type}`, { method: 'POST' });
                const data = await res.json();
                statusEl.innerText = `[Success] ${data.message || 'Completed!'}`;
                setTimeout(() => { fetchStatus(); }, 1200);
            } catch (err) {
                statusEl.innerText = `[Error] ${err}`;
            }
        }

        function refreshData() {
            fetchStatus();
        }

        // Auto poll every 2s
        setInterval(fetchStatus, 2000);
        fetchStatus();
    </script>
</body>
</html>
"""

class DashboardHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
        elif self.path == "/api/status":
            data = self.get_cluster_status()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path.startswith("/api/experiment"):
            exp_type = self.path.split("type=")[-1]
            msg = self.handle_experiment(exp_type)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"message": msg}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def get_cluster_status(self):
        status = {"nodes": [], "pods": [], "daemonset": {}}
        try:
            # Nodes
            nodes_out = subprocess.check_output(["kubectl", "get", "nodes", "-o", "json"], timeout=5, stderr=subprocess.DEVNULL)
            status["nodes"] = json.loads(nodes_out).get("items", [])
        except Exception:
            pass

        try:
            # DaemonSet
            ds_out = subprocess.check_output(["kubectl", "get", "daemonset", "nginx-daemon", "-o", "json"], timeout=5, stderr=subprocess.DEVNULL)
            ds_data = json.loads(ds_out)
            status["daemonset"] = ds_data.get("status", {})
            status["daemonset"]["nodeSelector"] = ds_data.get("spec", {}).get("template", {}).get("spec", {}).get("nodeSelector", {})
        except Exception:
            pass

        try:
            # Pods
            pods_out = subprocess.check_output(["kubectl", "get", "pods", "-l", "app=nginx", "-o", "json"], timeout=5, stderr=subprocess.DEVNULL)
            status["pods"] = json.loads(pods_out).get("items", [])
        except Exception:
            pass

        return status

    def handle_experiment(self, exp_type):
        try:
            if exp_type == "base":
                for w in WORKERS:
                    subprocess.run(["kubectl", "label", "nodes", w, "workload-"], stderr=subprocess.DEVNULL)
                    subprocess.run(["kubectl", "taint", "nodes", w, "lab:NoSchedule-"], stderr=subprocess.DEVNULL)
                subprocess.run(["kubectl", "apply", "-f", os.path.join(PROJECT_DIR, "daemonset.yaml")], check=True)
                return "Applied default DaemonSet. 1 pod running on all 4 worker nodes (Desired: 4)."

            elif exp_type == "nodeselector":
                # Label only worker and worker2, leave worker3 and worker4 unlabeled
                subprocess.run(["kubectl", "label", "nodes", "kind-worker", "workload=daemon-demo", "--overwrite"], check=True)
                subprocess.run(["kubectl", "label", "nodes", "kind-worker2", "workload=daemon-demo", "--overwrite"], check=True)
                subprocess.run(["kubectl", "label", "nodes", "kind-worker3", "workload-"], stderr=subprocess.DEVNULL)
                subprocess.run(["kubectl", "label", "nodes", "kind-worker4", "workload-"], stderr=subprocess.DEVNULL)
                subprocess.run(["kubectl", "apply", "-f", os.path.join(PROJECT_DIR, "daemonset-nodeselector.yaml")], check=True)
                return "Experiment C applied! Labeled kind-worker & kind-worker2 with workload=daemon-demo. Pods restricted to 2 nodes (Desired: 2)!"

            elif exp_type == "taint":
                # Taint worker3 and worker4
                subprocess.run(["kubectl", "taint", "nodes", "kind-worker3", "lab=restricted:NoSchedule", "--overwrite"], check=True)
                subprocess.run(["kubectl", "taint", "nodes", "kind-worker4", "lab=restricted:NoSchedule", "--overwrite"], check=True)
                subprocess.run(["kubectl", "apply", "-f", os.path.join(PROJECT_DIR, "daemonset-toleration.yaml")], check=True)
                return "Experiment D applied! Tainted kind-worker3 & kind-worker4 with NoSchedule. DaemonSet with toleration schedules on all nodes!"

            elif exp_type == "reset":
                for w in WORKERS:
                    subprocess.run(["kubectl", "label", "nodes", w, "workload-"], stderr=subprocess.DEVNULL)
                    subprocess.run(["kubectl", "taint", "nodes", w, "lab:NoSchedule-"], stderr=subprocess.DEVNULL)
                subprocess.run(["kubectl", "apply", "-f", os.path.join(PROJECT_DIR, "daemonset.yaml")], check=True)
                return "Reset complete! All labels and taints removed. Running across all 4 worker nodes."
        except Exception as e:
            return f"Error: {str(e)}"
        return "Action completed"

def run_server():
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
        print(f"============================================================")
        print(f" KUBERNETES DAEMONSET LAB DASHBOARD (Problem 17)")
        print(f" 1 Control Plane + 4 Worker Nodes")
        print(f" Live URL: http://localhost:{PORT}")
        print(f"============================================================")
        httpd.serve_forever()

if __name__ == "__main__":
    run_server()
