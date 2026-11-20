"""Fábrica de modelos de linguagem (LLM) suportando múltiplos provedores."""

import re
from typing import Any, List, Optional
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from src.config import (
    GEMINI_API_KEY,
    GROQ_API_KEY,
    LLM_MODEL,
    LLM_PROVIDER,
    LLM_TEMPERATURE,
    OLLAMA_BASE_URL,
    OPENAI_API_KEY,
)


class MockEstoqueChatModel(BaseChatModel):
    """Modelo determinístico de IA para simulação e avaliação offline.

    Permite testar 100% da lógica do LangGraph (grafo, nós, transições condicionais,
    ferramentas e integração n8n) sem exigir chaves de API pagas ou conexão à internet.
    """

    tools: List[Any] = []

    @property
    def _llm_type(self) -> str:
        return "mock-estoque-chat-model"

    def bind_tools(self, tools: List[Any], **kwargs: Any) -> "MockEstoqueChatModel":
        novo = MockEstoqueChatModel()
        novo.tools = tools
        return novo

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        ultima_mensagem = messages[-1] if messages else HumanMessage(content="")

        # Se a última mensagem for resposta de ferramenta (ToolMessage), sintetizamos a resposta final
        if isinstance(ultima_mensagem, ToolMessage):
            conteudo_ferramenta = ultima_mensagem.content
            resposta_texto = (
                f"Com base na consulta oficial à API de estoque:\n\n"
                f"{conteudo_ferramenta}\n\n"
                f"Análise concluída com fundamentação exclusiva nos dados verificáveis da API."
            )
            ai_msg = AIMessage(content=resposta_texto)
            return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        texto = str(ultima_mensagem.content).strip()
        texto_lower = texto.lower()

        # Cenário 3: Perguntas conceituais sobre estoque -> Resposta DIRETA sem ferramentas
        termos_conceituais = [
            "o que é estoque",
            "o que significa estoque",
            "estoque mínimo",
            "estoque de segurança",
            "ponto de pedido",
            "para que serve",
            "qual a importância",
            "como funciona o estoque",
            "conceito",
            "definição",
        ]
        is_conceitual = any(t in texto_lower for t in termos_conceituais) and not re.search(
            r"prd-[0-9]{3}", texto_lower
        )

        if is_conceitual:
            resposta_conceitual = (
                "**Conceito de Estoque Mínimo e Gestão de Suprimentos:**\n\n"
                "O **estoque mínimo** (ou **estoque de segurança**) é o nível mínimo de unidades de um "
                "produto que deve ser mantido no armazém para proteger a operação contra incertezas, tais como:\n"
                "1. **Atrasos no fornecimento:** Tempo adicional que os fornecedores levam para entregar mercadorias.\n"
                "2. **Picos inesperados de demanda:** Aumentos sazonais ou repentinos no consumo.\n"
                "3. **Garantia de continuidade:** Evita rupturas de estoque (*stockout*) e perdas de vendas.\n\n"
                "Quando o estoque de um produto atinge ou fica abaixo desse limiar mínimo, deve-se disparar "
                "imediatamente o processo de reposição (compra ou remessa).\n\n"
                "*(Esta resposta foi fornecida diretamente pelo agente com base em conhecimento conceitual, "
                "sem necessidade de consulta à base de dados da API).*"
            )
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=resposta_conceitual))])

        # Cenário 1, 2 ou busca de produto: identificar código PRD-XXX
        match_codigo = re.search(r"PRD-[0-9]{3}", texto, re.IGNORECASE)
        if match_codigo:
            codigo = match_codigo.group(0).upper()
            tool_call = {
                "name": "consultar_produto",
                "args": {"codigo": codigo},
                "id": f"call_consultar_{codigo}",
                "type": "tool_call",
            }
            ai_msg = AIMessage(
                content=f"Identifiquei uma solicitação referente ao produto {codigo}. "
                f"Vou consultar a API de estoque para obter os dados oficiais.",
                tool_calls=[tool_call],
            )
            return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        # Listagem de produtos
        if "listar" in texto_lower or "todos os produtos" in texto_lower or "catálogo" in texto_lower:
            categoria = None
            for cat in ["periféricos", "monitores", "papelaria", "cabos", "computadores"]:
                if cat in texto_lower:
                    categoria = cat.capitalize()
                    break
            args = {"categoria": categoria} if categoria else {}
            tool_call = {
                "name": "listar_produtos",
                "args": args,
                "id": "call_listar_produtos",
                "type": "tool_call",
            }
            ai_msg = AIMessage(
                content="Consultando a lista de produtos no estoque...",
                tool_calls=[tool_call],
            )
            return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        # Caso geral: resposta orientadora
        msg_padrao = (
            "Olá! Sou o Agente Especialista em Estoque. Posso ajudar você a:\n"
            "1. **Consultar um produto específico:** Informe o código (ex: `PRD-001`, `PRD-002`).\n"
            "2. **Verificar nível de estoque:** Analiso se o produto está normal, baixo ou esgotado e calculo a reposição.\n"
            "3. **Tirar dúvidas conceituais:** Explico regras de estoque mínimo, ponto de pedido e estoque de segurança.\n"
            "4. **Integração automática:** Disparo alertas via n8n quando detecto produtos críticos.\n\n"
            "Como posso ajudar agora?"
        )
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=msg_padrao))])


def obter_llm(provedor: Optional[str] = None) -> BaseChatModel:
    """Retorna uma instância configurada do LLM com base na configuração do ambiente."""
    prov = (provedor or LLM_PROVIDER).lower().strip()

    if prov == "gemini":
        if not GEMINI_API_KEY:
            raise ValueError(
                "LLM_PROVIDER está configurado como 'gemini', mas GEMINI_API_KEY não foi definida no .env"
            )
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=LLM_MODEL or "gemini-1.5-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    elif prov == "openai":
        if not OPENAI_API_KEY:
            raise ValueError(
                "LLM_PROVIDER está configurado como 'openai', mas OPENAI_API_KEY não foi definida no .env"
            )
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=LLM_MODEL or "gpt-4o-mini",
            api_key=OPENAI_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    elif prov == "groq":
        if not GROQ_API_KEY:
            raise ValueError(
                "LLM_PROVIDER está configurado como 'groq', mas GROQ_API_KEY não foi definida no .env"
            )
        from langchain_groq import ChatGroq

        return ChatGroq(
            model=LLM_MODEL or "llama-3.3-70b-versatile",
            api_key=GROQ_API_KEY,
            temperature=LLM_TEMPERATURE,
        )

    elif prov == "ollama":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            base_url=f"{OLLAMA_BASE_URL}/v1",
            api_key="ollama",
            model=LLM_MODEL or "llama3",
            temperature=LLM_TEMPERATURE,
        )

    else:
        # Padrão ou 'mock'
        return MockEstoqueChatModel()
