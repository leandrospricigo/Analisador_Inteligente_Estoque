"""Construção e compilação do grafo LangGraph para o Agente de Estoque."""

from typing import Any, Dict
from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

from src.agent.nodes import (
    no_executar_ferramenta,
    no_interpretador_llm,
    no_sintetizar_resposta,
    transicao_decisao,
    transicao_encerramento,
)
from src.agent.state import AgenteEstoqueState


def criar_grafo_agente():
    """Constrói e compila o fluxo de execução com LangGraph.

    Arquitetura do Fluxo:
    [START]
       ↓
    [no_interpretador_llm] (Nó 1: interpretação e decisão de ferramenta)
       ↓ (transição condicional: transicao_decisao)
       ├─► [no_executar_ferramenta] (Nó 2: consulta API, trata falhas, dispara n8n)
       │         ↓
       │    [no_sintetizar_resposta] (Nó 3: diagnóstico final fundamentado)
       │         ↓ (transição condicional: transicao_encerramento)
       │       [END]
       │
       └─► [no_sintetizar_resposta] (resposta conceitual direta, sem ferramentas)
                 ↓ (transição condicional: transicao_encerramento)
               [END]
    """
    grafo = StateGraph(AgenteEstoqueState)

    # 1. Registro dos nós funcionais
    grafo.add_node("no_interpretador_llm", no_interpretador_llm)
    grafo.add_node("no_executar_ferramenta", no_executar_ferramenta)
    grafo.add_node("no_sintetizar_resposta", no_sintetizar_resposta)

    # 2. Ponto de entrada
    grafo.set_entry_point("no_interpretador_llm")

    # 3. Transição condicional do decisor
    grafo.add_conditional_edges(
        "no_interpretador_llm",
        transicao_decisao,
        {
            "executar_ferramenta": "no_executar_ferramenta",
            "sintetizar_resposta": "no_sintetizar_resposta",
        },
    )

    # 4. Do executor de ferramenta para o sintetizador
    grafo.add_edge("no_executar_ferramenta", "no_sintetizar_resposta")

    # 5. Condição de encerramento seguro
    grafo.add_conditional_edges(
        "no_sintetizar_resposta",
        transicao_encerramento,
        {
            "encerrar": END,
        },
    )

    return grafo.compile()


def executar_agente(pergunta: str) -> Dict[str, Any]:
    """Executa o agente passando a solicitação do usuário e retorna o estado final."""
    app = criar_grafo_agente()

    estado_inicial: AgenteEstoqueState = {
        "messages": [HumanMessage(content=pergunta)],
        "solicitacao_usuario": pergunta,
        "codigo_produto": None,
        "dados_consulta": None,
        "analise_estoque": None,
        "alerta_n8n_enviado": False,
        "alerta_n8n_resultado": None,
        "resposta_final": None,
        "iteracoes": 0,
        "erros": [],
    }

    resultado = app.invoke(estado_inicial)
    return resultado
