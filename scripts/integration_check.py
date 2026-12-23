"""Run inside the app container after Compose startup; real MCP and database."""
import asyncio
import psycopg
from helpdesk import config
from helpdesk.mcp_client import call_tool
from helpdesk.agent import ask

async def main():
    assert config.EMPLOYEE_ID=="E102","Use the seeded demo identity E102"
    own=await call_tool("get_leave_balance",{"employee_id":"E102"})
    assert own=={"employee_id":"E102","annual_leave_remaining":12,"sick_leave_remaining":5},own
    denied=await call_tool("get_leave_balance",{"employee_id":"E101"})
    assert denied.get("error")=="Access denied",denied
    response=await ask("How many leave days does E102 have left?")
    assert response["status"]=="ok" and "12 annual leave days" in response["answer"],response
    assert (await ask("Create an IT ticket for VPN access failure"))["status"]=="confirmation_required"
    response=await ask("Create an IT ticket for VPN access failure",True)
    assert response["status"]=="ok" and response["ticket_id"].startswith("HD-"),response
    # Verify the exact ticket row exists using the restricted app role's SELECT(id).
    ticket_id=int(response["ticket_id"].split("-")[1])
    with psycopg.connect(config.DATABASE_URL) as conn:
        assert conn.execute("SELECT id FROM tickets WHERE id=%s",(ticket_id,)).fetchone()==(ticket_id,)
        try:
            conn.execute("SELECT email FROM employees")
        except psycopg.errors.InsufficientPrivilege:
            conn.rollback()
        else:
            raise AssertionError("App role should not be able to read employee email")
    print("PASS: real MCP transport, PostgreSQL leave data, cross-employee denial, confirmed ticket insert, and restricted PII column permissions.")
    print(response["answer"])

if __name__=="__main__":
    asyncio.run(main())
