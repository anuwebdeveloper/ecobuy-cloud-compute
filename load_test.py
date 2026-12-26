import argparse
import concurrent.futures
import json
import statistics
import time
import urllib.error
import urllib.request


def hit_url(url, timeout=15):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            status = resp.status
            resp.read()
    except urllib.error.HTTPError as err:
        status = err.code
    except Exception:
        status = 0
    return status, (time.perf_counter() - t0) * 1000.0


def main():
    parser = argparse.ArgumentParser(description="EcoBuy ALB load simulator")
    parser.add_argument("--url", required=True, help="ALB URL, e.g. http://ecobuy-alb-123.ap-south-1.elb.amazonaws.com")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--stress", action="store_true", help="Hit /api/stress?seconds=15 to spike CPU")
    parser.add_argument("--out", default="test_results.json")
    args = parser.parse_args()

    target = args.url.rstrip("/") + ("/api/stress?seconds=15" if args.stress else "/health")
    started = time.perf_counter()

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(lambda _: hit_url(target, timeout=30), range(args.requests)))

    elapsed = time.perf_counter() - started
    latencies = [ms for code, ms in results if 200 <= code < 400]
    ok_count = len(latencies)
    err_count = len(results) - ok_count

    sorted_lat = sorted(latencies)
    p95 = sorted_lat[int(0.95 * (len(sorted_lat) - 1))] if sorted_lat else 0

    summary = {
        "target": target,
        "total_requests": args.requests,
        "concurrency": args.concurrency,
        "successful": ok_count,
        "errors": err_count,
        "error_rate_percent": round((err_count / args.requests) * 100, 2) if args.requests else 0,
        "avg_latency_ms": round(statistics.mean(latencies), 2) if latencies else 0,
        "p95_latency_ms": round(p95, 2),
        "max_latency_ms": round(max(latencies), 2) if latencies else 0,
        "throughput_req_per_sec": round(args.requests / elapsed, 2) if elapsed else 0,
    }

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()