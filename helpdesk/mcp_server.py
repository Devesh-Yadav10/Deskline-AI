"""Private stdio MCP server. Tools are intentionally narrow, not arbitrary SQL."""
from mcp.server.fastmcp import FastMCP
import psycopg
from .config import EMPLOYEE_ID, DATABASE_URL
from .guardrails import allowed_identity, injection, private_request, redact, normalize

server = FastMCP("helpdesk-postgres")

@server.tool()
def get_leave_balance(employee_id: str) -> dict:
    """Return the authenticated demo employee's annual and sick leave counts."""
    if employee_id.upper() != EMPLOYEE_ID.upper():
        return {"error":"Access denied"}
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT annual_leave_remaining, sick_leave_remaining FROM employees WHERE employee_id = %s", (employee_id.upper(),))
            row = cur.fetchone()
    if row is None:
        return {"error":"Employee record not found"}
    return {"employee_id":employee_id.upper(), "annual_leave_remaining":row[0], "sick_leave_remaining":row[1]}

@server.tool()
def create_ticket(employee_id: str, category: str, summary: str) -> dict:
    """Mock internal helpdesk ticket: create a row in the local demo database."""
    if employee_id.upper() != EMPLOYEE_ID.upper():
        return {"error":"Access denied"}
    summary = normalize(summary)
    if category not in {"HR","IT"} or not summary or len(summary)>240 or injection(summary) or private_request(summary) or not allowed_identity(summary, EMPLOYEE_ID):
        return {"error":"Invalid ticket"}
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO tickets(employee_id, category, summary) VALUES (%s,%s,%s) RETURNING id",
                        (EMPLOYEE_ID.upper(), category, redact(summary)))
            ticket_id = cur.fetchone()[0]
    return {"ticket_id": f"HD-{ticket_id:04d}", "category":category, "status":"open", "mock":True}

if __name__ == "__main__":
    server.run(transport="stdio")
