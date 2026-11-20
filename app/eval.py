from app.rag.retriever import search, search_advanced

# (question, expected title, category)
TESTS = [
    ("vpn keeps failing to connect from home", "VPN Not Connecting", "Network"),
    ("wifi shows connected but websites wont open", "WiFi Connected but No Internet", "Network"),
    ("downloads and video calls are very slow", "Slow Internet Speed", "Network"),
    ("i forgot my login password", "Password Reset", "Account"),
    ("vpn asks verification code but it is rejected", "VPN MFA Code Not Working", "Account"),
    ("my account got locked after typing wrong password", "Account Locked After Wrong Password", "Account"),
    ("cannot open the shared network folder", "Cannot Access Shared Drive or Network Folder", "Account"),
    ("outlook is not opening my emails", "Outlook", "Software"),
    ("others cant hear me in the teams meeting", "Teams or Zoom Audio Not Working", "Software"),
    ("windows update stuck at 40 percent", "Windows Update Stuck or Failing", "Software"),
    ("need to install a new software on my laptop", "Software", "Software"),
    ("printer is not printing my documents", "Printer", "Hardware"),
    ("c drive is almost full", "Disk", "Hardware"),
    ("my laptop is very slow and hangs", "Laptop", "Hardware"),
    ("blue screen error and laptop restarted", "Blue Screen", "Hardware"),
    ("bluetooth headphones will not pair", "Bluetooth Device Not Connecting", "Hardware"),
    ("second monitor shows no signal", "Monitor or Second Screen Not Detected", "Hardware"),
    ("my mouse pointer is not moving", "Mouse or Keyboard Not Working", "Hardware"),
    ("antivirus popped up a threat warning", "Antivirus Alert or Malware Detected", "Security"),
    ("got a suspicious email asking for my bank details", "Spam", "Security"),
]

HARD = [
    ("internet is not good today", "Slow Internet Speed", "Network"),
    ("cant login to vpn after changing my phone", "VPN MFA Code Not Working", "Account"),
    ("laptop romba slow ah iruku", "Laptop", "Hardware"),
    ("meeting la en voice yaarukum kekala", "Teams or Zoom Audio Not Working", "Software"),
    ("screen is black but laptop is on", "Monitor or Second Screen Not Detected", "Hardware"),
    ("locked out of my account again and again", "Account Locked After Wrong Password", "Account"),
    ("something fishy popped up after i downloaded a file", "Antivirus Alert or Malware Detected", "Security"),
    ("cannot reach the team folder from home", "Cannot Access Shared Drive or Network Folder", "Account"),
]


def hit(results, expected):
    titles = [d.metadata["title"].lower() for d, _ in results]
    return [expected.lower() in t for t in titles]   # partial match on title

def run(name, fn, tests=TESTS):
    top1 = hit3 = 0
    for q, exp, cat in tests:
        h = hit(fn(q, cat), exp)
        top1 += bool(h and h[0])
        hit3 += any(h)
        if not any(h):
            print(f"  MISS [{name}]: {q}")
    n = len(tests)
    print(f"{name}: top-1 = {top1}/{n} ({top1/n:.0%}) | hit@3 = {hit3}/{n} ({hit3/n:.0%})")

if __name__ == "__main__":
    for label, tests in [("EASY", TESTS), ("HARD", HARD)]:
        print(f"== {label} set ({len(tests)} questions) ==")
        run("SIMPLE  ", lambda q, c: search(q, k=3), tests)
        run("ADVANCED", lambda q, c: search_advanced(q, k=3, category=c), tests)