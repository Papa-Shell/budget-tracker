cat << 'EOF' > README.md
# 50/30/20 Decentralized Budget Tracker

A lightweight, terminal-based personal finance utility built in Python with a zero-cloud, peer-to-peer sync pipeline.

## Overview
This utility automates personal budgeting based on the **50/30/20 rule**:
- **50% Needs:** Essential recurring costs and obligations.
- **30% Wants:** Discretionary weekly spending.
- **20% Savings / Investing:** Wealth accumulation and savings goals.

### Key Features
- **Dynamic Wants Bank:** Unused allocations in the weekly "Wants" budget automatically roll over into a persistent reserve bank rather than resetting.
- **Automated Markdown Reports:** Generates formatted markdown tables for quick review across mobile and desktop environments.
- **Offline & Decentralized:** Operates purely on local JSON/Markdown without external database or cloud dependencies.

---

## Multi-Device Sync Pipeline
This project is configured for seamless peer-to-peer synchronization across desktop and mobile without third-party cloud servers:

* **Desktop (WSL2 / Windows):** Native Syncthing core service with local Web GUI management (`http://127.0.0.1:8384`).
* **Mobile (Android):** Powered by **[Syncthing-Fork](https://github.com/Catfriend1/syncthing-android)** (available via F-Droid and GitHub).

### Why Syncthing-Fork?
Syncthing-Fork provides enhanced Android storage integration, granular background execution triggers (e.g., Wi-Fi only, charging only), and active battery optimization handling for reliable local-first synchronization.

---

## Usage

Run the interactive CLI from your terminal:

```bash
python3 budget_tracker.py
