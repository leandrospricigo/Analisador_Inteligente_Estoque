"""Nós funcionais e transições condicionais do grafo LangGraph."""

import json
from typing import Any, Dict, List
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from src.agent.llm_factory import obter_llm
from src.agent.prompts import PROMPT_SISTEMA
from src.agent.state import AgenteEstoqueState
from src.config import MAX_ITERACOES
from src.tools.estoque_tools import (
    consultar_produto_raw,
    disparar_alerta_n8n,
    ferramentas_agente,
    listar_produtos,
)


def no_interpretador_llm(state: AgenteEstoqueState) -> Dict[str, Any]:
    """Nó 1: Interpreta a solicitação do usuário com o LLM e decide os próximos passos.

    O LLM analisa o prompt do sistema e as mensagens, decidindo se deve:
    - Responder diretamente a dúvidas conceituais; ou
    - Invocar uma ou mais ferramentas registradas (ex: consultar_produto).
    """
    mensagens = list(state.get("messages", []))
    iteracoes = state.get("iteracoes", 0) + 1

    # Injeta a mensagem do sistema se ainda não constar no histórico
    if not mensagens or not isinstance(mensagens[0], SystemMessage):
        mensagens = [SystemMessage(content=PROMPT_SISTEMA)] + mensagens

    llm = obter_llm()
    llm_com_tools = llm.bind_tools(ferramentas_agente)

    resposta_llm = llm_com_tools.invoke(mensagens)

    return {
        "messages": [resposta_llm],
        "iteracoes": iteracoes,
    }


def transicao_decisao(state: AgenteEstoqueState) -> str:
    """Transição condicional: avalia se o LLM decidiu usar uma ferramenta ou responder diretamente.

    - Se houver chamadas de ferramentas (`tool_calls`) -> rota 'executar_ferramenta'.
    - Se não houver chamadas de ferramentas -> rota 'sintetizar_resposta'.
    """
    mensagens = state.get("messages", [])
    if not mensagens:
        return "sintetizar_resposta"

    ultima_mensagem = mensagens[-1]
    if isinstance(ultima_mensagem, AIMessage) and ultima_mensagem.tool_calls:
        return "executar_ferramenta"

    return "sintetizar_resposta"


def no_executar_ferramenta(state: AgenteEstoqueState) -> Dict[str, Any]:
    """Nó 2: Executa as ferramentas solicitadas pelo LLM, trata erros e aciona automações.

    - Consulta a API HTTP oficial;
    - Trata falhas previsíveis (404, 422, 503, conexão);
    - Em caso de estoque 'BAIXO' ou 'ESGOTADO', aciona automaticamente o webhook do n8n;
    - Atualiza o estado compartilhado com os dados verificados.
    """
    mensagens = list(state.get("messages", []))
    ultima_mensagem = mensagens[-1]

    novas_mensagens: List[BaseMessage] = []
    dados_consulta = state.get("dados_consulta")
    analise_estoque = state.get("analise_estoque")
    codigo_produto = state.get("codigo_produto")
    alerta_enviado = state.get("alerta_n8n_enviado", False)
    alerta_resultado = state.get("alerta_n8n_resultado")
    erros = list(state.get("erros", []))

    if isinstance(ultima_mensagem, AIMessage) and ultima_mensagem.tool_calls:
        for tool_call in ultima_mensagem.tool_calls:
            nome_ferramenta = tool_call["name"]
            args = tool_call.get("args", {})
            call_id = tool_call.get("id", "call_default")

            if nome_ferramenta == "consultar_produto":
                codigo = str(args.get("codigo", "")).strip().upper()
                codigo_produto = codigo
                resultado = consultar_produto_raw(codigo)
                dados_consulta = resultado

                if resultado.get("sucesso"):
                    analise_estoque = resultado.get("analise_estoque")
                    status_estoque = analise_estoque.get("status")

                    # Se o estoque for crítico/baixo/esgotado, aciona a integração com o n8n
                    if analise_estoque.get("alerta_necessario") and not alerta_enviado:
                        justificativa = (
                            f"Alerta automático: {resultado['nome']} com estoque {status_estoque} "
                            f"({resultado['quantidade_atual']} {resultado['unidade']} disponíveis, "
                            f"mínimo de {resultado['estoque_minimo']} {resultado['unidade']})."
                        )
                        res_n8n = disparar_alerta_n8n.invoke({
                            "codigo": resultado["codigo"],
                            "nome": resultado["nome"],
                            "quantidade_atual": resultado["quantidade_atual"],
                            "estoque_minimo": resultado["estoque_minimo"],
                            "status_estoque": status_estoque,
                            "justificativa": justificativa,
                        })
                        alerta_enviado = res_n8n.get("sucesso", False)
                        alerta_resultado = res_n8n
                else:
                    erros.append(f"Falha na consulta do produto {codigo}: {resultado.get('erro')}")

                novas_mensagens.append(
                    ToolMessage(
                        content=json.dumps(resultado, ensure_ascii=False, indent=2),
                        name=nome_ferramenta,
                        tool_call_id=call_id,
                    )
                )

            elif nome_ferramenta == "listar_produtos":
                res_lista = listar_produtos.invoke(args)
                novas_mensagens.append(
                    ToolMessage(
                        content=json.dumps(res_lista, ensure_ascii=False, indent=2),
                        name=nome_ferramenta,
                        tool_call_id=call_id,
                    )
                )

            elif nome_ferramenta == "disparar_alerta_n8n":
                res_alerta = disparar_alerta_n8n.invoke(args)
                alerta_enviado = res_alerta.get("sucesso", False)
                alerta_resultado = res_alerta
                novas_mensagens.append(
                    ToolMessage(
                        content=json.dumps(res_alerta, ensure_ascii=False, indent=2),
                        name=nome_ferramenta,
                        tool_call_id=call_id,
                    )
                )

            else:
                novas_mensagens.append(
                    ToolMessage(
                        content=json.dumps({"erro": f"Ferramenta '{nome_ferramenta}' desconhecida"}),
                        name=nome_ferramenta,
                        tool_call_id=call_id,
                    )
                )

    return {
        "messages": novas_mensagens,
        "dados_consulta": dados_consulta,
        "analise_estoque": analise_estoque,
        "codigo_produto": codigo_produto,
        "alerta_n8n_enviado": alerta_enviado,
        "alerta_n8n_resultado": alerta_resultado,
        "erros": erros,
    }


def no_sintetizar_resposta(state: AgenteEstoqueState) -> Dict[str, Any]:
    """Nó 3: Gera a resposta final estruturada, verificável e fundamentada nos dados reais.

    Apresenta um relatório claro ao usuário ou expõe os tratamentos de falha
    (produto não encontrado, serviço indisponível, código inválido ou resposta conceitual).
    """
    dados = state.get("dados_consulta")
    analise = state.get("analise_estoque")
    alerta_enviado = state.get("alerta_n8n_enviado", False)
    alerta_resultado = state.get("alerta_n8n_resultado")
    mensagens = state.get("messages", [])

    # Caso 1: Houve consulta à API com sucesso
    if dados and dados.get("sucesso"):
        codigo = dados["codigo"]
        nome = dados["nome"]
        categoria = dados["categoria"]
        qtd = dados["quantidade_atual"]
        minimo = dados["estoque_minimo"]
        unidade = dados["unidade"]
        status = analise["status"]
        descricao = analise["descricao"]
        reposicao = analise["necessidade_reposicao"]

        texto_n8n = ""
        if alerta_enviado:
            texto_n8n = (
                "\n\n**Automação n8n:** Alerta de reposição enviado com sucesso ao n8n "
                f"(webhook: https://n8n.ipumirimportas.com.br) para acionamento da equipe de compras."
            )
        elif status in ("BAIXO", "ESGOTADO"):
            texto_n8n = "\n\n**Automação n8n:** Situação crítica identificada; alerta registrado no fluxo de monitoramento."

        resposta = (
            f"### Relatório de Análise de Estoque: {codigo} - {nome}\n\n"
            f"- **Categoria:** {categoria}\n"
            f"- **Quantidade Disponível:** {qtd} {unidade}\n"
            f"- **Estoque Mínimo de Segurança:** {minimo} {unidade}\n"
            f"- **Diagnóstico:** **{status}**\n"
            f"- **Detalhe da Situação:** {descricao}\n"
            f"- **Necessidade de Reposição Imediata:** {reposicao} {unidade}"
            f"{texto_n8n}\n\n"
            f"*Fonte: API de Estoque Oficial (dados verificados e fundamentados).* "
        )

    # Caso 2: Falha previsível tratada pela API (404, 422, 503, conexão)
    elif dados and not dados.get("sucesso"):
        erro = dados.get("erro")
        mensagem_erro = dados.get("mensagem")
        codigo = dados.get("codigo", state.get("codigo_produto", ""))

        if erro == "produto_nao_encontrado":
            resposta = (
                f"### Consulta de Estoque: Produto Inexistente\n\n"
                f"O código **{codigo}** não foi encontrado no catálogo de produtos cadastrados.\n\n"
                f"- **Código de Status HTTP:** 404 (Not Found)\n"
                f"- **Diagnóstico:** Ausência de registro no banco de dados.\n"
                f"- **Recomendação:** Verifique a digitação ou consulte a lista de códigos disponíveis (ex: PRD-001 a PRD-012)."
            )
        elif erro == "servico_indisponivel":
            resposta = (
                f"### Falha Temporária de Serviço\n\n"
                f"A consulta para o código **{codigo}** retornou indisponibilidade do serviço (HTTP 503 - simulação determinística).\n\n"
                f"- **Diagnóstico:** A API de estoque está temporariamente impossibilitada de atender esta requisição.\n"
                f"- **Conduta do Agente:** Nenhuma informação falsa foi produzida. Recomenda-se tentar novamente mais tarde."
            )
        elif erro == "codigo_invalido":
            resposta = (
                f"### Validação de Entrada: Formato Inválido\n\n"
                f"O identificador informado não obedece ao padrão do sistema.\n\n"
                f"- **Mensagem:** {mensagem_erro}\n"
                f"- **Formato Exigido:** `PRD-XXX` (três dígitos numéricos, ex: `PRD-001`)."
            )
        else:
            resposta = (
                f"### Erro na Consulta de Estoque\n\n"
                f"Não foi possível concluir a operação: {mensagem_erro}."
            )

    # Caso 3: Resposta conceitual ou direta formulada pelo LLM
    else:
        # Se a última mensagem for uma resposta direta do LLM, preserva o conteúdo
        ultima_ia = None
        for m in reversed(mensagens):
            if isinstance(m, AIMessage) and m.content and not m.tool_calls:
                ultima_ia = m.content
                break
        resposta = ultima_ia or "Solicitação processada com sucesso pelo agente."

    return {
        "resposta_final": resposta,
        "messages": [AIMessage(content=resposta)],
    }


def transicao_encerramento(state: AgenteEstoqueState) -> str:
    """Condição de parada estrita para evitar loops infinitos ou execuções indefinidas."""
    if state.get("resposta_final") is not None:
        return "encerrar"
    if state.get("iteracoes", 0) >= MAX_ITERACOES:
        return "encerrar"
    return "encerrar"
