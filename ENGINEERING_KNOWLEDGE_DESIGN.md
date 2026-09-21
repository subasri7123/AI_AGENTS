# OmniAgent Engineering Knowledge & Project Memory Design

## 1. System Objective
Evolve the component datasheet storage from an unvalidated local folder into a production-grade **Engineering Knowledge System** and persistent **Structured Project Memory** repository.

---

## 2. Verified Datasheet Ingestion Pipeline

```mermaid
flowchart TD
    REQ(["Datasheet Harvest Request"]) --> CANDIDATE["Candidate Source Resolution"]
    CANDIDATE --> FETCH["Stream Content via HTTPX (SSL + Timeout 30s)"]
    FETCH --> STATUS_CHECK{"HTTP 200 OK?"}
    STATUS_CHECK -->|No| FAIL["Mark Ingestion Failed"]
    STATUS_CHECK -->|Yes| MIME_CHECK{"MIME == application/pdf?"}
    MIME_CHECK -->|No| FAIL
    MIME_CHECK -->|Yes| MAGIC_CHECK{"Bytes start with `%PDF-`?"}
    MAGIC_CHECK -->|No| FAIL
    MAGIC_CHECK -->|Yes| SHA_CALC["Calculate SHA-256 Digest"]
    SHA_CALC --> DUP_CHECK{"SHA-256 Exists in Database?"}
    DUP_CHECK -->|Duplicate| LINK["Link Existing PDF to Project (Zero Storage Waste)"]
    DUP_CHECK -->|New| WRITE["Secure to Local Vault `data/projects/<proj>/datasheets/<part>.pdf`"]
    WRITE --> EXTRACT["Extract Text, Title & Page Count Metadata"]
    EXTRACT --> RECORD["Store Record in Datasheets Table & Emit Event `datasheet.indexed`"]
    LINK --> RECORD
    RECORD --> DONE(["Datasheet Secured & Indexed"])
```

---

## 3. Persistent Project Memory
Structured memory stores critical engineering decisions, facts, and constraints outside the ephemeral LLM conversation window:
* **Facts**: MCU peripheral capabilities, pin assignments, clock speeds.
* **Decisions**: Selected ICs, buck converter topologies, board stackups.
* **Constraints**: 3.3V power budget, 4-layer PCB constraint, CAN bus baud rate.
* **Unresolved Issues**: Ground noise during ADC sampling, thermal dissipation at 2A load.
