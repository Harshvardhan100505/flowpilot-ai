import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.llm_client import OpenAIClient
from app.ai.tool_registry import execute_registered_tool, list_openai_tools
from app.integrations.service import get_owner_openai_key, increment_integration_usage
from app.knowledge.embedder import generate_embeddings
from app.knowledge.vector_store import search_owner_knowledge


class AIAgentEngine:
    """Controlled function-calling AI agent that selects and executes authorized tools."""

    def __init__(self, db: Session, owner_id: str):
        self.db = db
        self.owner_id = owner_id
        self.api_key = get_owner_openai_key(db, owner_id)
        self.client = OpenAIClient(api_key=self.api_key)

    async def run(
        self,
        user_message: str,
        context: Optional[Dict[str, Any]] = None,
        allowed_tools: Optional[List[str]] = None,
        use_knowledge_base: bool = True,
        max_tool_steps: int = 4,
    ) -> Dict[str, Any]:
        self.client.ensure_configured()

        sources: List[Dict[str, Any]] = []
        kb_context = ""
        if use_knowledge_base:
            vectors, model_name = await generate_embeddings([user_message], api_key_override=self.api_key)
            if vectors:
                hits, _backend = search_owner_knowledge(
                    self.db, self.owner_id, vectors[0], model_name, top_k=3
                )
                sources = hits
                if hits:
                    kb_context = "\n\n".join(
                        f"[Source: {h['source_document']} | score={h['similarity_score']}]\n{h['content']}"
                        for h in hits
                    )

        system_content = (
            "You are FlowPilot AI, an enterprise workflow automation agent. "
            "Use only the provided tools to retrieve information, classify issues, summarize text, "
            "call HTTP APIs, or send notifications. Ground answers in tool outputs and knowledge base snippets. "
            "Never fabricate external actions or claim a mock email was delivered externally."
        )
        if kb_context:
            system_content += f"\n\nRelevant Knowledge Base Excerpts:\n{kb_context}"
        if context:
            system_content += f"\n\nWorkflow Context JSON:\n{json.dumps(context, default=str)[:2500]}"

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_message},
        ]
        tool_specs = list_openai_tools(allowed_tools)
        tool_records: List[Dict[str, Any]] = []

        increment_integration_usage(self.db, self.owner_id, "openai")
        self.db.commit()

        final_reply = ""
        for _ in range(max_tool_steps):
            response = await self.client.chat_completion(messages=messages, tools=tool_specs)
            message = response["choices"][0]["message"]
            messages.append(message)

            calls = message.get("tool_calls") or []
            if not calls:
                final_reply = (message.get("content") or "").strip()
                break

            for call in calls:
                fn = call.get("function") or {}
                tool_name = fn.get("name", "")
                raw_args = fn.get("arguments") or "{}"
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except json.JSONDecodeError:
                    parsed_args = {}

                try:
                    result = await execute_registered_tool(
                        self.db, self.owner_id, tool_name, parsed_args
                    )
                    status = "succeeded"
                except Exception as exc:
                    result = {"error": str(exc)}
                    status = "failed"

                tool_records.append(
                    {
                        "tool_name": tool_name,
                        "arguments": parsed_args,
                        "result": result,
                        "status": status,
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", tool_name),
                        "content": json.dumps(result, default=str)[:4000],
                    }
                )
        else:
            # Final synthesis if loop ended right after tool calls
            response = await self.client.chat_completion(messages=messages)
            final_reply = (response["choices"][0]["message"].get("content") or "").strip()

        return {
            "reply": final_reply,
            "model_used": self.client.model,
            "tool_calls": tool_records,
            "sources": sources,
        }
