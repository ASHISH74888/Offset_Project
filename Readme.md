# Offset Ledger Prototype

A small FastAPI prototype for managing carbon credits with a full event log.

## Features
- Deterministic ID generation (UUIDv5 from canonicalized record fields).
- Records are append-only (events capture lifecycle).
- Endpoints:
  - `POST /records` → create a record
  - `POST /records/{id}/retire` → retire a record (event logged)
  - `GET /records/{id}` → fetch record + all events

## Setup

# Clone / make dir
mkdir offset-ledger && cd offset-ledger

# Create venv
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

Questions asked :-

1. How did you design the ID so it’s always the same for the same input?
I used a deterministic UUID (UUID v5) with a fixed namespace. I combined the fields {project_name, registry, vintage, quantity, serial_number} into a single canonical string and generated a UUID from it. This ensures that if the exact same record is submitted again, it will always produce the same ID, avoiding duplicates and making deduplication simple without relying on database-generated IDs.

2. Why did you use an event log instead of updating the record directly?
I used an event log to maintain a complete, immutable history of all actions. Instead of overwriting a record when it is retired, I append a retire event. This allows full auditability, prevents double-selling, and makes it possible to reconstruct the record’s state at any point in time by replaying events.

3. If two people tried to retire the same credit at the same time, what would break?
Without proper transaction handling, both users could read the record as active and simultaneously create a retire event. This would result in duplicate retire events, violating the rule that a credit can only be retired once.

4. How would you fix it?
I used transaction locking (with_for_update() in SQLAlchemy) to lock the record during the retire operation. This ensures that only one retire transaction can succeed at a time, while others wait or fail safely. This prevents duplicate retire events and maintains the integrity of the ledger.
