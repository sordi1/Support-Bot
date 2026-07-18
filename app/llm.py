import anthropic

from . import handoff, memory, orders, rag
from .config import settings

MAX_TOOL_ITERS = 5

SYSTEM_TEMPLATE = """Voce e o assistente de atendimento da Loja Nimbus, uma loja online.
Responda sempre em portugues, de forma objetiva e cordial.
Use apenas as informacoes da base de conhecimento abaixo e o resultado das ferramentas disponiveis.
Nunca invente prazos, valores ou politicas que nao estejam na base de conhecimento.
Se a pergunta nao puder ser respondida com o que voce sabe, ou se o cliente pedir para falar com uma pessoa, chame a ferramenta escalate_to_human.

Base de conhecimento relevante para esta pergunta:
{context}
"""

TOOLS = [
    {
        "name": "get_order_status",
        "description": (
            "Consulta o status de um pedido pelo numero. Use quando o cliente perguntar "
            "sobre o andamento, envio ou entrega de um pedido especifico."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Numero do pedido, ex: 1001",
                }
            },
            "required": ["order_id"],
        },
    },
    {
        "name": "escalate_to_human",
        "description": (
            "Encaminha a conversa para um atendente humano. Use quando o cliente pedir "
            "explicitamente para falar com uma pessoa, ou quando voce nao tiver informacao "
            "suficiente na base de conhecimento para responder com confianca."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "description": "Motivo do encaminhamento",
                }
            },
            "required": ["reason"],
        },
    },
]

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY nao configurada. Defina a variavel de ambiente antes de usar o chat."
            )
        _client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    return _client


def _build_system_prompt(query: str) -> str:
    entries = rag.retrieve(query)
    if not entries:
        context = "Nenhum item relevante encontrado na base de conhecimento."
    else:
        context = "\n\n".join(f"P: {e['question']}\nR: {e['answer']}" for e in entries)
    return SYSTEM_TEMPLATE.format(context=context)


def _execute_tool(name: str, tool_input: dict, session_id: str, user_message: str) -> tuple[str, bool]:
    if name == "get_order_status":
        order = orders.get_order(str(tool_input.get("order_id", "")))
        if order:
            return (
                f"Pedido {order['order_id']}: status '{order['status']}', "
                f"previsao de entrega {order['eta']}.",
                False,
            )
        return ("Pedido nao encontrado na base de dados.", False)

    if name == "escalate_to_human":
        reason = tool_input.get("reason", "nao especificado")
        handoff.notify_human(session_id, reason, user_message)
        return (
            "Encaminhei sua conversa para um atendente humano. Em breve alguem dara continuidade.",
            True,
        )

    return (f"Ferramenta desconhecida: {name}", False)


def _extract_text(content: list) -> str:
    parts = [block.text for block in content if block.type == "text"]
    return "\n".join(parts).strip()


def _finish(session_id: str, user_message: str, reply: str, escalated: bool) -> tuple[str, bool]:
    memory.append_turn(session_id, "user", user_message)
    memory.append_turn(session_id, "assistant", reply)
    return reply, escalated


def chat(session_id: str, user_message: str) -> tuple[str, bool]:
    client = _get_client()
    system_prompt = _build_system_prompt(user_message)
    messages = memory.get_history(session_id) + [{"role": "user", "content": user_message}]
    escalated = False

    for _ in range(MAX_TOOL_ITERS):
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1024,
            system=system_prompt,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason == "refusal":
            reply = "Nao consegui processar essa solicitacao. Pode reformular a pergunta?"
            return _finish(session_id, user_message, reply, escalated)

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return _finish(session_id, user_message, _extract_text(response.content), escalated)

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result_text, esc = _execute_tool(block.name, block.input, session_id, user_message)
                escalated = escalated or esc
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    handoff.notify_human(session_id, "limite de iteracoes de ferramentas atingido", user_message)
    reply = "Desculpe, nao consegui concluir sua solicitacao agora. Vou encaminhar para um atendente."
    return _finish(session_id, user_message, reply, True)
