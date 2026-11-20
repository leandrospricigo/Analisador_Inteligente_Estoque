"""Ferramentas Python para integração do Agente com a API de Estoque e o n8n."""

import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import requests
from langchain_core.tools import tool

from src.config import (
    API_ESTOQUE_URL,
    API_TIMEOUT_SECONDS,
    N8N_TIMEOUT_SECONDS,
    N8N_WEBHOOK_URL,
    PADRAO_CODIGO_PRODUTO,
)


def classificar_situacao_estoque(quantidade_atual: int, estoque_minimo: int, unidade: str) -> Dict[str, Any]:
    """Aplica as regras de negócio de análise de estoque sobre os dados brutos.

    Regras:
    - quantidade_atual == 0: ESGOTADO (requer reposição urgente)
    - quantidade_atual < estoque_minimo: BAIXO (abaixo do nível de segurança)
    - quantidade_atual == estoque_minimo: CRITICO (no limite mínimo de segurança)
    - quantidade_atual > estoque_minimo: ADEQUADO (estoque regular e suficiente)
    """
    if quantidade_atual == 0:
        status = "ESGOTADO"
        descricao = f"Produto ESGOTADO no estoque (0 {unidade})."
        reposicao = estoque_minimo
        alerta = True
    elif quantidade_atual < estoque_minimo:
        status = "BAIXO"
        deficit = estoque_minimo - quantidade_atual
        descricao = (
            f"Estoque BAIXO ({quantidade_atual} {unidade}). Abaixo da margem mínima de {estoque_minimo} {unidade}. "
            f"Déficit imediato: {deficit} {unidade}."
        )
        reposicao = deficit
        alerta = True
    elif quantidade_atual == estoque_minimo:
        status = "CRITICO"
        descricao = f"Estoque no limite de segurança ({quantidade_atual} {unidade} disponíveis, mínimo: {estoque_minimo} {unidade})."
        reposicao = 0
        alerta = False
    else:
        status = "ADEQUADO"
        folga = quantidade_atual - estoque_minimo
        descricao = f"Estoque ADEQUADO ({quantidade_atual} {unidade} disponíveis, folga de {folga} {unidade} acima do mínimo de {estoque_minimo})."
        reposicao = 0
        alerta = False

    return {
        "status": status,
        "descricao": descricao,
        "necessidade_reposicao": reposicao,
        "alerta_necessario": alerta,
    }


def consultar_produto_raw(codigo: str) -> Dict[str, Any]:
    """Executa a validação e consulta HTTP direta à API de Estoque.

    Retorna um dicionário padronizado com os dados ou o erro tratado.
    """
    codigo_limpo = str(codigo).strip().upper()

    # Validação prévia de parâmetro (Confiabilidade e Defesa)
    if not re.match(PADRAO_CODIGO_PRODUTO, codigo_limpo):
        return {
            "sucesso": False,
            "erro": "codigo_invalido",
            "status_code": 422,
            "mensagem": (
                f"Código '{codigo}' inválido. O formato obrigatório é PRD-XXX "
                "(onde XXX são exatamente 3 dígitos numéricos, ex: PRD-001)."
            ),
            "codigo": codigo_limpo,
        }

    url = f"{API_ESTOQUE_URL}/produtos/{codigo_limpo}"

    try:
        response = requests.get(url, timeout=API_TIMEOUT_SECONDS)
        status_code = response.status_code

        if status_code == 200:
            dados = response.json()
            analise = classificar_situacao_estoque(
                quantidade_atual=dados["quantidade_atual"],
                estoque_minimo=dados["estoque_minimo"],
                unidade=dados.get("unidade", "un"),
            )
            return {
                "sucesso": True,
                "status_code": 200,
                "codigo": dados["codigo"],
                "nome": dados["nome"],
                "categoria": dados["categoria"],
                "quantidade_atual": dados["quantidade_atual"],
                "estoque_minimo": dados["estoque_minimo"],
                "unidade": dados.get("unidade", "un"),
                "analise_estoque": analise,
            }

        elif status_code == 404:
            return {
                "sucesso": False,
                "erro": "produto_nao_encontrado",
                "status_code": 404,
                "codigo": codigo_limpo,
                "mensagem": f"O produto com código '{codigo_limpo}' não existe ou não está cadastrado no sistema.",
            }

        elif status_code == 503:
            return {
                "sucesso": False,
                "erro": "servico_indisponivel",
                "status_code": 503,
                "codigo": codigo_limpo,
                "mensagem": "A API de estoque reportou indisponibilidade temporária do serviço (simulação PRD-503).",
            }

        elif status_code == 422:
            return {
                "sucesso": False,
                "erro": "codigo_invalido",
                "status_code": 422,
                "codigo": codigo_limpo,
                "mensagem": "A API rejeitou o código por inconformidade de formato.",
            }

        else:
            return {
                "sucesso": False,
                "erro": f"http_status_{status_code}",
                "status_code": status_code,
                "codigo": codigo_limpo,
                "mensagem": f"A API retornou código HTTP inesperado: {status_code}.",
            }

    except requests.exceptions.ConnectionError:
        return {
            "sucesso": False,
            "erro": "conexao_recusada",
            "status_code": None,
            "codigo": codigo_limpo,
            "mensagem": (
                f"Não foi possível conectar à API de estoque em '{API_ESTOQUE_URL}'. "
                "Certifique-se de que o servidor FastAPI está ativo (python -m uvicorn app.main:app)."
            ),
        }
    except requests.exceptions.Timeout:
        return {
            "sucesso": False,
            "erro": "timeout",
            "status_code": None,
            "codigo": codigo_limpo,
            "mensagem": f"A requisição à API de estoque excedeu o tempo limite ({API_TIMEOUT_SECONDS}s).",
        }
    except Exception as exc:
        return {
            "sucesso": False,
            "erro": "falha_desconhecida",
            "status_code": None,
            "codigo": codigo_limpo,
            "mensagem": f"Erro inesperado ao consultar a API: {str(exc)}",
        }


@tool
def consultar_produto(codigo: str) -> Dict[str, Any]:
    """Consulta informações detalhadas de estoque de um produto específico através de seu código (ex: PRD-001).

    Retorna o nome, categoria, quantidade disponível, estoque mínimo, unidade e uma classificação
    automatizada da situação de estoque (ADEQUADO, CRITICO, BAIXO ou ESGOTADO).
    """
    return consultar_produto_raw(codigo)


@tool
def listar_produtos(categoria: Optional[str] = None) -> Dict[str, Any]:
    """Lista todos os produtos cadastrados no estoque, permitindo filtro opcional por categoria (ex: 'Periféricos', 'Papelaria')."""
    url = f"{API_ESTOQUE_URL}/produtos"
    params = {}
    if categoria:
        params["categoria"] = categoria.strip()

    try:
        response = requests.get(url, params=params, timeout=API_TIMEOUT_SECONDS)
        if response.status_code == 200:
            dados = response.json()
            produtos = dados.get("produtos", [])
            resumo = {
                "total": len(produtos),
                "categoria_filtrada": categoria,
                "produtos": [
                    {
                        "codigo": p["codigo"],
                        "nome": p["nome"],
                        "categoria": p["categoria"],
                        "quantidade_atual": p["quantidade_atual"],
                        "estoque_minimo": p["estoque_minimo"],
                        "status": classificar_situacao_estoque(
                            p["quantidade_atual"], p["estoque_minimo"], p.get("unidade", "un")
                        )["status"],
                    }
                    for p in produtos
                ],
            }
            return {"sucesso": True, "status_code": 200, "dados": resumo}
        else:
            return {
                "sucesso": False,
                "erro": f"http_status_{response.status_code}",
                "mensagem": f"Falha ao listar produtos na API. Status HTTP: {response.status_code}",
            }
    except requests.exceptions.ConnectionError:
        return {
            "sucesso": False,
            "erro": "conexao_recusada",
            "mensagem": f"Não foi possível conectar à API de estoque em {API_ESTOQUE_URL}.",
        }
    except Exception as exc:
        return {
            "sucesso": False,
            "erro": "falha_desconhecida",
            "mensagem": f"Erro ao listar produtos: {str(exc)}",
        }


@tool
def disparar_alerta_n8n(
    codigo: str,
    nome: str,
    quantidade_atual: int,
    estoque_minimo: int,
    status_estoque: str,
    justificativa: str,
) -> Dict[str, Any]:
    """Dispara um webhook para o fluxo de automação do n8n informando sobre uma situação crítica de estoque.

    Utilize quando um produto estiver com status 'BAIXO' ou 'ESGOTADO' para acionar o processo
    de notificação ou reposição automática.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    payload = {
        "evento": "alerta_estoque",
        "codigo": codigo,
        "nome": nome,
        "quantidade_atual": quantidade_atual,
        "estoque_minimo": estoque_minimo,
        "status_estoque": status_estoque,
        "justificativa": justificativa,
        "timestamp": timestamp,
        "origem": "Agente_LangGraph_Estoque",
    }

    if not N8N_WEBHOOK_URL:
        return {
            "sucesso": True,
            "aviso": "webhook_nao_configurado",
            "mensagem": "URL do webhook n8n não configurada. Alerta registrado localmente no estado do agente.",
            "payload_gerado": payload,
        }

    try:
        response = requests.post(
            N8N_WEBHOOK_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=N8N_TIMEOUT_SECONDS,
        )
        if response.status_code in (200, 201):
            try:
                corpo = response.json()
            except Exception:
                corpo = response.text
            return {
                "sucesso": True,
                "status_code": response.status_code,
                "mensagem": "Alerta de estoque enviado com sucesso ao n8n.",
                "resposta_n8n": corpo,
                "payload_enviado": payload,
            }
        else:
            return {
                "sucesso": False,
                "status_code": response.status_code,
                "mensagem": f"O webhook n8n retornou status HTTP {response.status_code}.",
                "payload_enviado": payload,
            }
    except requests.exceptions.RequestException as exc:
        return {
            "sucesso": False,
            "erro": "falha_comunicacao_n8n",
            "mensagem": (
                f"Não foi possível contatar o webhook do n8n ({N8N_WEBHOOK_URL}): {str(exc)}. "
                "O alerta foi registrado internamente pelo agente."
            ),
            "payload_enviado": payload,
        }


ferramentas_agente = [consultar_produto, listar_produtos, disparar_alerta_n8n]
