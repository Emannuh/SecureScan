from flask import Flask, jsonify, render_template_string
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time
import random

app = Flask(__name__)

# --- Prometheus Metrics ---
SCAN_REQUESTS = Counter('securescan_scans_total', 'Total scans initiated', ['status'])
SCAN_DURATION = Histogram('securescan_scan_duration_seconds', 'Time spent scanning')
ACTIVE_SCANS = Gauge('securescan_active_scans', 'Currently running scans')
VULNS_FOUND = Counter('securescan_vulnerabilities_total', 'Vulnerabilities found', ['severity'])

# --- Mock scan data ---
MOCK_TARGETS = [
    {"id": 1, "url": "https://app.example.com", "status": "clean", "last_scan": "2 min ago", "vulns": 0},
    {"id": 2, "url": "https://api.example.com", "status": "warning", "last_scan": "5 min ago", "vulns": 3},
    {"id": 3, "url": "https://admin.example.com", "status": "critical", "last_scan": "12 min ago", "vulns": 7},
    {"id": 4, "url": "https://staging.example.com", "status": "clean", "last_scan": "1 hr ago", "vulns": 0},
]

MOCK_VULNS = [
    {"id": "CVE-2024-001", "title": "SQL Injection in login form", "severity": "critical", "target": "admin.example.com", "cvss": 9.1},
    {"id": "CVE-2024-002", "title": "Reflected XSS in search param", "severity": "high", "target": "admin.example.com", "cvss": 7.4},
    {"id": "CVE-2024-003", "title": "Outdated TLS version (1.0)", "severity": "medium", "target": "api.example.com", "cvss": 5.3},
    {"id": "CVE-2024-004", "title": "Missing CSRF token on form", "severity": "medium", "target": "api.example.com", "cvss": 4.8},
    {"id": "CVE-2024-005", "title": "Verbose error messages exposed", "severity": "low", "target": "api.example.com", "cvss": 3.1},
    {"id": "CVE-2024-006", "title": "Insecure cookie flags", "severity": "high", "target": "admin.example.com", "cvss": 6.9},
    {"id": "CVE-2024-007", "title": "Open redirect vulnerability", "severity": "high", "target": "admin.example.com", "cvss": 7.2},
]

# --- Routes ---
@app.route("/")
def dashboard():
    return render_template_string(DASHBOARD_HTML)

@app.route("/api/targets")
def get_targets():
    SCAN_REQUESTS.labels(status="success").inc()
    return jsonify(MOCK_TARGETS)

@app.route("/api/vulnerabilities")
def get_vulns():
    return jsonify(MOCK_VULNS)

@app.route("/api/scan/<int:target_id>", methods=["POST"])
def trigger_scan(target_id):
    ACTIVE_SCANS.inc()
    start = time.time()
    time.sleep(random.uniform(0.1, 0.4))
    duration = time.time() - start
    SCAN_DURATION.observe(duration)
    ACTIVE_SCANS.dec()
    vulns = random.randint(0, 5)
    if vulns > 0:
        VULNS_FOUND.labels(severity="high").inc(random.randint(0, vulns))
        SCAN_REQUESTS.labels(status="vuln_found").inc()
    else:
        SCAN_REQUESTS.labels(status="clean").inc()
    return jsonify({
        "target_id": target_id,
        "duration_seconds": round(duration, 3),
        "vulnerabilities_found": vulns,
        "status": "complete"
    })

@app.route("/api/stats")
def get_stats():
    return jsonify({
        "total_targets": len(MOCK_TARGETS),
        "total_vulnerabilities": len(MOCK_VULNS),
        "critical": sum(1 for v in MOCK_VULNS if v["severity"] == "critical"),
        "high": sum(1 for v in MOCK_VULNS if v["severity"] == "high"),
        "medium": sum(1 for v in MOCK_VULNS if v["severity"] == "medium"),
        "low": sum(1 for v in MOCK_VULNS if v["severity"] == "low"),
    })

@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "securescan"}), 200

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>SecureScan — Dashboard</title>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet"/>
  <style>
    :root {
      --bg: #0d1117; --surface: #161b22; --border: #21262d; --text: #e6edf3;
      --muted: #7d8590; --critical: #f85149; --high: #d29922; --medium: #388bfd;
      --low: #3fb950; --clean: #3fb950; --warning: #d29922; --accent: #58a6ff;
      --mono: 'IBM Plex Mono', monospace; --sans: 'Inter', sans-serif;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: var(--bg); color: var(--text); font-family: var(--sans); min-height: 100vh; }
    header { border-bottom: 1px solid var(--border); padding: 16px 32px; display: flex; align-items: center; justify-content: space-between; }
    .logo { font-family: var(--mono); font-size: 18px; font-weight: 600; }
    .logo span { color: var(--accent); }
    .status-pill { font-family: var(--mono); font-size: 11px; background: rgba(63,185,80,0.1); color: var(--clean); border: 1px solid rgba(63,185,80,0.3); padding: 4px 10px; border-radius: 20px; }
    main { padding: 32px; max-width: 1200px; margin: 0 auto; }
    .stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 32px; }
    .stat-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 20px; }
    .stat-label { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); margin-bottom: 8px; font-family: var(--mono); }
    .stat-value { font-size: 32px; font-weight: 600; font-family: var(--mono); }
    .stat-value.critical { color: var(--critical); } .stat-value.high { color: var(--high); }
    .stat-value.medium { color: var(--medium); } .stat-value.low { color: var(--low); }
    .section-title { font-size: 13px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); font-family: var(--mono); margin-bottom: 12px; }
    .targets-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin-bottom: 32px; }
    .target-card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 16px 20px; display: flex; align-items: center; justify-content: space-between; cursor: pointer; transition: border-color 0.15s; }
    .target-card:hover { border-color: var(--accent); }
    .target-url { font-family: var(--mono); font-size: 13px; }
    .target-meta { font-size: 11px; color: var(--muted); margin-top: 4px; }
    .target-badge { font-family: var(--mono); font-size: 11px; padding: 3px 10px; border-radius: 20px; font-weight: 600; }
    .badge-clean { background: rgba(63,185,80,0.1); color: var(--clean); border: 1px solid rgba(63,185,80,0.3); }
    .badge-warning { background: rgba(210,153,34,0.1); color: var(--warning); border: 1px solid rgba(210,153,34,0.3); }
    .badge-critical { background: rgba(248,81,73,0.1); color: var(--critical); border: 1px solid rgba(248,81,73,0.3); }
    .scan-btn { margin-left: 12px; background: transparent; border: 1px solid var(--border); color: var(--muted); font-family: var(--mono); font-size: 11px; padding: 4px 10px; border-radius: 4px; cursor: pointer; transition: all 0.15s; }
    .scan-btn:hover { border-color: var(--accent); color: var(--accent); }
    .vuln-table { width: 100%; border-collapse: collapse; }
    .vuln-table th { font-family: var(--mono); font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--border); }
    .vuln-table td { padding: 12px; border-bottom: 1px solid var(--border); font-size: 13px; }
    .vuln-table tr:last-child td { border-bottom: none; }
    .vuln-table tbody tr:hover td { background: rgba(255,255,255,0.02); }
    .severity-tag { font-family: var(--mono); font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 4px; }
    .sev-critical { background: rgba(248,81,73,0.15); color: var(--critical); }
    .sev-high { background: rgba(210,153,34,0.15); color: var(--high); }
    .sev-medium { background: rgba(56,139,253,0.15); color: var(--medium); }
    .sev-low { background: rgba(63,185,80,0.15); color: var(--low); }
    .cvss { font-family: var(--mono); font-size: 12px; color: var(--muted); }
    .cve-id { font-family: var(--mono); font-size: 12px; color: var(--accent); }
    #scan-toast { position: fixed; bottom: 24px; right: 24px; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 12px 18px; font-family: var(--mono); font-size: 12px; color: var(--text); display: none; z-index: 100; }
  </style>
</head>
<body>
  <header>
    <div class="logo">secure<span>scan</span></div>
    <div class="status-pill">● live</div>
  </header>
  <main>
    <div class="stats-grid">
      <div class="stat-card"><div class="stat-label">Critical</div><div class="stat-value critical" id="s-critical">–</div></div>
      <div class="stat-card"><div class="stat-label">High</div><div class="stat-value high" id="s-high">–</div></div>
      <div class="stat-card"><div class="stat-label">Medium</div><div class="stat-value medium" id="s-medium">–</div></div>
      <div class="stat-card"><div class="stat-label">Low</div><div class="stat-value low" id="s-low">–</div></div>
    </div>
    <div class="section-title">Monitored Targets</div>
    <div class="targets-grid" id="targets"></div>
    <div class="section-title">Open Vulnerabilities</div>
    <table class="vuln-table">
      <thead><tr><th>CVE</th><th>Title</th><th>Target</th><th>Severity</th><th>CVSS</th></tr></thead>
      <tbody id="vuln-body"></tbody>
    </table>
  </main>
  <div id="scan-toast"></div>
  <script>
    async function loadStats() {
      const d = await fetch('/api/stats').then(r => r.json());
      document.getElementById('s-critical').textContent = d.critical;
      document.getElementById('s-high').textContent = d.high;
      document.getElementById('s-medium').textContent = d.medium;
      document.getElementById('s-low').textContent = d.low;
    }
    async function loadTargets() {
      const targets = await fetch('/api/targets').then(r => r.json());
      document.getElementById('targets').innerHTML = targets.map(t => `
        <div class="target-card">
          <div>
            <div class="target-url">${t.url}</div>
            <div class="target-meta">Last scan: ${t.last_scan} · ${t.vulns} issue${t.vulns !== 1 ? 's' : ''}</div>
          </div>
          <div style="display:flex;align-items:center">
            <span class="target-badge badge-${t.status}">${t.status}</span>
            <button class="scan-btn" onclick="triggerScan(${t.id})">scan →</button>
          </div>
        </div>`).join('');
    }
    async function loadVulns() {
      const vulns = await fetch('/api/vulnerabilities').then(r => r.json());
      document.getElementById('vuln-body').innerHTML = vulns.map(v => `
        <tr>
          <td class="cve-id">${v.id}</td>
          <td>${v.title}</td>
          <td style="color:var(--muted);font-family:var(--mono);font-size:12px">${v.target}</td>
          <td><span class="severity-tag sev-${v.severity}">${v.severity}</span></td>
          <td class="cvss">${v.cvss}</td>
        </tr>`).join('');
    }
    async function triggerScan(id) {
      const toast = document.getElementById('scan-toast');
      toast.textContent = `scanning target #${id}...`;
      toast.style.display = 'block';
      const d = await fetch(`/api/scan/${id}`, { method: 'POST' }).then(r => r.json());
      toast.textContent = `✓ Scan complete — ${d.vulnerabilities_found} issues found (${d.duration_seconds}s)`;
      setTimeout(() => { toast.style.display = 'none'; }, 3000);
    }
    loadStats(); loadTargets(); loadVulns();
  </script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)