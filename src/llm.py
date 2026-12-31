import json
import os
from pathlib import Path
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dotenv import load_dotenv  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402

from src import metrics  # noqa: E402

load_dotenv()

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "resumo_metricas",
            "description": (
                "Retorna o resumo geral de pedidos concluídos (receita_total, "
                "pedidos_concluidos, ticket_medio, clientes_unicos) e "
                "taxa_cancelamento_pct. Use quando o usuário pedir um panorama "
                "geral ou várias métricas juntas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {
                        "type": ["string", "null"],
                        "description": "Categoria para filtrar (ex.: Eletrônicos). Use null para todas.",
                    }
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_total",
            "description": "Retorna a receita total de pedidos concluídos. NÃO use para cancelamentos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": ["string", "null"], "description": "Categoria opcional."}
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ticket_medio",
            "description": "Retorna o ticket médio (receita / pedidos concluídos).",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": ["string", "null"], "description": "Categoria opcional."}
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "clientes_unicos",
            "description": "Retorna a quantidade de clientes únicos com pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": ["string", "null"], "description": "Categoria opcional."}
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "taxa_cancelamento",
            "description": "Retorna a taxa de cancelamento em percentual sobre o total de pedidos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": ["string", "null"], "description": "Categoria opcional."}
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "receita_por_mes",
            "description": "Retorna a série mensal (ano_mes e receita) de pedidos concluídos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": ["string", "null"], "description": "Categoria opcional."}
                },
                "additionalProperties": False,
            },
        },
    },
]

TOOL_REGISTRY = {
    "resumo_metricas": metrics.resumo_metricas,
    "receita_total": metrics.receita_total,
    "ticket_medio": metrics.ticket_medio,
    "clientes_unicos": metrics.clientes_unicos,
    "taxa_cancelamento": metrics.taxa_cancelamento,
    "receita_por_mes": metrics.receita_por_mes,
}

SYSTEM_PROMPT = (
    "Você é o assistente do Data Pilot. Responda sempre em português. "
    "Nunca calcule ou invente números de cabeça: use obrigatoriamente as "
    "ferramentas disponíveis para consultar as métricas calculadas em Python "
    "e apenas explique os resultados retornados."
)


def _post_openrouter(payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=45)
    resp.raise_for_status()
    return resp.json()


def chat_with_tools(
    pergunta: str,
    df: pd.DataFrame,
    historico: list[dict[str, Any]] | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return "Configure OPENROUTER_API_KEY no arquivo .env para usar o chat.", []

    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip() or "openrouter/free"

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if historico:
        messages.extend(historico)
    messages.append({"role": "user", "content": pergunta})

    tools_used: list[dict[str, Any]] = []

    try:
        data = _post_openrouter(
            {"model": model, "messages": messages, "tools": TOOLS_SCHEMA, "tool_choice": "auto"},
            api_key,
        )
        choice = data["choices"][0]["message"]
        tool_calls = choice.get("tool_calls") or []

        if tool_calls:
            messages.append(choice)
            for call in tool_calls:
                fn_name = call["function"]["name"]
                raw_args = call["function"].get("arguments") or "{}"
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                categoria = args.get("categoria")
                if isinstance(categoria, str) and categoria.strip().lower() in (
                    "",
                    "none",
                    "null",
                    "todas",
                    "all",
                    "todos",
                ):
                    categoria = None

                fn = TOOL_REGISTRY.get(fn_name)
                if fn is None:
                    result: Any = {"erro": f"Ferramenta desconhecida: {fn_name}"}
                else:
                    result = fn(df, categoria=categoria)

                tools_used.append({"tool": fn_name, "args": args, "result": result})
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )

            data = _post_openrouter({"model": model, "messages": messages}, api_key)
            choice = data["choices"][0]["message"]

        resposta = (choice.get("content") or "").strip()
        if not resposta:
            resposta = "O modelo não retornou texto; tente perguntar novamente."
        return resposta, tools_used

    except requests.RequestException as exc:
        return f"Falha ao consultar o OpenRouter (tente novamente): {exc}", tools_used
    except (KeyError, json.JSONDecodeError) as exc:
        return f"Resposta inesperada do modelo: {exc}", tools_used