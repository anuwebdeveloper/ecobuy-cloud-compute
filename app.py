import csv
import json
import math
import os
import socket
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request

try:
    import psutil
except ImportError:
    psutil = None

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

PRODUCTS = [
    {"id": 1, "name": "Insulated Steel Bottle (750 ml)", "price_inr": 699, "tag": "Bestseller"},
    {"id": 2, "name": "Bamboo Desk Organiser", "price_inr": 899, "tag": "Eco Choice"},
    {"id": 3, "name": "Solar Study Desk Lamp", "price_inr": 1299, "tag": "Flash Deal"},
    {"id": 4, "name": "Organic Cotton Tote Bag", "price_inr": 349, "tag": "Zero Waste"},
]


def get_ec2_metadata():
    """Fetch EC2 instance ID and AZ using IMDSv2 with safe local fallback."""
    info = {"instance_id": socket.gethostname(), "az": "local-dev"}
    try:
        token_req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
            method="PUT",
        )
        with urllib.request.urlopen(token_req, timeout=0.3) as resp:
            token = resp.read().decode("utf-8")

        for key, path in [
            ("instance_id", "instance-id"),
            ("az", "placement/availability-zone"),
        ]:
            meta_req = urllib.request.Request(
                f"http://169.254.169.254/latest/meta-data/{path}",
                headers={"X-aws-ec2-metadata-token": token},
            )
            with urllib.request.urlopen(meta_req, timeout=0.3) as resp:
                info[key] = resp.read().decode("utf-8")
    except Exception:
        pass
    return info


def get_live_system_stats():
    if psutil:
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": psutil.virtual_memory().percent,
        }
    return {"cpu_percent": 0.0, "memory_percent": 0.0}


def load_traffic_csv():
    path = DATA_DIR / "ecommerce_traffic.csv"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_metrics_json():
    path = DATA_DIR / "system_metrics.json"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


PAGE_TEMPLATE = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>EcoBuy — Auto-Scaling Storefront</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen">
  <header class="bg-emerald-700 text-white shadow">
    <div class="max-w-5xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold">EcoBuy Flash Sale</h1>
        <p class="text-emerald-100 text-xs">Scalable AWS Compute Prototype (ALB + ASG + CloudWatch)</p>
      </div>
      <div class="flex items-center gap-3 text-sm">
        <span class="bg-emerald-800 px-3 py-1 rounded-full">
          Node: <strong>{{ meta.instance_id }}</strong> ({{ meta.az }})
        </span>
        <span class="bg-amber-400 text-slate-900 font-semibold px-3 py-1 rounded-full">
          Cart: <span id="cartCount">0</span>
        </span>
      </div>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 py-6 space-y-6">
    <section class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="bg-white p-4 rounded-xl shadow-sm border">
        <p class="text-xs text-slate-500">Live CPU Usage</p>
        <p class="text-2xl font-bold text-emerald-700" id="cpuVal">{{ stats.cpu_percent }}%</p>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border">
        <p class="text-xs text-slate-500">Live Memory Usage</p>
        <p class="text-2xl font-bold text-emerald-700" id="memVal">{{ stats.memory_percent }}%</p>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border">
        <p class="text-xs text-slate-500">Peak Traffic (CSV)</p>
        <p class="text-2xl font-bold text-slate-800">{{ peak_users }} users</p>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border">
        <p class="text-xs text-slate-500">Health Status</p>
        <p class="text-2xl font-bold text-green-600">Healthy</p>
      </div>
    </section>

    <section>
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-lg font-semibold">Featured Eco Products</h2>
        <button onclick="triggerStress()" class="text-xs bg-rose-600 hover:bg-rose-700 text-white px-3 py-1.5 rounded-lg">
          Run 10s CPU Stress Test
        </button>
      </div>
      <p id="stressMsg" class="text-xs text-slate-500 mb-2 hidden"></p>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
        {% for p in products %}
        <div class="bg-white p-4 rounded-xl shadow-sm border flex flex-col justify-between">
          <div>
            <span class="text-[11px] font-medium bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded">{{ p.tag }}</span>
            <h3 class="font-semibold mt-2 text-sm">{{ p.name }}</h3>
            <p class="text-slate-600 mt-1 font-bold">&#8377;{{ p.price_inr }}</p>
          </div>
          <button onclick="addToCart()" class="mt-4 w-full bg-emerald-600 hover:bg-emerald-700 text-white text-sm py-1.5 rounded-lg">
            Add to Cart
          </button>
        </div>
        {% endfor %}
      </div>
    </section>

    <section class="bg-white p-4 rounded-xl shadow-sm border overflow-x-auto">
      <h2 class="text-base font-semibold mb-3">Simulated Scaling Outcomes (system_metrics.json)</h2>
      <table class="w-full text-xs text-left border-collapse">
        <thead>
          <tr class="border-b bg-slate-100 text-slate-600">
            <th class="p-2">Phase</th>
            <th class="p-2">EC2s</th>
            <th class="p-2">Avg CPU</th>
            <th class="p-2">Avg RAM</th>
            <th class="p-2">Avg Latency</th>
            <th class="p-2">Event</th>
          </tr>
        </thead>
        <tbody>
          {% for row in metrics %}
          <tr class="border-b last:border-0">
            <td class="p-2 font-medium">{{ row.phase }}</td>
            <td class="p-2">{{ row.active_instances }}</td>
            <td class="p-2">{{ row.avg_cpu_percent }}%</td>
            <td class="p-2">{{ row.avg_memory_percent }}%</td>
            <td class="p-2">{{ row.avg_response_time_ms }} ms</td>
            <td class="p-2 text-slate-600">{{ row.scaling_event }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </section>
  </main>

  <script>
    let cart = 0;
    function addToCart() {
      cart += 1;
      document.getElementById("cartCount").textContent = cart;
    }
    async function triggerStress() {
      const msg = document.getElementById("stressMsg");
      msg.classList.remove("hidden");
      msg.textContent = "Generating 10s CPU load on current EC2 node...";
      try {
        const res = await fetch("/api/stress?seconds=10");
        const data = await res.json();
        msg.textContent = `Done on ${data.instance_id} in ${data.elapsed_seconds}s.`;
        const m = await fetch("/api/metrics").then(r => r.json());
        document.getElementById("cpuVal").textContent = m.live.cpu_percent + "%";
        document.getElementById("memVal").textContent = m.live.memory_percent + "%";
      } catch (e) {
        msg.textContent = "Stress request failed: " + e;
      }
    }
  </script>
</body>
</html>
"""


@app.route("/")
def home():
    meta = get_ec2_metadata()
    stats = get_live_system_stats()
    traffic = load_traffic_csv()
    metrics = load_metrics_json()
    peak_users = max((int(r["concurrent_users"]) for r in traffic), default=0)
    return render_template_string(
        PAGE_TEMPLATE,
        meta=meta,
        stats=stats,
        products=PRODUCTS,
        peak_users=peak_users,
        metrics=metrics,
    )


@app.route("/health")
def health():
    meta = get_ec2_metadata()
    return jsonify({
        "status": "healthy",
        "instance_id": meta["instance_id"],
        "az": meta["az"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }), 200


@app.route("/api/products")
def api_products():
    return jsonify({"items": PRODUCTS})


@app.route("/api/traffic")
def api_traffic():
    return jsonify({"records": load_traffic_csv()})


@app.route("/api/metrics")
def api_metrics():
    return jsonify({
        "node": get_ec2_metadata(),
        "live": get_live_system_stats(),
        "simulated_snapshots": load_metrics_json(),
    })


@app.route("/api/stress")
def api_stress():
    seconds = min(max(int(request.args.get("seconds", 10)), 1), 60)
    start = time.time()
    acc = 0.0
    while time.time() - start < seconds:
        for i in range(1, 5000):
            acc += math.sqrt(i * 1.2345)
    meta = get_ec2_metadata()
    return jsonify({
        "instance_id": meta["instance_id"],
        "az": meta["az"],
        "elapsed_seconds": round(time.time() - start, 2),
        "checksum": round(acc % 100, 2),
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=False)