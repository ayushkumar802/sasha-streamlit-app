from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from typing import Literal
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()


llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    temperature=0.3,
    top_p=0.9,
    max_output_tokens=1500
)

class CallSummary(BaseModel):
    status: Literal[
        'issued_resolved', 'need_human_intervention', 'customer_unreachable',
        'issue_unresolved', 'wrong_number', 'miscommunication', 'other'
    ]

structured_llm = llm.with_structured_output(CallSummary)

def get_status(reason: str, whole_conv: str) -> CallSummary:
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content="""You are a call analyzer.
        Categorize the call into exactly ONE of these categories:

        - issued_resolved: Issue was FULLY resolved, like customer confirmed something OR order was confirmed successfully.
        - need_human_intervention: Customer asks for human follow-up or escalation.
        - customer_unreachable: Call was NOT answered. No conversation happened at all.
        - issue_unresolved: Conversation happened but issue was NOT resolved.
        - wrong_number: When customer said this is wrong number.
        - miscommunication: Conversation happened but they were talking off topic.
        - other: None of the above.
        """),
        HumanMessage(content="Reason for Call: {reason}\n\nConversation:\n{whole_conv}")
    ])

    chain = prompt | structured_llm
    return chain.invoke({"reason": reason, "whole_conv": whole_conv})

