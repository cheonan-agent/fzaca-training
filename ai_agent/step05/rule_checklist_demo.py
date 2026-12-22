#step05/rule_checklist_demo.py
import asyncio
from app.agent.tools import rule_checklist

print(asyncio.run(rule_checklist.ainvoke({'topic': '출장 다녀와서 할 일'})))