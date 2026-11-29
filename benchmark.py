"""
CPU and memory workload experiment
Research: How do CPU-intensive and memory-intensive background workloads
affect the execution time of a foreground task?

Requirements:
    py -m pip install numpy psutil

Run:
    py benchmark.py

The script runs 10 trials in each condition and writes:
    results/raw_results.csv
    results/summary.csv

Note: the memory-copy workload also consumes CPU; it is a memory-traffic-intensive
workload, not a perfectly isolated measurement of RAM bandwidth.
"""

import csv
import multiprocessing as mp
import os
import platform
import statistics
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import psutil

TRIALS_PER_CONDITION = 10
ARRAY_SIZE = 1_000_000
FOREGROUND_REPEATS = 20
MEMORY_ARRAY_SIZE = 8_000_000  # approximately 64 MB per float64 array


def cpu_worker(stop_event):
    """Keep a CPU core busy until told to stop."""
    value = 1
    while not stop_event.is_set():
        for i in range(20_000):
            value = (value * 1664525 + 1013904223 + i) & 0xFFFFFFFF


def memory_worker(stop_event):
    """Repeatedly copy a large array to generate memory traffic."""
    source = np.ones(MEMORY_ARRAY_SIZE, dtype=np.float64)
    destination = np.empty_like(source)
    while not stop_event.is_set():
        np.copyto(destination, source)


def foreground_task():
    """The task whose elapsed execution time is measured."""
    a = np.linspace(0.0, 1.0, ARRAY_SIZE, dtype=np.float64)
    b = np.linspace(1.0, 2.0, ARRAY_SIZE, dtype=np.float64)
    result = None
    for _ in range(FOREGROUND_REPEATS):
        result = a * b + a
    # Use the result so the calculation has a clear, observable output.
    return float(result[-1])


def start_background(condition):
    stop_event = mp.Event()
    processes = []

    if condition in ("B_CPU", "D_COMBINED"):
        # Two workers create substantial CPU contention on this 4-core CPU.
        for _ in range(2):
            p = mp.Process(target=cpu_worker, args=(stop_event,))
            p.start()
            processes.append(p)

    if condition in ("C_MEMORY", "D_COMBINED"):
        p = mp.Process(target=memory_worker, args=(stop_event,))
        p.start()
        processes.append(p)

    # Allow background workers a moment to begin.
    if processes:
        time.sleep(1.0)

    return stop_event, processes


def stop_background(stop_event, processes):
    stop_event.set()
    for process in processes:
        process.join(timeout=5)
        if process.is_alive():
            process.terminate()
            process.join(timeout=2)


def main():
    mp.freeze_support()
    output_dir = Path("results")
    output_dir.mkdir(exist_ok=True)
    raw_path = output_dir / "raw_results.csv"
    summary_path = output_dir / "summary.csv"

    conditions = [
        ("A_BASELINE", "No added background workload"),
        ("B_CPU", "CPU-intensive background workload"),
        ("C_MEMORY", "Memory-copy background workload"),
        ("D_COMBINED", "CPU and memory-copy workloads together"),
    ]

    print("CPU and memory workload experiment")
    print("----------------------------------")
    print(f"Python: {platform.python_version()}")
    print(f"OS: {platform.platform()}")
    print(f"Logical CPU count: {os.cpu_count()}")
    print(f"RAM installed (approx. GB): {psutil.virtual_memory().total / (1024**3):.1f}")
    print(f"Trials per condition: {TRIALS_PER_CONDITION}")
    print("Keep the laptop plugged in and avoid using other heavy applications.")
    print("The script will now run all four conditions automatically.\n")

    rows = []
    # A brief warm-up helps reduce first-use effects.
    foreground_task()

    for condition, description in conditions:
        print(f"\n{condition}: {description}")
        for trial in range(1, TRIALS_PER_CONDITION + 1):
            stop_event = None
            processes = []
            try:
                if condition != "A_BASELINE":
                    stop_event, processes = start_background(condition)
                else:
                    time.sleep(1.0)

                # Supplementary snapshots, not a precise measure of total load.
                cpu_percent_before = psutil.cpu_percent(interval=0.5)
                memory_used_before_gb = (
                    psutil.virtual_memory().used / (1024**3)
                )

                start = time.perf_counter()
                checksum = foreground_task()
                elapsed = time.perf_counter() - start

                cpu_percent_after = psutil.cpu_percent(interval=0.5)
                memory_used_after_gb = (
                    psutil.virtual_memory().used / (1024**3)
                )

                row = {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "condition": condition,
                    "trial": trial,
                    "foreground_time_seconds": round(elapsed, 6),
                    "cpu_percent_before": round(cpu_percent_before, 2),
                    "cpu_percent_after": round(cpu_percent_after, 2),
                    "memory_used_before_gb": round(memory_used_before_gb, 3),
                    "memory_used_after_gb": round(memory_used_after_gb, 3),
                    "checksum": round(checksum, 6),
                }
                rows.append(row)
                print(f"  Trial {trial:02d}/{TRIALS_PER_CONDITION}: "
                      f"{elapsed:.4f} seconds")
            finally:
                if stop_event is not None:
                    stop_background(stop_event, processes)

    fields = [
        "timestamp", "condition", "trial", "foreground_time_seconds",
        "cpu_percent_before", "cpu_percent_after",
        "memory_used_before_gb", "memory_used_after_gb", "checksum"
    ]
    with raw_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    summary_rows = []
    for condition, description in conditions:
        times = [
            row["foreground_time_seconds"]
            for row in rows if row["condition"] == condition
        ]
        summary_rows.append({
            "condition": condition,
            "description": description,
            "trials": len(times),
            "mean_seconds": round(statistics.mean(times), 6),
            "standard_deviation_seconds": (
                round(statistics.stdev(times), 6) if len(times) > 1 else 0
            ),
            "min_seconds": round(min(times), 6),
            "max_seconds": round(max(times), 6),
        })

    baseline_mean = next(
        item["mean_seconds"] for item in summary_rows
        if item["condition"] == "A_BASELINE"
    )
    for item in summary_rows:
        item["slowdown_percent_vs_baseline"] = round(
            (item["mean_seconds"] - baseline_mean) / baseline_mean * 100, 2
        ) if baseline_mean else 0

    with summary_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\nFinished!")
    print(f"Raw trial data: {raw_path.resolve()}")
    print(f"Summary data:   {summary_path.resolve()}")
    print("\nImportant: keep both CSV files unchanged for your research evidence.")


if __name__ == "__main__":
    main()
