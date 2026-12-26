#!/usr/bin/env python3
"""Outreach Autopilot CLI: Live Stack Health Monitor, SQLite Lead CRM & Mac Clipboard Pitch Generator."""
from __future__ import annotations

import argparse
import sqlite3
import ssl
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "outreach_crm.db"

LIVE_ENDPOINTS = [
    ("EvalGate Sandbox (Streamlit)", "https://evalgate-bwx8d5mfshftipqssteokj.streamlit.app/"),
    ("Portfolio (GitHub Pages)", "https://aryan-kasera-ai.netlify.app/"),
    ("Ask the Repo (Streamlit)", "https://aryan-ask-the-repo.streamlit.app/"),
    ("Signal Desk (Streamlit)", "https://promptwaves-2026-mmnpxmy64hjmavzwpqlzzs.streamlit.app/"),
    ("AI Content Extractor (Streamlit)", "https://aryan-yt-analyzer-2026.streamlit.app/"),
]

SEED_LEADS = [
    ("Samuel Colvin", "Pydantic", "Accepted 1st-Degree", "Send v3.0.0 MCP + AST RAG follow-up"),
    ("Bob van Luijt", "Weaviate", "Accepted 1st-Degree", "Send v3.0.0 Qdrant/pgvector RRF follow-up"),
    ("Beerud Sheth", "Gupshup", "Accepted 1st-Degree", "Send v3.0.0 FastAPI + LangGraph follow-up"),
    ("Ranjan Kumar", "Entropik", "Accepted 1st-Degree", "Send v3.0.0 Multimodal Video RAG follow-up"),
    ("Abhishek Asawa", "Nurix AI", "Accepted 1st-Degree", "Send v3.0.0 Agent Guardrails follow-up"),
    ("Sagar Kava", "VideoSDK", "Accepted 1st-Degree", "Send v3.0.0 Real-Time Streaming follow-up"),
    ("Rudraksh Karpe", "Simplismart", "Accepted 1st-Degree", "Send v3.0.0 Low-Latency Inference follow-up"),
    ("Victor & Alisson", "Ailin1", "Inbound Team Review", "Wait for Careers inbox review; do not double-text"),
    ("Joeri Brons", "Agensi.io", "Inbound Creator", "2 skills live, 1 in review; check reply"),
    ("Basant Choudhary", "Fatcamel.ai", "Warm DM Sent", "Follow up if no reply in 4 days"),
]

def init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            founder TEXT NOT NULL,
            company TEXT NOT NULL UNIQUE,
            stage TEXT NOT NULL,
            next_action TEXT NOT NULL,
            updated_on TEXT NOT NULL
        )
        """
    )
    count = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    if count == 0:
        today = date.today().isoformat()
        conn.executemany(
            "INSERT INTO leads (founder, company, stage, next_action, updated_on) VALUES (?, ?, ?, ?, ?)",
            [(f, c, s, a, today) for f, c, s, a in SEED_LEADS],
        )
        conn.commit()
    return conn

def check_one(item: tuple[str, str]) -> tuple[str, int, float]:
    name, url = item
    t0 = time.perf_counter()
    res = subprocess.run(
        ["curl", "-s", "-L", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "15", url],
        capture_output=True,
        text=True,
    )
    code = int(res.stdout.strip()) if res.stdout.strip().isdigit() else 0
    ms = round((time.perf_counter() - t0) * 1000, 1)
    return name, code, ms

def cmd_health(_args: argparse.Namespace) -> None:
    print("\n=== Live Production Stack Health Check ===")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, code, ms in pool.map(check_one, LIVE_ENDPOINTS):
            badge = "ONLINE" if 200 <= code < 400 else "DOWN"
            print(f"[{badge}] {name:<32} | HTTP {code:<3} | {ms} ms")

def cmd_leads(args: argparse.Namespace) -> None:
    conn = init_db()
    if args.add:
        founder, company, stage, action = args.add
        conn.execute(
            "INSERT OR REPLACE INTO leads (founder, company, stage, next_action, updated_on) VALUES (?, ?, ?, ?, ?)",
            (founder, company, stage, action, date.today().isoformat()),
        )
        conn.commit()
        print(f"Saved lead: {founder} ({company}) -> {stage}")
    rows = conn.execute("SELECT id, founder, company, stage, next_action, updated_on FROM leads ORDER BY id").fetchall()
    print("\n=== Active Founder & Inbound Leads CRM ===")
    for r in rows:
        print(f"#{r[0]:02d} | {r[1]:<18} | {r[2]:<15} | {r[3]:<21} | {r[4]} ({r[5]})")

def cmd_pitch(args: argparse.Namespace) -> None:
    msg = (
        f"Hi {args.founder}, thanks for connecting! Really admire what you're building at {args.company}.\n\n"
        f"I build production Python + FastAPI + Qdrant/pgvector + LangGraph backends (v3.0.0) with Upstash Redis caching, "
        f"SSE streaming, deterministic guardrails, and 46+ automated Pytest CI checks:\n"
        f"• Ask the Repo (v3.0.0 Multi-Repo AST RAG & MCP Server, 71% retrieval): https://aryan-ask-the-repo.streamlit.app/\n"
        f"• Signal Desk (v3.0.0 Guarded LangGraph + Quant Screener): https://promptwaves-2026-mmnpxmy64hjmavzwpqlzzs.streamlit.app/\n"
        f"• Portfolio & Resume: https://aryan-kasera-ai.netlify.app/\n\n"
        f"Available 6–8 hrs/day async for a paid remote AI Engineering / Backend internship—happy to tackle a quick trial task!"
    )
    print("\n--- Generated Pitch ---\n" + msg + "\n-----------------------")
    try:
        subprocess.run(["pbcopy"], input=msg.encode("utf-8"), check=True)
        print("Copied full untruncated message to macOS clipboard (Cmd+V ready)!")
    except Exception:
        pass

def main() -> None:
    parser = argparse.ArgumentParser(description="Outreach Autopilot & Live Stack Monitor CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_health = sub.add_parser("health", help="Ping all live portfolio & Streamlit endpoints concurrently")
    p_health.set_defaults(func=cmd_health)

    p_leads = sub.add_parser("leads", help="View or add warm founder leads in SQLite CRM")
    p_leads.add_argument("--add", nargs=4, metavar=("FOUNDER", "COMPANY", "STAGE", "NEXT_ACTION"))
    p_leads.set_defaults(func=cmd_leads)

    p_pitch = sub.add_parser("pitch", help="Generate & copy untruncated v3.0.0 pitch to macOS clipboard")
    p_pitch.add_argument("--founder", required=True)
    p_pitch.add_argument("--company", required=True)
    p_pitch.set_defaults(func=cmd_pitch)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
