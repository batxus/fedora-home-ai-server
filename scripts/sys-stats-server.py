#!/usr/bin/env python3
import glob
import http.server
import json
import os
import subprocess
import time

prev_stats = None

def read_proc_stat():
    res = {}
    with open("/proc/stat", "r") as f:
        for line in f:
            if line.startswith("cpu"):
                parts = line.split()
                name = parts[0]
                vals = [int(x) for x in parts[1:8]]
                idle = vals[3] + vals[4]
                total = sum(vals)
                res[name] = (idle, total)
    return res

def get_cpu_pct():
    global prev_stats
    cur = read_proc_stat()
    if prev_stats is None:
        prev_stats = cur
        time.sleep(0.15)
        cur = read_proc_stat()
    out = {}
    for k, (idle2, tot2) in cur.items():
        idle1, tot1 = prev_stats.get(k, (idle2, tot2))
        dt = tot2 - tot1
        di = idle2 - idle1
        pct = round(100.0 * (dt - di) / dt, 1) if dt > 0 else 0.0
        out[k] = pct
    prev_stats = cur
    return out

def get_temp():
    for hw in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            with open(os.path.join(hw, "name")) as f:
                if f.read().strip() == "coretemp":
                    with open(os.path.join(hw, "temp1_input")) as tf:
                        return round(int(tf.read().strip()) / 1000.0, 1)
        except Exception:
            pass
    return None

def get_freq_mhz():
    freqs = []
    with open("/proc/cpuinfo") as f:
        for line in f:
            if line.startswith("cpu MHz"):
                freqs.append(float(line.split(":")[1].strip()))
    return round(sum(freqs) / len(freqs), 0) if freqs else 0

def get_mem():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            info[k] = int(v.strip().split()[0])
    total = info["MemTotal"] / 1048576.0
    avail = info["MemAvailable"] / 1048576.0
    used = total - avail
    return round(used, 2), round(total, 2), round(100.0 * used / total, 1)

def get_llama_proc():
    try:
        out = subprocess.check_output(["ps", "-C", "llama-server", "-o", "%cpu=,rss="], text=True).strip()
        if out:
            line = out.splitlines()[0].split()
            return float(line[0]), round(int(line[1]) / 1048576.0, 2)
    except Exception:
        pass
    return 0.0, 0.0

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        cpu = get_cpu_pct()
        cores = [cpu[k] for k in sorted(cpu.keys()) if k != "cpu"]
        mem_used, mem_total, mem_pct = get_mem()
        llama_cpu, llama_mem = get_llama_proc()
        with open("/proc/loadavg") as f:
            load1, load5, load15 = f.read().split()[:3]
        payload = {
            "cpu_total": cpu.get("cpu", 0.0),
            "cpu_cores": cores,
            "freq_mhz": get_freq_mhz(),
            "temp_c": get_temp(),
            "mem_used_gb": mem_used,
            "mem_total_gb": mem_total,
            "mem_pct": mem_pct,
            "load": [load1, load5, load15],
            "llama_cpu_pct": llama_cpu,
            "llama_mem_gb": llama_mem,
        }
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass

if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", 9100), Handler).serve_forever()
