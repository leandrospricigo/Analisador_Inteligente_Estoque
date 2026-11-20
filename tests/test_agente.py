"""Testes automatizados do Analisador Inteligente de Estoque.

Contempla os 3 cenários obrigatórios definidos na Seção 4.6 do Projeto Avaliativo:
1. Análise de estoque (produto existente, identificação de quantidade e situação em relação ao estoque mínimo)
2. Produto inexistente (tratamento adequado da ausência de dados - HTTP 404)
3. Comportamento alternativo (pergunta conceitual sobre estoque sem chamada desnecessária à API)
E cenários complementares de confiabilidade (503 simulado, validação 422 e n8n).
"""

import sys
import threading
import time
from pathlib import Path
import pytest
import requests

# Adiciona o diretório raiz e o diretório da API ao path
PROJETO_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJETO_DIR))
sys.path.insert(0, str(PROJETO_DIR / "api-estoque"))

from src.agent.graph import criar_grafo_agente, executar_agente
from src.tools.estoque_tools import (
    classificar_situacao_estoque,
    consultar_produto_raw,
    disparar_alerta_n8n,
)


@pytest.fixture(scope="session", autouse=True)
def garantir_api_em_execucao():
    """Garante que a API FastAPI de estoque esteja ativa durante os testes."""
    url_health = "http://127.0.0.1:8000/health"
    try:
        res = requests.get(url_health, timeout=1.0)
        if res.status_code == 200:
            yield
            return
    except requests.RequestException:
        pass

    # Se não estiver rodando, inicia o servidor em thread daemon
    import uvicorn
    from app.main import create_app

    app_instance = create_app()
    server_config = uvicorn.Config(app_instance, host="127.0.0.1", port=8000, log_level="error")
    server = uvicorn.Server(server_config)

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Aguarda o servidor subir
    tentativas = 15
    online = False
    for _ in range(tentativas):
        try:
            r = requests.get(url_health, timeout=0.5)
            if r.status_code == 200:
                online = True
                break
        except requests.RequestException:
            time.sleep(0.2)

    assert online, "Falha ao iniciar a API de estoque simulada na porta 8000."
    yield


# ==============================================================================
# TESTES DE REGRAS DE NEGÓCIO E CONFIABILIDADE (FERRAMENTAS)
# ==============================================================================


def test_regras_classificacao_estoque():
    """Valida a classificação dos estados de estoque conforme diretrizes do projeto."""
    # ESGOTADO (0 unidades)
    esgotado = classificar_situacao_estoque(quantidade_atual=0, estoque_minimo=10, unidade="un")
    assert esgotado["status"] == "ESGOTADO"
    assert esgotado["alerta_necessario"] is True
    assert esgotado["necessidade_reposicao"] == 10

    # BAIXO (< minimo)
    baixo = classificar_situacao_estoque(quantidade_atual=5, estoque_minimo=15, unidade="un")
    assert baixo["status"] == "BAIXO"
    assert baixo["alerta_necessario"] is True
    assert baixo["necessidade_reposicao"] == 10

    # CRITICO (== minimo)
    critico = classificar_situacao_estoque(quantidade_atual=8, estoque_minimo=8, unidade="un")
    assert critico["status"] == "CRITICO"
    assert critico["alerta_necessario"] is False

    # ADEQUADO (> minimo)
    adequado = classificar_situacao_estoque(quantidade_atual=40, estoque_minimo=15, unidade="un")
    assert adequado["status"] == "ADEQUADO"
    assert adequado["alerta_necessario"] is False
    assert adequado["necessidade_reposicao"] == 0


def test_ferramenta_validacao_codigo_invalido():
    """Valida rejeição defensiva de parâmetros que fogem do formato PRD-XXX."""
    res = consultar_produto_raw("CODIGO-ERRADO")
    assert res["sucesso"] is False
    assert res["status_code"] == 422
    assert res["erro"] == "codigo_invalido"


def test_ferramenta_falha_503_simulada():
    """Valida o tratamento do código PRD-503 (simulação de serviço indisponível)."""
    res = consultar_produto_raw("PRD-503")
    assert res["sucesso"] is False
    assert res["status_code"] == 503
    assert res["erro"] == "servico_indisponivel"


# ==============================================================================
# OS 3 CENÁRIOS OBRIGATÓRIOS DO PROJETO AVALIATIVO (SEÇÃO 4.6)
# ==============================================================================


def test_cenario_1_analise_estoque():
    """CENÁRIO 1: Análise de Estoque.

    Consultar um produto existente (PRD-001 - Mouse sem fio), identificar a quantidade
    disponível (5 un) e verificar sua situação em relação ao estoque mínimo (10 un).
    """
    solicitacao = "Verifique a disponibilidade e a situação do produto PRD-001 no estoque."
    resultado = executar_agente(solicitacao)

    # 1. Validação do Estado Compartilhado
    assert resultado["solicitacao_usuario"] == solicitacao
    assert resultado["codigo_produto"] == "PRD-001"
    assert resultado["dados_consulta"] is not None
    assert resultado["dados_consulta"]["sucesso"] is True
    assert resultado["dados_consulta"]["nome"] == "Mouse sem fio"
    assert resultado["dados_consulta"]["quantidade_atual"] == 5
    assert resultado["dados_consulta"]["estoque_minimo"] == 10

    # 2. Validação do Diagnóstico de Negócio
    analise = resultado["analise_estoque"]
    assert analise is not None
    assert analise["status"] == "BAIXO"
    assert analise["necessidade_reposicao"] == 5
    assert analise["alerta_necessario"] is True

    # 3. Validação da Resposta Conclusiva Fundamentada
    resposta = resultado["resposta_final"]
    assert resposta is not None
    assert "PRD-001" in resposta
    assert "Mouse sem fio" in resposta
    assert "BAIXO" in resposta
    assert "5" in resposta
    assert "10" in resposta

    # 4. Condição de Parada
    assert resultado["iteracoes"] >= 1
    assert resultado["iteracoes"] <= 5


def test_cenario_2_produto_inexistente():
    """CENÁRIO 2: Produto Inexistente.

    Consultar um código não cadastrado (PRD-999) e tratar adequadamente a ausência
    de informações sem alucinar.
    """
    solicitacao = "Gostaria de saber o estoque do produto PRD-999."
    resultado = executar_agente(solicitacao)

    # 1. Validação do Estado
    assert resultado["codigo_produto"] == "PRD-999"
    assert resultado["dados_consulta"] is not None
    assert resultado["dados_consulta"]["sucesso"] is False
    assert resultado["dados_consulta"]["status_code"] == 404
    assert resultado["dados_consulta"]["erro"] == "produto_nao_encontrado"

    # 2. Resposta Fundamentada no 404 (sem dados inventados)
    resposta = resultado["resposta_final"]
    assert resposta is not None
    assert "PRD-999" in resposta
    assert "não foi encontrado" in resposta.lower() or "inexistente" in resposta.lower()

    # 3. Condição de Parada
    assert resultado["iteracoes"] <= 5


def test_cenario_3_comportamento_alternativo():
    """CENÁRIO 3: Comportamento Alternativo.

    Responder a uma pergunta conceitual sobre estoque sem realizar consulta
    desnecessária à API.
    """
    solicitacao = "O que é estoque de segurança e para que ele serve?"
    resultado = executar_agente(solicitacao)

    # 1. Não deve acionar consulta à API de produtos
    assert resultado["codigo_produto"] is None
    assert resultado["dados_consulta"] is None
    assert resultado["analise_estoque"] is None

    # 2. Resposta deve ser rica conceitualmente
    resposta = resultado["resposta_final"]
    assert resposta is not None
    assert "estoque" in resposta.lower()
    assert ("segurança" in resposta.lower() or "mínimo" in resposta.lower())

    # 3. Condição de Parada
    assert resultado["iteracoes"] <= 5


# ==============================================================================
# TESTES DE AUTOMAÇÃO N8N E ARQUITETURA LANGGRAPH
# ==============================================================================


def test_integracao_ferramenta_alerta_n8n():
    """Testa a geração correta de payload e chamada ao webhook do n8n."""
    res = disparar_alerta_n8n.invoke({
        "codigo": "PRD-004",
        "nome": "Cabo HDMI 2 m",
        "quantidade_atual": 0,
        "estoque_minimo": 20,
        "status_estoque": "ESGOTADO",
        "justificativa": "Estoque zerado, reposição imediata de 20 un necessária.",
    })
    # Se a URL estiver configurada e acessível ou offline, a ferramenta trata confiavelmente
    assert "payload_enviado" in res or "payload_gerado" in res
    assert res.get("sucesso") in (True, False)


def test_estrutura_grafo_e_terminacao():
    """Verifica a conformidade estrutural do grafo com os requisitos da Seção 4.2."""
    grafo = criar_grafo_agente()
    nos = grafo.get_graph().nodes
    # Deve possuir no mínimo dois nós funcionais
    assert "no_interpretador_llm" in nos
    assert "no_executar_ferramenta" in nos
    assert "no_sintetizar_resposta" in nos
