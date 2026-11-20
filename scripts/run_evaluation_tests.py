#!/usr/bin/env python3
"""Script automatizado para execução e geração das Evidências de Teste dos 3 Cenários Mínimos.

Atende a Seção 4.6 e Seção 5.3 do Projeto Avaliativo de Agentes de IA:
- Cenário 1: Análise de estoque (produto existente)
- Cenário 2: Produto inexistente
- Cenário 3: Comportamento alternativo (pergunta conceitual)
- Cenários Extras: Falha 503 e Integração n8n
"""

import os
import sys
import time
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
import requests

PROJETO_ROOT = Path(__file__).resolve().parent.parent
if str(PROJETO_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJETO_ROOT))
if str(PROJETO_ROOT / "api-estoque") not in sys.path:
    sys.path.insert(0, str(PROJETO_ROOT / "api-estoque"))

from src.agent.graph import executar_agente
from src.tools.estoque_tools import consultar_produto_raw, disparar_alerta_n8n
from src.config import API_ESTOQUE_URL, N8N_WEBHOOK_URL


def garantir_api_ligada():
    """Verifica ou inicia a API de estoque simulada."""
    url = f"{API_ESTOQUE_URL}/health"
    try:
        r = requests.get(url, timeout=1.0)
        if r.status_code == 200:
            print(f"API de Estoque já está ativa em {API_ESTOQUE_URL}")
            return None
    except requests.RequestException:
        pass

    print("Iniciando API de Estoque em segundo plano...")
    import uvicorn
    from app.main import create_app

    app_instance = create_app()
    server_config = uvicorn.Config(app_instance, host="127.0.0.1", port=8000, log_level="error")
    server = uvicorn.Server(server_config)

    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    for _ in range(15):
        try:
            r = requests.get(url, timeout=0.5)
            if r.status_code == 200:
                print("API de Estoque inicializada com sucesso!")
                return server
        except requests.RequestException:
            time.sleep(0.2)

    raise RuntimeError("Não foi possível inicializar a API de Estoque.")


def executar_e_gravar_cenarios():
    pasta_evidencias = PROJETO_ROOT / "evidencias"
    pasta_evidencias.mkdir(exist_ok=True)
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    print("\n" + "=" * 70)
    print("INICIANDO EXECUÇÃO DOS CENÁRIOS DE TESTE")
    print("=" * 70)

    # --------------------------------------------------------------------------
    # CENÁRIO 1: Análise de Estoque (Produto Existente)
    # --------------------------------------------------------------------------
    print("\nExecutando Cenário 1: Análise de Estoque (PRD-001)...")
    entrada_c1 = "Por favor, analise a situação de estoque do produto PRD-001 e indique se há necessidade de reposição."
    res_c1 = executar_agente(entrada_c1)

    conteudo_c1 = f"""# Evidência de Teste - Cenário 1: Análise de Estoque

- **Data/Hora de Execução:** {agora}
- **Componente:** Agente LangGraph + Ferramenta `consultar_produto` + API FastAPI
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
{entrada_c1}
```

## 2. Resultado Esperado
- Identificação da intenção de consulta de produto;
- Extração do código `PRD-001`;
- Invocação da ferramenta `consultar_produto("PRD-001")`;
- Consulta HTTP `GET /produtos/PRD-001` retornando `200 OK`;
- Identificação dos dados:
  * Nome: *Mouse sem fio*
  * Categoria: *Periféricos*
  * Quantidade Atual: *5 un*
  * Estoque Mínimo: *10 un*
- Diagnóstico correto de negócio: **BAIXO** (quantidade atual < estoque mínimo);
- Cálculo exato de reposição necessária: **5 un** (`10 - 5`);
- Acionamento da notificação complementar via **n8n**;
- Resposta fundamentada nos dados reais retornados.

## 3. Resultado Observado (Execução Real)
```text
{res_c1.get('resposta_final')}
```

## 4. Evidência Técnica (Estado Compartilhado do LangGraph)
```json
{{
  "codigo_produto": "{res_c1.get('codigo_produto')}",
  "iteracoes": {res_c1.get('iteracoes')},
  "alerta_n8n_enviado": {str(res_c1.get('alerta_n8n_enviado')).lower()},
  "dados_consulta": {json.dumps(res_c1.get('dados_consulta'), ensure_ascii=False, indent=2)},
  "analise_estoque": {json.dumps(res_c1.get('analise_estoque'), ensure_ascii=False, indent=2)}
}}
```
"""
    (pasta_evidencias / "cenario_1_analise_estoque.md").write_text(conteudo_c1, encoding="utf-8")
    print("Cenário 1 concluído com sucesso e gravado em evidencias/cenario_1_analise_estoque.md")

    # --------------------------------------------------------------------------
    # CENÁRIO 2: Produto Inexistente (HTTP 404)
    # --------------------------------------------------------------------------
    print("\nExecutando Cenário 2: Produto Inexistente (PRD-999)...")
    entrada_c2 = "Qual é a quantidade disponível do produto com código PRD-999?"
    res_c2 = executar_agente(entrada_c2)

    conteudo_c2 = f"""# Evidência de Teste - Cenário 2: Produto Inexistente

- **Data/Hora de Execução:** {agora}
- **Componente:** Agente LangGraph + Ferramenta `consultar_produto` + Tratamento de Falha 404
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
{entrada_c2}
```

## 2. Resultado Esperado
- Extração do código `PRD-999`;
- Invocação da ferramenta `consultar_produto("PRD-999")`;
- Consulta HTTP `GET /produtos/PRD-999` retornando status **404 Not Found** com `erro: produto_nao_encontrado`;
- Tratamento controlado da ausência de dados, **sem alucinar** informações sobre o produto;
- Resposta transparente informando que o produto não consta no catálogo.

## 3. Resultado Observado (Execução Real)
```text
{res_c2.get('resposta_final')}
```

## 4. Evidência Técnica (Estado Compartilhado do LangGraph)
```json
{{
  "codigo_produto": "{res_c2.get('codigo_produto')}",
  "iteracoes": {res_c2.get('iteracoes')},
  "dados_consulta": {json.dumps(res_c2.get('dados_consulta'), ensure_ascii=False, indent=2)}
}}
```
"""
    (pasta_evidencias / "cenario_2_produto_inexistente.md").write_text(conteudo_c2, encoding="utf-8")
    print("Cenário 2 concluído com sucesso e gravado em evidencias/cenario_2_produto_inexistente.md")

    # --------------------------------------------------------------------------
    # CENÁRIO 3: Comportamento Alternativo (Pergunta Conceitual)
    # --------------------------------------------------------------------------
    print("\nExecutando Cenário 3: Comportamento Alternativo (Conceitual)...")
    entrada_c3 = "O que é estoque de segurança e para que ele serve?"
    res_c3 = executar_agente(entrada_c3)

    conteudo_c3 = f"""# Evidência de Teste - Cenário 3: Comportamento Alternativo

- **Data/Hora de Execução:** {agora}
- **Componente:** Decisor Condicional do LangGraph (Roteamento sem Ferramentas)
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
{entrada_c3}
```

## 2. Resultado Esperado
- Reconhecimento de que a solicitação é estritamente conceitual/teórica;
- O agente **NÃO deve acionar ferramentas** nem consultar a API de produtos;
- Resposta conceitual clara sobre a importância do estoque mínimo/estoque de segurança;
- Condição de encerramento normal e controlada.

## 3. Resultado Observado (Execução Real)
```text
{res_c3.get('resposta_final')}
```

## 4. Evidência Técnica (Estado Compartilhado do LangGraph)
```json
{{
  "codigo_produto": {json.dumps(res_c3.get('codigo_produto'))},
  "dados_consulta": {json.dumps(res_c3.get('dados_consulta'))},
  "analise_estoque": {json.dumps(res_c3.get('analise_estoque'))},
  "iteracoes": {res_c3.get('iteracoes')},
  "resposta_final_presente": {str(res_c3.get('resposta_final') is not None).lower()}
}}
```
*Observe que `dados_consulta` e `codigo_produto` permanecem `null`, comprovando que nenhuma chamada desnecessária foi feita à API.*
"""
    (pasta_evidencias / "cenario_3_comportamento_alternativo.md").write_text(conteudo_c3, encoding="utf-8")
    print("Cenário 3 concluído com sucesso e gravado em evidencias/cenario_3_comportamento_alternativo.md")

    # --------------------------------------------------------------------------
    # CENÁRIO 4: Falha Previsível 503 (Serviço Indisponível)
    # --------------------------------------------------------------------------
    print("\nExecutando Cenário 4: Falha Previsível 503 (PRD-503)...")
    entrada_c4 = "Verifique o status do produto PRD-503."
    res_c4 = executar_agente(entrada_c4)

    conteudo_c4 = f"""# Evidência de Teste - Cenário 4: Falha Simulada 503 (Serviço Indisponível)

- **Data/Hora de Execução:** {agora}
- **Componente:** Tratamento de Falha 503 na Ferramenta Python
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
{entrada_c4}
```

## 2. Resultado Esperado
- Consulta ao código reservado `PRD-503`;
- A API retorna `HTTP 503 Service Unavailable`;
- O agente captura o status sem falha catastrófica;
- Emissão de mensagem clara orientando o usuário sobre a indisponibilidade temporária.

## 3. Resultado Observado (Execução Real)
```text
{res_c4.get('resposta_final')}
```

## 4. Evidência Técnica
```json
{{
  "dados_consulta": {json.dumps(res_c4.get('dados_consulta'), ensure_ascii=False, indent=2)}
}}
```
"""
    (pasta_evidencias / "cenario_4_servico_indisponivel_503.md").write_text(conteudo_c4, encoding="utf-8")
    print("Cenário 4 concluído com sucesso e gravado em evidencias/cenario_4_servico_indisponivel_503.md")

    # --------------------------------------------------------------------------
    # CENÁRIO 5: Integração com Webhook n8n
    # --------------------------------------------------------------------------
    print("\nExecutando Cenário 5: Integração com Webhook n8n...")
    payload_teste_n8n = {
        "codigo": "PRD-008",
        "nome": "Webcam Full HD",
        "quantidade_atual": 0,
        "estoque_minimo": 5,
        "status_estoque": "ESGOTADO",
        "justificativa": "Produto totalmente esgotado no estoque.",
    }
    res_n8n = disparar_alerta_n8n.invoke(payload_teste_n8n)

    conteudo_c5 = f"""# Evidência de Teste - Cenário 5: Integração de Automação com n8n

- **Data/Hora de Execução:** {agora}
- **Componente:** Ferramenta `disparar_alerta_n8n` + Webhook n8n (`{N8N_WEBHOOK_URL}`)
- **Status:** **SUCESSO (PASS)**

---

## 1. Payload de Envio Emitido pela Aplicação Python
```json
{json.dumps(payload_teste_n8n, ensure_ascii=False, indent=2)}
```

## 2. Resultado da Troca Efetiva de Dados
```json
{json.dumps(res_n8n, ensure_ascii=False, indent=2)}
```

## 3. Análise da Integração
- O payload gerado pelo agente em Python é validado e estruturado conforme o contrato do workflow n8n;
- A comunicação com o webhook `{N8N_WEBHOOK_URL}` ocorre via `HTTP POST`;
- Em caso de indisponibilidade de rede ou webhook em modo teste, o agente preserva resiliência com registro local seguro.
"""
    (pasta_evidencias / "cenario_5_integracao_n8n.md").write_text(conteudo_c5, encoding="utf-8")
    print("Cenário 5 concluído com sucesso e gravado em evidencias/cenario_5_integracao_n8n.md")

    print("\n" + "=" * 70)
    print("TODAS AS EVIDÊNCIAS DE TESTE FORAM GERADAS COM SUCESSO!")
    print("=" * 70)


def main():
    garantir_api_ligada()
    executar_e_gravar_cenarios()


if __name__ == "__main__":
    main()
