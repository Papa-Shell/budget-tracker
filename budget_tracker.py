import json
import os
import sys
from datetime import datetime

def get_storage_directory():
    """Detects environment (WSL2 vs Termux vs Standard) and sets target directory."""
    # 1. Check for WSL2 with Windows user 'Me'
    wsl_docs_me = "/mnt/c/Users/Me/Documents/BudgetTracker"
    if os.path.exists("/mnt/c/Users/Me/Documents"):
        return wsl_docs_me

    # 2. Check for general WSL mount if username differs
    wsl_mount = "/mnt/c/Users"
    if os.path.exists(wsl_mount):
        # Fallback to current windows user if found
        users = [u for u in os.listdir(wsl_mount) if u not in ["Public", "Default", "Default User", "All Users"]]
        if users:
            return f"/mnt/c/Users/{users[0]}/Documents/BudgetTracker"

    # 3. Check for Termux / Android Storage
    termux_docs = os.path.expanduser("~/storage/shared/Documents/BudgetTracker")
    if os.path.exists(os.path.expanduser("~/storage/shared/Documents")):
        return termux_docs

    termux_shared = os.path.expanduser("~/storage/shared/BudgetTracker")
    if os.path.exists(os.path.expanduser("~/storage/shared")):
        return termux_shared

    # 4. Standard Linux / Desktop Fallback
    return os.path.expanduser("~/Documents/BudgetTracker")

EXPORT_DIR = get_storage_directory()
os.makedirs(EXPORT_DIR, exist_ok=True)

DATA_FILE = os.path.join(EXPORT_DIR, "budget_data.json")
LOG_FILE = os.path.join(EXPORT_DIR, "budget_status.md")

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {
        "current_week": {
            "income": 0.0,
            "allocated": {"needs": 0.0, "wants": 0.0, "savings": 0.0},
            "spent": {"needs": 0.0, "wants": 0.0, "savings": 0.0},
            "transactions": []
        },
        "wants_bank": 0.0
    }

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)
    export_readable_log(data)

def export_readable_log(data):
    cw = data.get("current_week", {})
    if cw.get("income", 0) == 0:
        return

    now_str = datetime.now().strftime("%Y-%m-%d %I:%M %p")
    wants_left_this_week = max(0.0, cw["allocated"]["wants"] - cw["spent"]["wants"])
    total_wants_available = wants_left_this_week + data["wants_bank"]

    lines = []
    lines.append("# Weekly 50/30/20 Budget Status\n")
    lines.append(f"**Last Updated:** {now_str}  ")
    lines.append(f"**Weekly Income:** ${cw['income']:.2f}\n")
    lines.append("## Category Balances\n")
    lines.append("| Category | Target (Split) | Spent | Remaining |")
    lines.append("| :--- | :--- | :--- | :--- |")

    cat_names = [
        ("Needs (50%)", "needs"),
        ("Wants (30%)", "wants"),
        ("Savings / Investing (20%)", "savings")
    ]

    for label, key in cat_names:
        alloc = cw["allocated"][key]
        spent = cw["spent"][key]
        rem = alloc - spent
        rem_str = f"${rem:.2f}" if rem >= 0 else f"-${abs(rem):.2f} (OVER)"
        lines.append(f"| **{label}** | ${alloc:.2f} | ${spent:.2f} | {rem_str} |")

    lines.append("\n## Wants & Rollover Bank\n")
    lines.append(f"* **This Week's Remaining Wants:** ${wants_left_this_week:.2f}")
    lines.append(f"* **Accumulated Wants Bank:** ${data['wants_bank']:.2f}")
    lines.append(f"* **Total Wants Buying Power:** **${total_wants_available:.2f}**\n")

    lines.append("## Recent Transactions\n")
    if not cw["transactions"]:
        lines.append("_No purchases recorded for this week yet._\n")
    else:
        lines.append("| Date & Time | Category | Description | Amount |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for tx in reversed(cw["transactions"]):
            lines.append(f"| {tx['timestamp']} | {tx['category'].capitalize()} | {tx['description']} | ${tx['amount']:.2f} |")
        lines.append("")

    with open(LOG_FILE, "w") as f:
        f.write("\n".join(lines))

def start_new_week(data):
    current = data.get("current_week", {})
    if current.get("income", 0) > 0:
        allocated_wants = current["allocated"].get("wants", 0.0)
        spent_wants = current["spent"].get("wants", 0.0)
        leftover_wants = max(0.0, allocated_wants - spent_wants)
        data["wants_bank"] += leftover_wants
        print(f"\n[+] Week closed! Rolled over ${leftover_wants:.2f} into your Wants Bank.")
        print(f"[+] Total Wants Bank Balance: ${data['wants_bank']:.2f}")

    while True:
        try:
            income_input = input("\nEnter this week's take-home pay (e.g. 650): $").strip()
            income = float(income_input)
            if income <= 0:
                print("Please enter an amount greater than 0.")
                continue
            break
        except ValueError:
            print("Invalid number. Try again.")

    data["current_week"] = {
        "income": income,
        "allocated": {
            "needs": income * 0.50,
            "wants": income * 0.30,
            "savings": income * 0.20
        },
        "spent": {"needs": 0.0, "wants": 0.0, "savings": 0.0},
        "transactions": []
    }
    save_data(data)
    print(f"\n[✓] Budget allocated: Needs (50%) = ${data['current_week']['allocated']['needs']:.2f} | "
          f"Wants (30%) = ${data['current_week']['allocated']['wants']:.2f} | "
          f"Savings/Investing (20%) = ${data['current_week']['allocated']['savings']:.2f}")
    print(f"[✓] Synced data to: {EXPORT_DIR}")

def log_purchase(data):
    cw = data.get("current_week", {})
    if cw.get("income", 0) == 0:
        print("\n[!] Please start a new week first (Option 1).")
        return

    print("\nSelect Category:")
    print("  [1] Need (Housing, bills, groceries, gas, essentials)")
    print("  [2] Want (Dining out, hobby, gear, personal)")
    print("  [3] Savings / Investing (Robinhood, emergency fund, debt)")
    
    cat_map = {"1": "needs", "2": "wants", "3": "savings"}
    choice = input("Choice (1-3): ").strip()
    
    if choice not in cat_map:
        print("[!] Invalid category selection.")
        return
    
    category = cat_map[choice]
    description = input("Item description / note: ").strip()
    
    while True:
        try:
            amount = float(input("Amount: $").strip())
            if amount <= 0:
                print("Amount must be greater than 0.")
                continue
            break
        except ValueError:
            print("Invalid number.")

    cw["spent"][category] += amount
    cw["transactions"].append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %I:%M %p"),
        "category": category,
        "description": description,
        "amount": amount
    })
    save_data(data)
    print(f"\n[✓] Logged ${amount:.2f} under {category.capitalize()} ({description}).")
    print(f"[✓] Saved to {EXPORT_DIR}")

def show_summary(data):
    cw = data.get("current_week", {})
    if cw.get("income", 0) == 0:
        print("\n[!] No active week found. Start a new week to view balances.")
        return

    print("\n" + "="*50)
    print(f"       WEEKLY 50/30/20 BUDGET SUMMARY")
    print(f"       Total Pay: ${cw['income']:.2f}")
    print("="*50)

    categories = [
        ("Needs (50%)", "needs"),
        ("Wants (30%)", "wants"),
        ("Savings/Invest (20%)", "savings")
    ]

    for label, key in categories:
        alloc = cw["allocated"][key]
        spent = cw["spent"][key]
        rem = alloc - spent
        status = "Remaining" if rem >= 0 else "OVER BY"
        print(f"{label:<22} | Budget: ${alloc:7.2f} | Spent: ${spent:7.2f} | {status}: ${abs(rem):7.2f}")

    print("-" * 50)
    wants_left_this_week = max(0.0, cw["allocated"]["wants"] - cw["spent"]["wants"])
    total_wants_available = wants_left_this_week + data["wants_bank"]
    
    print(f"Leftover Wants (This Week):   ${wants_left_this_week:.2f}")
    print(f"Accumulated Wants Bank:       ${data['wants_bank']:.2f}")
    print(f"TOTAL Wants Buying Power:     ${total_wants_available:.2f}")
    print("="*50)

def main():
    data = load_data()
    print(f"[Active Storage Directory: {EXPORT_DIR}]")
    while True:
        print("\n--- BUDGET TRACKER ---")
        print("1. Start New Week (Rolls leftover wants to bank)")
        print("2. Log a Purchase / Deposit")
        print("3. View Budget Status & Wants Bank")
        print("4. Reload Data from Disk")
        print("5. Exit")
        
        choice = input("Select an option (1-5): ").strip()
        if choice == "1":
            start_new_week(data)
        elif choice == "2":
            log_purchase(data)
        elif choice == "3":
            show_summary(data)
        elif choice == "4":
            data = load_data()
            print("[✓] Reloaded latest data from storage.")
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid option. Please choose 1-5.")

if __name__ == "__main__":
    main()
