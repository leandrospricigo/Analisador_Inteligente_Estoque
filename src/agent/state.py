"""Definição do estado compartilhado do agente LangGraph."""

from typing import Annotated, Any, Dict, List, Optional, Sequence
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgenteEstoqueState(TypedDict):
    """Estado compartilhado que transporta informações entre os nós do grafo LangGraph.

    Campos:
    - messages: histórico de mensagens da execução (Humano, IA, Ferramentas)
    - solicitacao_usuario: texto original enviado pelo usuário
    - codigo_produto: código extraído ou referenciado (ex: PRD-001)
    - dados_consulta: dados brutos retornados pela ferramenta da API
    - analise_estoque: diagnóstico estruturado do estoque (status, déficit, reposição)
    - alerta_n8n_enviado: indica se o webhook do n8n foi disparado com sucesso
    - alerta_n8n_resultado: payload de confirmação ou resposta do n8n
    - resposta_final: resposta textual conclusiva apresentada ao usuário
    - iteracoes: contador de ciclos de execução para garantir condição de parada
    - erros: lista de erros ou exceções registradas durante a execução
    """

    messages: Annotated[Sequence[BaseMessage], add_messages]
    solicitacao_usuario: str
    codigo_produto: Optional[str]
    dados_consulta: Optional[Dict[str, Any]]
    analise_estoque: Optional[Dict[str, Any]]
    alerta_n8n_enviado: bool
    alerta_n8n_resultado: Optional[Dict[str, Any]]
    resposta_final: Optional[str]
    iteracoes: int
    erros: List[str]
