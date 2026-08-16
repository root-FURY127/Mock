"""
ASCEND-PG testbed/mock/build_diagram.py  (v2 -- live fetch-polling)

Writes diagram.html ONCE (run this from inside mock/, same as the
current version -- paths are bare filenames, not mock/-prefixed).
The page itself then polls log_store.json and cycle_report.json every
3s via fetch() and updates the vis-network DataSet in place
(nodes.update/edges.update) plus rewrites just the log table's
<tbody> -- no full page reload, no flicker, no lost pan/zoom state,
unlike the old meta-refresh version.

IMPORTANT: fetch() is blocked on file:// URLs by browser CORS rules,
so this must be served over HTTP, not opened directly:

    cd ~/ascend-pg-webapp/testbed/mock
    python3 -m http.server 8000

then open http://localhost:8000/diagram.html (not the file:// path).

Run this generator once (or any time the base topology changes, not
per-cycle -- the page updates itself live now):
    python3 build_diagram.py
"""

import json
import base64
from pathlib import Path

OUTPUT_HTML = Path("diagram.html")

PLCS = [f"plc{i}" for i in range(1, 6)]
NODE_IPS = {
    "plc1": "10.0.0.1", "plc2": "10.0.0.2", "plc3": "10.0.0.3",
    "plc4": "10.0.0.4", "plc5": "10.0.0.5",
    "scada": "10.0.0.10", "attacker": "10.0.0.66",
}


def _svg_data_uri(svg: str) -> str:
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


ICON_PLC = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect x="10" y="6" width="44" height="52" rx="3" fill="#3b4a5a" stroke="#1f2933" stroke-width="2"/>
  <rect x="16" y="12" width="32" height="6" rx="1" fill="#8fb4d9"/>
  <rect x="16" y="22" width="32" height="4" rx="1" fill="#5c7893"/>
  <rect x="16" y="29" width="32" height="4" rx="1" fill="#5c7893"/>
  <rect x="16" y="36" width="32" height="4" rx="1" fill="#5c7893"/>
  <circle cx="20" cy="47" r="3" fill="#4caf6a"/>
  <circle cx="30" cy="47" r="3" fill="#e0a83d"/>
  <circle cx="40" cy="47" r="3" fill="#c9483b"/>
</svg>
""")

ICON_SCADA = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect x="8" y="10" width="48" height="32" rx="2" fill="#2f3b52" stroke="#1f2933" stroke-width="2"/>
  <rect x="12" y="14" width="40" height="24" fill="#7fa8d9"/>
  <rect x="20" y="18" width="24" height="3" fill="#2f3b52"/>
  <rect x="20" y="23" width="16" height="3" fill="#2f3b52"/>
  <rect x="20" y="28" width="20" height="3" fill="#2f3b52"/>
  <rect x="27" y="42" width="10" height="8" fill="#3b4a5a"/>
  <rect x="18" y="50" width="28" height="4" rx="1" fill="#1f2933"/>
</svg>
""")

ICON_ATTACKER = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect x="10" y="14" width="44" height="28" rx="2" fill="#5a2a2a" stroke="#3a1a1a" stroke-width="2"/>
  <rect x="14" y="18" width="36" height="20" fill="#c96b5a"/>
  <path d="M20 24 L28 24 L28 32 L20 32 Z" fill="#5a2a2a"/>
  <path d="M32 24 L44 24 L44 27 L32 27 Z" fill="#5a2a2a"/>
  <path d="M32 29 L40 29 L40 32 L32 32 Z" fill="#5a2a2a"/>
  <path d="M8 46 L56 46 L52 52 L12 52 Z" fill="#3a1a1a"/>
</svg>
""")

ICON_IDS = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <path d="M32 6 L54 14 L54 30 C54 44 44 54 32 58 C20 54 10 44 10 30 L10 14 Z"
        fill="#2d5a4a" stroke="#1a332a" stroke-width="2"/>
  <path d="M32 12 L48 18 L48 30 C48 41 40 49 32 52 C24 49 16 41 16 30 L16 18 Z"
        fill="#5fae8f"/>
  <path d="M24 31 L29 36 L40 24" stroke="#1a332a" stroke-width="3.5"
        fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
""")

ICON_SWITCH = _svg_data_uri("""
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
  <rect x="6" y="24" width="52" height="16" rx="2" fill="#454f5b" stroke="#262c33" stroke-width="2"/>
  <rect x="11" y="29" width="4" height="6" fill="#8fb4d9"/>
  <rect x="18" y="29" width="4" height="6" fill="#8fb4d9"/>
  <rect x="25" y="29" width="4" height="6" fill="#8fb4d9"/>
  <rect x="32" y="29" width="4" height="6" fill="#8fb4d9"/>
  <rect x="39" y="29" width="4" height="6" fill="#8fb4d9"/>
  <rect x="46" y="29" width="4" height="6" fill="#8fb4d9"/>
</svg>
""")


def build_base_nodes_edges():
    """Static topology only -- no highlight edge. The live JS adds/
    removes the highlight edge (fixed id 'active') based on whatever
    cycle_report.json says at poll time."""
    nodes = [
        {"id": "attacker", "label": f"attacker\\n{NODE_IPS['attacker']}",
         "shape": "image", "image": ICON_ATTACKER, "size": 34},
        {"id": "switch", "label": "s1", "shape": "image", "image": ICON_SWITCH, "size": 30},
        {"id": "scada", "label": f"scada\\n{NODE_IPS['scada']}",
         "shape": "image", "image": ICON_SCADA, "size": 34},
        {"id": "ids", "label": "suricata IDS", "shape": "image", "image": ICON_IDS, "size": 34},
    ]
    edges = []
    for plc in PLCS:
        nodes.append({"id": plc, "label": f"{plc}\\n{NODE_IPS[plc]}",
                      "shape": "image", "image": ICON_PLC, "size": 30})
        edges.append({"id": f"link-{plc}", "from": plc, "to": "switch",
                      "color": {"color": "#9aa5b1"}, "width": 1})
    edges.append({"id": "link-attacker", "from": "attacker", "to": "switch",
                  "color": {"color": "#9aa5b1"}, "width": 1})
    edges.append({"id": "link-scada", "from": "scada", "to": "switch",
                  "color": {"color": "#9aa5b1"}, "width": 1})
    edges.append({"id": "link-ids", "from": "ids", "to": "switch",
                  "color": {"color": "#9aa5b1"}, "width": 1, "dashes": True})
    return nodes, edges


def main():
    nodes, edges = build_base_nodes_edges()

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ASCEND-PG Live Testbed View</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/10.1.0/standalone/umd/vis-network.min.js"></script>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 0; background: #f4f6f8; color: #1f2933; }}
  h1 {{ font-size: 18px; padding: 14px 20px; margin: 0; background: #1f2933; color: #f4f6f8; }}
  #status {{ font-size: 12px; color: #9aa5b1; padding: 0 20px 10px; }}
  #network {{ width: 100%; height: 480px; border-bottom: 1px solid #d0d7de; background: #ffffff; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 6px 12px; border-bottom: 1px solid #e1e5ea; }}
  th {{ background: #eef1f4; position: sticky; top: 0; }}
  #logwrap {{ max-height: 300px; overflow-y: auto; }}
</style>
</head>
<body>
<h1>ASCEND-PG Testbed — Live View</h1>
<div id="status">polling every 3s...</div>
<div id="network"></div>
<div id="logwrap">
<table>
  <thead><tr><th>Timestamp</th><th>Source</th><th>Stage</th><th>Technique</th><th>Detail</th></tr></thead>
  <tbody id="log-tbody"></tbody>
</table>
</div>
<script>
  var nodes = new vis.DataSet({json.dumps(nodes)});
  var edges = new vis.DataSet({json.dumps(edges)});
  var container = document.getElementById('network');
  var data = {{ nodes: nodes, edges: edges }};
  var options = {{
    physics: {{ enabled: true, stabilization: {{ iterations: 80 }} }},
    interaction: {{ zoomView: true, dragView: true }},
    nodes: {{ font: {{ size: 12, color: '#1f2933' }} }},
    edges: {{ smooth: {{ type: 'continuous' }} }}
  }};
  var network = new vis.Network(container, data, options);

  function fetchJson(path) {{
    return fetch(path, {{ cache: 'no-store' }})
      .then(function(r) {{ return r.ok ? r.json() : null; }})
      .catch(function() {{ return null; }});
  }}

  function updateGraph(report) {{
    ['active', 'active-ids'].forEach(function(id) {{
      if (edges.get(id)) edges.remove(id);
    }});

    if (!report || !report.steps || report.steps.length === 0) return;
    var last = report.steps[report.steps.length - 1];
    if (last.name !== 'recon' && last.name !== 'fdi_attack' && last.name !== 'dos_attack') return;

    var detected = last.detected;
    var color = detected ? '#2d5a4a' : '#8a3a2a';
    var label = last.techniques.join('+') + ' - ' + (detected ? 'DETECTED' : 'NOT DETECTED');

    edges.add({{ id: 'active', from: 'attacker', to: 'plc1', color: {{ color: color }},
                width: 4, label: label, font: {{ size: 11, color: color }} }});
    if (detected) {{
      edges.add({{ id: 'active-ids', from: 'switch', to: 'ids',
                  color: {{ color: color }}, width: 3 }});
    }}
  }}

  function updateLogTable(events, report) {{
    var rows = [];
    (events || []).forEach(function(ev) {{
      rows.push([ev.timestamp || '', 'attacker', ev.stage || '', ev.technique || '', ev.action || '']);
    }});
    if (report && report.steps) {{
      report.steps.forEach(function(step) {{
        var verdict = step.detected ? 'DETECTED' : 'NOT DETECTED';
        rows.push([step.end, 'suricata', step.name, step.techniques.join('+'), verdict]);
      }});
    }}
    rows.sort(function(a, b) {{ return (a[0] || '').localeCompare(b[0] || ''); }});
    rows = rows.slice(-25);

    var tbody = document.getElementById('log-tbody');
    tbody.innerHTML = rows.map(function(r) {{
      return '<tr><td>' + r.join('</td><td>') + '</td></tr>';
    }}).join('');
  }}

  function fetchAndUpdate() {{
    Promise.all([fetchJson('log_store.json'), fetchJson('cycle_report.json')])
      .then(function(results) {{
        var events = results[0];
        var report = results[1];
        var ok = events !== null || report !== null;
        document.getElementById('status').textContent =
          ok ? ('last updated ' + new Date().toLocaleTimeString())
             : 'waiting for log_store.json / cycle_report.json (serve via http.server, not file://)';
        updateGraph(report);
        updateNormalTraffic(events);
        updateLogTable(events, report);
      }});
  }}

  function updateNormalTraffic(events) {{
    var now = Date.now();
    var recentTargets = {{}};
    (events || []).forEach(function(ev) {{
      if (ev.stage === 'normal_traffic' && ev.target) {{
        var ts = new Date(ev.timestamp).getTime();
        if (now - ts < 5000) recentTargets[ev.target] = true;
      }}
    }});
    var ipToId = {{'10.0.0.1':'plc1','10.0.0.2':'plc2','10.0.0.3':'plc3','10.0.0.4':'plc4','10.0.0.5':'plc5'}};
    var anyRecent = Object.keys(recentTargets).length > 0;
    edges.update({{id:'link-scada', color:{{color: anyRecent ? '#3a6ea5' : '#9aa5b1'}}, width: anyRecent?2:1}});
    Object.keys(ipToId).forEach(function(ip){{
      var id = 'link-' + ipToId[ip];
      var active = recentTargets[ip];
      edges.update({{id:id, color:{{color: active ? '#3a6ea5' : '#9aa5b1'}}, width: active?2:1}});
    }});
  }}

  fetchAndUpdate();
  setInterval(fetchAndUpdate, 3000);
</script>
</body>
</html>
"""
    OUTPUT_HTML.write_text(html)
    print(f"[build_diagram] wrote {OUTPUT_HTML} -- serve with:")
    print(f"  python3 -m http.server 8000")
    print(f"  then open http://localhost:8000/diagram.html")


if __name__ == "__main__":
    main()
