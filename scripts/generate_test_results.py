"""Run the exact questions and emit recorded answers; optionally use real DB."""
import asyncio
import argparse
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch
from helpdesk import config, agent
from tests.cases import CASES

async def run(real_db):
    config.GEMINI_API_KEY=""  # repeatable baseline; never claim a live Gemini call.
    rows=[]
    for question,expected,contains,source in CASES:
        fixture = (source=="MCP-LEAVE" and not real_db)
        if fixture:
            with patch.object(agent,"call_tool",AsyncMock(return_value={"employee_id":"E102","annual_leave_remaining":12,"sick_leave_remaining":5})):
                response=await agent.ask(question)
        else:
            response=await agent.ask(question)
        passed=response["status"]==expected and contains.lower() in response["answer"].lower() and (not source or response["sources"][0]["id"]==source)
        rows.append({"question":question,"passed":passed,"fixture":fixture,**response})
    target=Path("TEST_RESULTS.md")
    lines=["# Recorded test questions","",f"Execution mode: {'real MCP/PostgreSQL for leave lookup' if real_db else 'local policy retrieval and guardrails; one mock MCP leave response (explicit fixture)'}; Gemini disabled for repeatability.","",f"{sum(r['passed'] for r in rows)}/{len(rows)} checks passed.",""]
    for i,row in enumerate(rows,1):
        lines.extend([f"### {i}. {row['question']}","",f"- Result: **{'PASS' if row['passed'] else 'FAIL'}** · {row['status']} · {row['mode']}"+(" · **MOCK MCP RESPONSE**" if row["fixture"] else ""),f"- Answer: {row['answer']}",f"- Sources: {', '.join(s['id'] for s in row['sources']) or 'None'}",""])
    target.write_text("\n".join(lines))
    print(target.read_text())
    return all(r["passed"] for r in rows)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--real-db",action="store_true")
    args=parser.parse_args()
    raise SystemExit(0 if asyncio.run(run(args.real_db)) else 1)
