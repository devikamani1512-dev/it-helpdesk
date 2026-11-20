from app.db.database import init_db, save_incident
from app.db.redis_client import add_message, get_history

init_db()
print("Incident ID:", save_incident({"issue": "VPN down", "category": "Network", "severity": "High",
                                     "status": "escalated", "ticket_id": "TICKET-1", "answer": "Escalated"}))

add_message("demo", "user", "my vpn is down")
add_message("demo", "agent", "checking...")
print(get_history("demo"))