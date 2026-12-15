import yaml
import csv
import time
import os
import subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from netmiko import ConnectHandler

# 1. LOAD CONFIGURATION
with open("desired_state.yaml") as f:
    desired = yaml.safe_load(f)


with open("inventory.yaml") as f:

    inventory = yaml.safe_load(f)


devices = {}


for group in inventory["all"]["children"].values():

    devices.update(group["hosts"])


vars_inventory = inventory["all"]["vars"]


NPM = desired["npm_xyz"]

SYSLOG = desired["syslog_server"]


LOOPBACK = desired["router_policy"]["loopback"]

VLAN = desired["switch_policy"]["critical_vlan"]


POLL_INTERVAL = desired["guardian"]["poll_interval"]

MAX_HEAL_ATTEMPTS = desired["guardian"]["max_heal_attempts"]


PLAYBOOK = "deploy_golden.yaml"

CSV_FILE = "monitoring_log_077.csv"

REPORT_FILE = "incident_report_077.md"


# ==========================================

# 2. INCIDENT STATE

# ==========================================


incident = None

incident_counter = 0


# ==========================================

# 3. CONNECT DEVICE

# ==========================================


def connect_device(device_name):


    config = devices[device_name]


    params = {

        "device_type": "cisco_ios",

        "host": config["ansible_host"],

        "username": vars_inventory["ansible_user"],

        "password": vars_inventory["ansible_password"],

        "secret": vars_inventory["ansible_become_password"],

    }


    conn = ConnectHandler(**params)


    if not conn.check_enable_mode():

        conn.enable()


    return conn


# ==========================================

# 4. CHECK HOSTNAME

# ==========================================


def check_hostname(conn, device_name):


    expected = f"{device_name}-{NPM}"

    actual = conn.find_prompt().rstrip("#>").strip()


    return {

        "code": "GS-01",

        "item": "hostname",

        "expected": expected,

        "actual": actual,

        "status": "COMPLIANT" if actual == expected else "DRIFT"

    }


# ==========================================

# 5. CHECK SYSLOG

# ==========================================


def check_syslog(conn):


    expected = SYSLOG


    output = conn.send_command("show running-config")


    lines = [

        line.strip()

        for line in output.splitlines()

        if line.strip().startswith("logging host ")

    ]


    actual = "; ".join(lines) if lines else "missing"


    status = (

        "COMPLIANT"

        if any(expected in line for line in lines)

        else "DRIFT"

    )


    return {

        "code": "GS-02",

        "item": "syslog",

        "expected": expected,

        "actual": actual,

        "status": status

    }


# ==========================================

# 6. CHECK LOOPBACK

# ==========================================


def check_loopback(conn):


    output = conn.send_command(

        f"show running-config interface {LOOPBACK['name']}"

    )


    ip_ok = (

        f"ip address {LOOPBACK['ip']} {LOOPBACK['mask']}"

        in output

    )


    desc_ok = LOOPBACK["description"] in output


    shutdown = any(

        line.strip() == "shutdown"

        for line in output.splitlines()

    )


    actual = (

        f"IP={'OK' if ip_ok else 'missing'}, "

        f"description={'OK' if desc_ok else 'wrong'}, "

        f"interface={'down' if shutdown else 'up'}"

    )


    expected = (

        f"{LOOPBACK['ip']}/32 | "

        f"{LOOPBACK['description']} | up"

    )


    status = (

        "COMPLIANT"

        if ip_ok and desc_ok and not shutdown

        else "DRIFT"

    )


    return {

        "code": "GS-03",

        "item": LOOPBACK["name"],

        "expected": expected,

        "actual": actual,

        "status": status

    }


# ==========================================

# 7. CHECK VLAN

# ==========================================


def check_vlan(conn):


    expected = f"{VLAN['id']}:{VLAN['name']}"


    output = conn.send_command("show vlan brief")


    actual = "missing"


    for line in output.splitlines():


        parts = line.split()


        if len(parts) >= 2 and parts[0] == str(VLAN["id"]):


            actual = f"{parts[0]}:{parts[1]}"

            break


    return {

        "code": "GS-04",

        "item": "critical_vlan",

        "expected": expected,

        "actual": actual,

        "status": "COMPLIANT" if actual == expected else "DRIFT"

    }


# ==========================================

# 8. POLL ONE DEVICE

# ==========================================


def poll_device(device_name):


    results = []

    conn = None


    try:


        conn = connect_device(device_name)


        results.append(

            check_hostname(conn, device_name)

        )


        results.append(

            check_syslog(conn)

        )


        if device_name == "R1":


            results.append(

                check_loopback(conn)

            )


        else:


            results.append(

                check_vlan(conn)

            )


    except Exception as error:


        print(f"[UNREACHABLE] {device_name}: {error}")


        checks = [

            ("GS-01", "hostname", f"{device_name}-{NPM}"),

            ("GS-02", "syslog", SYSLOG)

        ]


        if device_name == "R1":


            checks.append(

                ("GS-03", LOOPBACK["name"], LOOPBACK["ip"])

            )


        else:


            checks.append(

                ("GS-04", "critical_vlan",

                 f"{VLAN['id']}:{VLAN['name']}")

            )


        results = [

            {

                "code": code,

                "item": item,

                "expected": expected,

                "actual": str(error),

                "status": "UNREACHABLE"

            }

            for code, item, expected in checks

        ]


    finally:


        if conn:

            conn.disconnect()


    return device_name, results


# ==========================================

# 9. INITIALIZE CSV

# ==========================================


def initialize_csv():


    if not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0:


        with open(CSV_FILE, "w", newline="") as f:


            writer = csv.writer(f)


            writer.writerow([

                "timestamp",

                "cycle",

                "device",

                "code",

                "item",

                "expected",

                "actual",

                "status",

                "action"

            ])


# ==========================================

# 10. INITIALIZE REPORT

# ==========================================


def initialize_report():


    if not os.path.exists(REPORT_FILE):


        with open(REPORT_FILE, "w") as f:


            f.write("# Incident Report - Guardian 077\n\n")


            f.write("Project: Autonomous Network Guardian\n")

            f.write("NPM: 25782077\n")

            f.write("Monitoring interval: 15 seconds\n\n")


# ==========================================

# 11. OPEN INCIDENT

# ==========================================


def open_incident(drift_results):


    global incident

    global incident_counter


    incident_counter += 1


    now = datetime.now()


    incident = {

        "id": incident_counter,

        "start": now,

        "attempts": 0,

        "drift_keys": set(),

        "escalated": False

    }


    print(

        f"\n[INCIDENT OPEN] "

        f"Incident #{incident_counter}"

    )


    with open(REPORT_FILE, "a") as f:


        f.write(

            f"\n## Incident #{incident_counter} "

            f"- detected {now.strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        )


        f.write("| Device | Code | Item | Expected | Actual |\n")

        f.write("|---|---|---|---|---|\n")


        for device, result in drift_results:


            f.write(

                f"| {device} | {result['code']} | "

                f"{result['item']} | {result['expected']} | "

                f"{result['actual']} |\n"

            )


        f.write("\n")


# ==========================================

# 12. RUN ANSIBLE

# ==========================================


def run_ansible(hosts):


    command = [

        "ansible-playbook",

        "-i", "inventory.yaml",

        PLAYBOOK,

        "--limit", ",".join(hosts)

    ]


    print(

        "\n[AUTO-HEAL] Running:",

        " ".join(command)

    )


    try:


        process = subprocess.run(

            command,

            capture_output=True,

            text=True,

            timeout=300

        )


        recap = ""


        if "PLAY RECAP" in process.stdout:


            recap = process.stdout.split("PLAY RECAP")[-1]


        print("Exit code:", process.returncode)


        if recap:

            print("PLAY RECAP")

            print(recap)


        if process.stderr.strip():

            print(process.stderr)


        return {

            "returncode": process.returncode,

            "stdout": process.stdout,

            "stderr": process.stderr,

            "recap": recap

        }


    except subprocess.TimeoutExpired as error:


        return {

            "returncode": -1,

            "stdout": str(error.stdout),

            "stderr": "Ansible timeout",

            "recap": ""

        }


    except Exception as error:


        return {

            "returncode": -1,

            "stdout": "",

            "stderr": str(error),

            "recap": ""

        }


# ==========================================

# 13. HEAL AND ESCALATE

# ==========================================


def process_incident(results, cycle):


    global incident


    drift_results = []

    unreachable_devices = set()


    for device, checks in results:


        for result in checks:


            if result["status"] == "DRIFT":


                drift_results.append((device, result))


            elif result["status"] == "UNREACHABLE":


                unreachable_devices.add(device)


    actions = {}


    # --------------------------------------

    # Open new incident

    # --------------------------------------


    if drift_results and incident is None:


        open_incident(drift_results)


    # --------------------------------------

    # Process drift

    # --------------------------------------


    if drift_results:


        drifted_hosts = sorted(

            set(device for device, result in drift_results)

        )


        for device, result in drift_results:


            incident["drift_keys"].add(

                (device, result["code"])

            )


        if incident["attempts"] < MAX_HEAL_ATTEMPTS:


            incident["attempts"] += 1


            attempt = incident["attempts"]


            print(

                f"\n[AUTO-HEAL] attempt "

                f"{attempt}/{MAX_HEAL_ATTEMPTS}"

            )


            for device, result in drift_results:


                actions[(device, result["code"])] = (

                    "TRIGGER_ANSIBLE"

                )


            outcome = run_ansible(drifted_hosts)


            with open(REPORT_FILE, "a") as f:


                f.write(

                    f"\n### Remediation attempt {attempt}\n\n"

                )


                f.write(

                    f"Command: `ansible-playbook -i inventory.yaml "

                    f"{PLAYBOOK} --limit "

                    f"{','.join(drifted_hosts)}`\n\n"

                )


                f.write(

                    f"Exit code: {outcome['returncode']}\n\n"

                )


                f.write("PLAY RECAP:\n\n```text\n")

                f.write(outcome["recap"] or "No PLAY RECAP available")

                f.write("\n```\n\n")


                if outcome["stderr"]:


                    f.write("Error:\n\n```text\n")

                    f.write(outcome["stderr"])

                    f.write("\n```\n")


        else:


            for device, result in drift_results:


                actions[(device, result["code"])] = (

                    "ESCALATE_HUMAN"

                )


            print(

                "\n[ESCALATE] Auto-heal limit reached, "

                "waiting for a human."

            )


            if not incident["escalated"]:


                incident["escalated"] = True


                with open(REPORT_FILE, "a") as f:


                    f.write(

                        "\n### Escalation "

                        f"({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})\n\n"

                    )


                    f.write(

                        "Still drifting after "

                        f"{MAX_HEAL_ATTEMPTS} remediation attempts.\n\n"

                    )


    # --------------------------------------

    # Verify recovery

    # --------------------------------------


    elif incident is not None and not unreachable_devices:


        now = datetime.now()


        recovery_time = (

            now - incident["start"]

        ).total_seconds()


        print(

            f"\n[RECOVERED] Incident #{incident['id']} closed"

        )


        print(

            f"Time to recover: {recovery_time:.0f} seconds"

        )


        for device, checks in results:


            for result in checks:


                key = (device, result["code"])


                if key in incident["drift_keys"]:


                    actions[key] = "VERIFIED_RECOVERED"


        with open(REPORT_FILE, "a") as f:


            f.write(

                "\n### Verified recovered "

                f"({now.strftime('%Y-%m-%d %H:%M:%S')})\n\n"

            )


            f.write(

                f"Time to recover: {recovery_time:.0f} seconds "

                f"after {incident['attempts']} attempt(s).\n\n"

            )


        incident = None


    return actions


# ==========================================

# 14. POLL ALL DEVICES

# ==========================================


def poll_all(cycle):


    start = time.time()


    timestamp = datetime.now().strftime(

        "%Y-%m-%d %H:%M:%S"

    )


    print(

        f"\n[{timestamp}] === CYCLE {cycle} ==="

    )


    with ThreadPoolExecutor(

        max_workers=len(devices)

    ) as executor:


        results = list(

            executor.map(poll_device, devices.keys())

        )


    actions = process_incident(results, cycle)


    rows = []


    for device, checks in results:


        for result in checks:


            status = result["status"]


            key = (device, result["code"])


            action = actions.get(key, "NONE")


            print(

                f"[{status}] {device} "

                f"{result['code']} {result['item']}: "

                f"expected={result['expected']} | "

                f"actual={result['actual']}"

            )


            rows.append([

                timestamp,

                cycle,

                device,

                result["code"],

                result["item"],

                result["expected"],

                result["actual"],

                status,

                action

            ])


    with open(CSV_FILE, "a", newline="") as f:


        writer = csv.writer(f)

        writer.writerows(rows)


    elapsed = time.time() - start


    print(f"\nJumlah perangkat: {len(devices)}")

    print(f"Jumlah pemeriksaan: {len(rows)}")

    print(f"Waktu polling: {elapsed:.2f} detik")


    return elapsed


# ==========================================

# 15. MAIN PROGRAM

# ==========================================


def main():


    print("=== AUTONOMOUS NETWORK GUARDIAN 077 ===")

    print("Monitoring devices:", len(devices))

    print("Interval:", POLL_INTERVAL, "seconds")

    print("Maximum heal attempts:", MAX_HEAL_ATTEMPTS)


    initialize_csv()

    initialize_report()


    cycle = 1


    try:


        while True:


            elapsed = poll_all(cycle)


            cycle += 1


            wait_time = max(

                0,

                POLL_INTERVAL - elapsed

            )


            print(

                f"\nNext monitoring in "

                f"{wait_time:.2f} seconds"

            )


            time.sleep(wait_time)


    except KeyboardInterrupt:


        print("\nGuardian stopped.")

        print("CSV:", CSV_FILE)

        print("Report:", REPORT_FILE)


if __name__ == "__main__":

    main()

