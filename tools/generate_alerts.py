"""Deterministic synthetic SOC alert generator.

Produces alert records and per-alert event timelines. Everything is
synthetic: fake hostnames, RFC 5737 documentation IPs, invented usernames.
No real people, no real organisations, no real indicators.

Determinism: every random choice comes from one ``random.Random(seed)``
instance and every timestamp is anchored to a fixed reference date
(2026-12-01 12:00 UTC), so the same seed always produces the same data.
This is what the tests rely on, and what makes the seeded database
reproducible.

Run standalone to create a fresh database:

    python tools/generate_alerts.py --db alerts.db [--count 200] [--seed 42]
"""

import argparse
import random
import sqlite3
from datetime import datetime, timedelta

# Fixed anchor so output does not depend on the day the generator runs.
ANCHOR = datetime(2026, 12, 1, 12, 0, 0)

# (title, technique, tactic, severity, description, recommendation)
TEMPLATES = [
    (
        "Multiple failed logons followed by a successful logon",
        "T1110.001", "Credential Access", "High",
        "27 failed logon attempts against one account in 10 minutes, "
        "then a successful logon from an external IP.",
        "Force a password reset, revoke active sessions, and check the "
        "account for new mailbox rules or forwarding.",
    ),
    (
        "Impossible travel: logons from two countries within 30 minutes",
        "T1078", "Initial Access", "High",
        "The same user authenticated from Houston and from an IP geolocated "
        "to another continent 22 minutes apart.",
        "Confirm with the user whether they are travelling; if not, reset "
        "credentials and review the account's recent activity.",
    ),
    (
        "Malware detected by endpoint protection",
        "T1204.002", "Execution", "Critical",
        "Defender quarantined a file flagged as a trojan dropper on a "
        "workstation. The file was downloaded from an email attachment.",
        "Isolate the host, confirm the quarantine held, and hunt for the "
        "same hash on other endpoints.",
    ),
    (
        "Phishing email link clicked by user",
        "T1566.002", "Initial Access", "High",
        "A user clicked a link in a message that failed SPF and DMARC. "
        "The destination domain was registered 2 days ago.",
        "Reset the user's credentials, check for a session-token theft, "
        "and block the domain at the web proxy.",
    ),
    (
        "Large outbound file transfer to an external host",
        "T1048", "Exfiltration", "Critical",
        "A workstation uploaded 1.8 GB to an external file-sharing host "
        "outside business hours, in a single session.",
        "Identify what was uploaded, suspend the transfer, and review the "
        "user's recent file access before deciding on containment.",
    ),
    (
        "Encoded PowerShell command executed",
        "T1059.001", "Execution", "High",
        "PowerShell ran with a Base64-encoded command line from a process "
        "spawned by a document reader.",
        "Capture the decoded command, check for persistence, and isolate "
        "the host if the payload is confirmed malicious.",
    ),
    (
        "New scheduled task created by a non-admin user",
        "T1053.005", "Persistence", "Medium",
        "A scheduled task was registered to run a script from a temp folder "
        "at user logon. The creating account is not an administrator.",
        "Inspect the script, remove the task if it is not a known IT "
        "deployment, and review the account for privilege escalation.",
    ),
    (
        "RDP logon outside business hours",
        "T1021.001", "Lateral Movement", "Medium",
        "An RDP session started at 02:14 from an internal host the user "
        "does not normally administer.",
        "Verify the session was legitimate work; if not, disable the "
        "account and review lateral movement from that host.",
    ),
    (
        "Credential dumping tool detected in memory",
        "T1003.001", "Credential Access", "Critical",
        "EDR flagged a process accessing LSASS memory on a server. The "
        "process name matches a known credential dumping utility.",
        "Isolate the server, force password resets for accounts that "
        "logged on to it, and hunt for the same tool elsewhere.",
    ),
    (
        "DNS queries to a newly registered domain",
        "T1071.004", "Command and Control", "Medium",
        "A host made repeated DNS lookups for a domain registered less "
        "than 48 hours ago, with no business reason on record.",
        "Block the domain at DNS, check the host for a matching process, "
        "and review proxy logs for other clients.",
    ),
    (
        "USB storage device connected to a workstation",
        "T1091", "Initial Access", "Low",
        "A removable USB drive was mounted on a workstation in a department "
        "covered by the device-control policy.",
        "Ask the user what the device was for, scan it, and confirm no "
        "files were copied off the workstation.",
    ),
    (
        "Service account used interactively",
        "T1078", "Persistence", "Medium",
        "A service account, which should only run scheduled jobs, logged "
        "on interactively at a workstation console.",
        "Find out who used the account and why; rotate its password and "
        "restrict it to logon as a service only.",
    ),
    (
        "Brute force against the VPN gateway",
        "T1110.001", "Credential Access", "High",
        "Over 400 failed VPN authentication attempts in one hour, spread "
        "across 12 usernames from a single external IP.",
        "Block the source IP at the firewall and check whether any of the "
        "targeted accounts had a successful logon.",
    ),
    (
        "Suspicious OAuth consent grant",
        "T1528", "Credential Access", "High",
        "A user granted a third-party application consent to read mail and "
        "files. The application is not on the approved list.",
        "Revoke the consent grant, reset the user's credentials, and check "
        "for mail forwarding rules created after the grant.",
    ),
    (
        "Lateral movement attempt via SMB admin share",
        "T1021.002", "Lateral Movement", "High",
        "A workstation attempted to connect to the ADMIN$ share on 14 other "
        "hosts within 5 minutes using an administrative account.",
        "Isolate the source host and review the administrative account for "
        "compromise; reset its password.",
    ),
    (
        "Files staged in a temp folder before exfiltration",
        "T1074.001", "Collection", "Medium",
        "An archive tool copied 300 files from a file share into a temp "
        "folder on a workstation. The archive has not left the host yet.",
        "Preserve the staging folder as evidence, find out who ran the "
        "archive tool, and watch for an outbound transfer.",
    ),
    (
        "Security tool disabled via registry change",
        "T1562.001", "Defense Evasion", "Critical",
        "A registry key that disables the endpoint agent's real-time "
        "protection was changed by a process running as SYSTEM.",
        "Treat the host as compromised until proven otherwise: isolate it, "
        "re-enable protection, and image it for forensics.",
    ),
    (
        "Mass file encryption detected",
        "T1486", "Impact", "Critical",
        "Over 2,000 files were renamed and encrypted on a file server "
        "within 20 minutes, with a ransom note left in each folder.",
        "Disconnect the server from the network, do not pay, and start "
        "the ransomware playbook — this is a declared incident.",
    ),
    (
        "Office application spawning a child process",
        "T1204.002", "Execution", "Medium",
        "A spreadsheet application launched a command shell. The document "
        "arrived as an email attachment earlier the same day.",
        "Quarantine the document, check the child process's activity, and "
        "confirm no persistence was created.",
    ),
    (
        "Outbound connection to a known command-and-control IP",
        "T1071.001", "Command and Control", "Critical",
        "A server opened an outbound connection to an IP flagged in the "
        "threat feed as a command-and-control server.",
        "Block the IP at the firewall, isolate the server, and determine "
        "how long the connection had been active.",
    ),
]

HOST_PREFIXES = ["WS", "LAP", "SRV", "DC", "VDI"]
USERS = [
    "j.smith", "a.patel", "m.jones", "k.nguyen", "d.garcia", "s.lee",
    "r.khan", "t.brown", "l.wilson", "h.ahmed", "e.davis", "n.ali",
]
# RFC 5737 documentation addresses only — never real external IPs.
EXTERNAL_IPS = ["203.0.113.{}".format(i) for i in (17, 42, 88, 103, 141, 207)]
INTERNAL_SUBNETS = ["10.4.{}", "10.7.{}", "172.16.3.{}"]

STATUSES = ["Open", "Investigating", "Contained", "Closed"]
# Weights roughly match a busy SOC queue: most work is open or in progress.
STATUS_WEIGHTS = [0.34, 0.26, 0.15, 0.25]

EVENT_STEPS = [
    "Alert raised by {source}.",
    "Analyst assigned: triage started.",
    "Host {host} checked against asset inventory.",
    "Related events pulled from the SIEM for the last 24 hours.",
    "User {user} contacted to confirm activity.",
    "Containment action applied where required.",
]


def _pick_host(rng):
    prefix = rng.choice(HOST_PREFIXES)
    if prefix in ("SRV", "DC"):
        return "{}-{:02d}".format(prefix, rng.randint(1, 12))
    return "{}-{:04d}".format(prefix, rng.randint(100, 999))


def _pick_ip(rng):
    if rng.random() < 0.55:
        return rng.choice(EXTERNAL_IPS)
    return rng.choice(INTERNAL_SUBNETS).format(rng.randint(2, 250))


def generate_alerts(seed=42, count=200):
    """Return (alerts, events). Each alert is a dict; each event is a dict
    with alert_index (0-based position in the alerts list), ts and message."""
    rng = random.Random(seed)
    alerts = []
    events = []
    for i in range(count):
        title, technique, tactic, severity, desc, rec = rng.choice(TEMPLATES)
        host = _pick_host(rng)
        user = rng.choice(USERS)
        source_ip = _pick_ip(rng)
        # Use exactly fourteen calendar dates, including the partial anchor day.
        day = rng.randint(0, 13)
        hour = rng.randint(0, 23)
        minute = rng.randint(0, 59)
        if day == 0:
            hour %= ANCHOR.hour
            minute = min(minute, 55)
        first_seen = (ANCHOR - timedelta(days=day)).replace(hour=hour, minute=minute)
        last_seen = min(ANCHOR, first_seen + timedelta(minutes=rng.randint(5, 240)))
        status = rng.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]
        resolved_hours = None
        if status == "Closed":
            resolved_hours = round(rng.uniform(0.5, 72.0), 1)
        # The timeline for this alert has n_events entries, and the stored
        # event_count is that same number — never a separate random value,
        # or the detail page would show a count its timeline contradicts.
        n_events = rng.randint(3, 5)
        alert = {
            "title": title,
            "severity": severity,
            "status": status,
            "host": host,
            "username": user,
            "source_ip": source_ip,
            "technique": technique,
            "tactic": tactic,
            "first_seen": first_seen.isoformat(timespec="seconds"),
            "last_seen": last_seen.isoformat(timespec="seconds"),
            "event_count": n_events,
            "description": desc,
            "recommendation": rec,
            "resolved_hours": resolved_hours,
        }
        alerts.append(alert)
        # 3-5 timeline events, in order, between first and last seen.
        span = (last_seen - first_seen).total_seconds()
        for j in range(n_events):
            ts = first_seen + timedelta(seconds=span * j / max(n_events - 1, 1))
            step = EVENT_STEPS[j % len(EVENT_STEPS)]
            events.append({
                "alert_index": i,
                "ts": ts.isoformat(timespec="seconds"),
                "message": step.format(source="SIEM", host=host, user=user),
            })
    return alerts, events


SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    host TEXT NOT NULL,
    username TEXT NOT NULL,
    source_ip TEXT NOT NULL,
    technique TEXT NOT NULL,
    tactic TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    event_count INTEGER NOT NULL,
    description TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    resolved_hours REAL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    alert_id INTEGER NOT NULL REFERENCES alerts(id),
    ts TEXT NOT NULL,
    message TEXT NOT NULL
);
"""


def seed_db(db_path, seed=42, count=200):
    """Populate a fresh database atomically. Never replace an existing schema."""
    if count < 1:
        raise ValueError("count must be positive")
    alerts, events = generate_alerts(seed=seed, count=count)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
            raise ValueError("database already contains objects, choose a new --db path")
        for statement in SCHEMA.split(";"):
            if statement.strip():
                conn.execute(statement)
        grouped = [[] for _ in alerts]
        for event in events:
            grouped[event["alert_index"]].append(event)
        for idx, alert in enumerate(alerts):
            cur = conn.execute(
                """INSERT INTO alerts (title, severity, status, host, username,
                   source_ip, technique, tactic, first_seen, last_seen,
                   event_count, description, recommendation, resolved_hours)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    alert["title"], alert["severity"], alert["status"],
                    alert["host"], alert["username"], alert["source_ip"],
                    alert["technique"], alert["tactic"], alert["first_seen"],
                    alert["last_seen"], alert["event_count"],
                    alert["description"], alert["recommendation"],
                    alert["resolved_hours"],
                ),
            )
            alert_id = cur.lastrowid
            conn.executemany(
                "INSERT INTO events (alert_id, ts, message) VALUES (?,?,?)",
                [(alert_id, ev["ts"], ev["message"]) for ev in grouped[idx]],
            )
        conn.commit()
    finally:
        conn.close()
    return len(alerts)


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic alert database.")
    parser.add_argument("--db", default="alerts.db")
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        n = seed_db(args.db, seed=args.seed, count=args.count)
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print("Seeded {} with {} alerts (seed={}).".format(args.db, n, args.seed))


if __name__ == "__main__":
    main()
