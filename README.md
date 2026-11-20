# Analisador Inteligente de Estoque

> **Projeto Avaliativo — [SCTEC C1] CT Aperfeiçoar | Agentes de IA T2**  
> **Professor / Criador:** Wanderson Souza  
> **Estudante / Integrante:** Leandro  

---

## 1. Problema e Objetivo da Aplicação

### 1.1. O Problema
Na gestão logística e de suprimentos de qualquer organização, o monitoramento contínuo de estoque é crucial para evitar rupturas de estoque (*stockout*) ou acúmulo excessivo de capital parado. Operações manuais de consulta a bancos de dados e planilhas são lentas, propensas a erros de interpretação e incapazes de reagir em tempo real a oscilações de demanda.

### 1.2. O Objetivo
O **Analisador Inteligente de Estoque** é uma solução baseada em agente de Inteligência Artificial que:
- Interpreta solicitações em linguagem natural sobre a situação dos produtos;
- Consulta a base oficial de dados por meio de ferramentas HTTP integradas à **API de Estoque em FastAPI**;
- Aplica regras de negócio determinísticas para classificar o nível de estoque (**ADEQUADO**, **CRÍTICO**, **BAIXO** ou **ESGOTADO**);
- Calcula a necessidade exata de reposição;
- Aciona automaticamente uma automação complementar no **n8n** para notificação de compra em casos críticos;
- Responde a dúvidas conceituais sobre logística sem consumir chamadas desnecessárias à API;
- Opera com garantias de confiabilidade, sem alucinações e com tratamento defensivo de falhas (404, 422, 503 e quedas de rede).

---

## 2. Tecnologias Utilizadas

| Tecnologia | Finalidade |
|---|---|
| **Python 3.12+** | Linguagem principal do ecossistema e ferramentas |
| **LangGraph** | Framework de orquestração de agentes via máquina de estados cíclica com controle de nós, transições condicionais e encerramento |
| **LangChain Core** | Abstração de mensagens, prompts e interface de ferramentas (`@tool`) |
| **FastAPI + Uvicorn** | API REST de estoque simulada com persistência local e documentação interativa OpenAPI/Swagger |
| **n8n** | Plataforma de automação de fluxo de trabalho para recepção de webhooks, roteamento e notificação de equipes |
| **Pytest** | Suíte de testes automatizados unitários e de integração |
| **Pydantic / Requests** | Validação de tipos, dados e comunicação HTTP resiliente |
| **Rich** | Interface de linha de comando (CLI) interativa e formatada |

---

## 3. Arquitetura da Solução

O fluxo do agente segue rigorosamente o padrão arquitetural estipulado na avaliação:

```mermaid
flowchart TD
    START([Início: Solicitação do Usuário]) --> N1["Nó 1: no_interpretador_llm<br/>(Interpretação e Decisão)"]
    
    N1 --> COND1{"Transição Condicional:<br/>transicao_decisao"}
    
    COND1 -- "Chamada de Ferramenta Necessária" --> N2["Nó 2: no_executar_ferramenta<br/>(Consulta HTTP à API FastAPI + Trata Falhas)"]
    COND1 -- "Pergunta Conceitual / Direta" --> N3["Nó 3: no_sintetizar_resposta<br/>(Elaboração da Resposta Final)"]
    
    N2 --> N8N{"Estoque Baixo ou Esgotado?"}
    N8N -- Sim --> WEBHOOK["Ferramenta disparar_alerta_n8n<br/>(Webhook n8n: https://n8n.ipumirimportas.com.br)"]
    N8N -- Não --> N3
    WEBHOOK --> N3
    
    N3 --> COND2{"Transição Condicional:<br/>transicao_encerramento"}
    COND2 -- "Resposta Concluída ou Iterações >= Limite" --> END([Fim: Resposta ao Usuário])
```

### 3.1. Estado Compartilhado (`AgenteEstoqueState`)
O agente utiliza um estado compartilhado (`TypedDict`) que trafega entre os nós:
- `messages`: histórico sequencial de mensagens (`HumanMessage`, `AIMessage`, `ToolMessage`);
- `solicitacao_usuario`: texto bruto fornecido pelo usuário;
- `codigo_produto`: código identificado (ex: `PRD-001`);
- `dados_consulta`: dados brutos retornados pela API FastAPI;
- `analise_estoque`: resultado da análise (`status`, `descricao`, `necessidade_reposicao`, `alerta_necessario`);
- `alerta_n8n_enviado`: flag indicando envio de notificação ao n8n;
- `alerta_n8n_resultado`: confirmação com ID de protocolo gerado pelo n8n;
- `resposta_final`: relatório final estruturado;
- `iteracoes`: contador anti-loop para segurança de encerramento;
- `erros`: registro de exceções capturadas.

### 3.2. Regras de Negócio de Estoque
| Condição | Classificação | Ação do Agente |
|---|---|---|
| `quantidade_atual == 0` | **ESGOTADO** | Alerta crítico imediato; cálculo de reposição igual ao estoque mínimo; disparo de webhook no n8n com SLA de emergência (2h). |
| `quantidade_atual < estoque_minimo` | **BAIXO** | Alerta de reposição; cálculo do déficit (`estoque_minimo - quantidade_atual`); disparo de webhook no n8n com SLA de 24h. |
| `quantidade_atual == estoque_minimo` | **CRÍTICO** | Aviso preventivo de que o produto está no limite de segurança; sem reposição imediata. |
| `quantidade_atual > estoque_minimo` | **ADEQUADO** | Diagnóstico de situação regular e confortável; cálculo da margem de folga. |

---

## 4. Instruções de Configuração e Execução

### 4.1. Clonagem e Preparação do Ambiente
```bash
# Acesse o diretório do projeto
cd /home/leandro/projetos/MiniProjeto2

# Ative o ambiente virtual configurado
source .venv/bin/activate
```

Caso queira recriar o ambiente virtual do zero:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4.2. Configuração de Variáveis de Ambiente (`.env`)
Copie o modelo de exemplo ou edite o `.env`:
```bash
cp .env.example .env
```
Variáveis principais:
```ini
API_ESTOQUE_URL=http://127.0.0.1:8000
N8N_WEBHOOK_URL=https://n8n.ipumirimportas.com.br/webhook/alerta-estoque
LLM_PROVIDER=mock   # Opções: 'mock', 'gemini', 'openai', 'groq', 'ollama'
GEMINI_API_KEY=sua_chave_opcional_aqui
```

> **Dica:** O provedor padrão é `mock`, que permite executar e avaliar 100% da máquina de estados, chamadas de ferramentas, validações e automação sem custos ou chaves de API. Ao inserir uma chave (ex: `GEMINI_API_KEY`), basta alterar `LLM_PROVIDER=gemini`.

### 4.3. Inicialização da API de Estoque
Em um terminal (ou via script auxiliar):
```bash
./scripts/start_api.sh
# Ou manualmente:
cd api-estoque && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Verifique se a API está respondendo em: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) ou acesse o Swagger em [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 4.4. Execução Interativa do Agente (CLI)
Com a API rodando, em outro terminal execute:
```bash
python scripts/run_agent.py
```
O console interativo disponibiliza atalhos rápidos:
- Digite `1` para testar o **Cenário 1** (`PRD-001`);
- Digite `2` para testar o **Cenário 2** (`PRD-999`);
- Digite `3` para testar o **Cenário 3** (Pergunta conceitual);
- Ou faça qualquer pergunta livremente em linguagem natural!

Consulta pontual via parâmetro:
```bash
python scripts/run_agent.py --query "Qual a situação de estoque do produto PRD-001?"
```

### 4.5. Execução dos Testes Automatizados (Pytest)
Para rodar a suíte completa com 8 testes cobrindo todos os cenários e critérios:
```bash
pytest -v tests/test_agente.py
```

### 4.6. Execução Automatizada e Geração de Evidências
```bash
python scripts/run_evaluation_tests.py
```
Esse script inicializa a API automaticamente em segundo plano, executa os 3 cenários obrigatórios e os cenários complementares, validando os retornos e gravando relatórios detalhados na pasta `evidencias/`.

---

## 5. Automação Complementar no n8n

O projeto integra-se diretamente à instância do **n8n** hospedada em:  
👉 **`https://n8n.ipumirimportas.com.br`**

- **Arquivo exportado do Workflow:** [`n8n/workflow_alerta_estoque.json`](file:///home/leandro/projetos/MiniProjeto2/n8n/workflow_alerta_estoque.json)
- **Documentação completa do n8n:** Consulte [`n8n/README_N8N.md`](file:///home/leandro/projetos/MiniProjeto2/n8n/README_N8N.md) para detalhes de importação, nós e roteamento.

### Troca Efetiva de Dados
1. **Envio (Python -> n8n):** O agente envia um payload JSON contendo código, produto, quantidade atual, estoque mínimo, status e recomendação;
2. **Processamento (n8n):** O n8n formata o alerta, gera um identificador único (`alerta_id: ALT-XXXX`), calcula o déficit e define o SLA;
3. **Retorno (n8n -> Python):** O n8n responde com status `200 OK` e o protocolo de recebimento, que é registrado no estado do agente.

---

## 6. Evidências dos Testes Mínimos Obrigatórios (Seção 4.6)

Os registros detalhados de execução estão disponíveis no diretório [`evidencias/`](file:///home/leandro/projetos/MiniProjeto2/evidencias/):

| Cenário | Descrição e Entrada | Comportamento Esperado | Resultado Observado | Evidência Técnica |
|---|---|---|---|---|
| **Cenário 1: Análise de Estoque** | *"Analise a situação de estoque do produto PRD-001..."* | Identificar `PRD-001` (Mouse sem fio), constatar 5 un disponíveis contra 10 un de mínimo, classificar como **BAIXO**, calcular déficit de 5 un e acionar o n8n. | Diagnóstico exato emitido com base nos dados reais da API e confirmação de alerta ao n8n. | [cenario_1_analise_estoque.md](file:///home/leandro/projetos/MiniProjeto2/evidencias/cenario_1_analise_estoque.md) |
| **Cenário 2: Produto Inexistente** | *"Qual é a quantidade disponível do produto PRD-999?"* | Consultar a API, receber `HTTP 404`, tratar a ausência de dados sem alucinar. | Resposta informando que o produto não existe no catálogo, sem dados inventados. | [cenario_2_produto_inexistente.md](file:///home/leandro/projetos/MiniProjeto2/evidencias/cenario_2_produto_inexistente.md) |
| **Cenário 3: Comportamento Alternativo** | *"O que é estoque de segurança e para que ele serve?"* | Responder com precisão teórica sem realizar chamadas desnecessárias à API. | Explicação conceitual fornecida diretamente pelo agente; ferramenta de API não invocada (`dados_consulta: null`). | [cenario_3_comportamento_alternativo.md](file:///home/leandro/projetos/MiniProjeto2/evidencias/cenario_3_comportamento_alternativo.md) |
| **Cenário Extra: Falha 503** | *"Verifique o status do produto PRD-503."* | Tratar a simulação de indisponibilidade da API sem crash. | Mensagem clara orientando o usuário sobre a indisponibilidade temporária. | [cenario_4_servico_indisponivel_503.md](file:///home/leandro/projetos/MiniProjeto2/evidencias/cenario_4_servico_indisponivel_503.md) |
| **Cenário Extra: Webhook n8n** | Teste de disparo direto de alerta crítico para `PRD-008`. | Formatar e transmitir payload para o webhook. | Payload recebido e processado com sucesso. | [cenario_5_integracao_n8n.md](file:///home/leandro/projetos/MiniProjeto2/evidencias/cenario_5_integracao_n8n.md) |

---

## 7. Confiabilidade, Segurança e Supervisão Humana

- **Validação de Entrada:** Regex obrigatória (`^PRD-[0-9]{3}$`) antes de qualquer consulta, bloqueando entradas malformadas localmente.
- **Prevenção de Alucinação:** A resposta conclusiva é derivada estritamente dos campos retornados pela API oficial (`quantidade_atual`, `estoque_minimo`, `nome`).
- **Condição de Parada (Stopping Condition):** O grafo possui controle de iterações (`MAX_ITERACOES = 5`) e encerramento obrigatório no nó final, impedindo qualquer execução indefinida.
- **Proteção de Segredos:** Chaves de API e URLs são mantidas no arquivo `.env`, o qual está registrado no `.gitignore`.
- **Supervisão Humana em Operações Sensíveis:** A API permite cadastro via `POST /produtos`. O agente foi parametrizado para apenas executar leituras (`GET`), sendo exigida confirmação e intervenção humana deliberada para qualquer mutação de dados.

---

## 8. Principais Limitações da Aplicação

1. **Persistência de Dados em JSON Local:** A API simulada grava em um arquivo JSON único (`data/produtos.json`), o que não suporta concorrência distribuída nem transações ACID de um SGBD corporativo (PostgreSQL, MySQL).
2. **Dependência de Rede Local para a API:** A API de estoque roda localmente (`http://127.0.0.1:8000`). Para que o n8n em nuvem realize chamadas ativas de volta à API local, seria necessário expor a máquina via túnel reverso (ex: ngrok/Cloudflare Tunnel), o que não é recomendado em desenvolvimento sem autenticação.
3. **Escopo Semântico de Catálogo:** O agente reconhece produtos por código direto (`PRD-XXX`). Para consultas puramente textuais de produtos sem código (ex: "verifique se tem mouse"), o agente lista os produtos da categoria ou solicita o código exato.

---

## 9. Vídeo Demonstrativo da Aplicação

- **Roteiro Estruturado:** Consulte [`ROTEIRO_VIDEO.md`](file:///home/leandro/projetos/MiniProjeto2/ROTEIRO_VIDEO.md) para o guia minuto a minuto (com menos de 5 minutos) detalhando o que falar e demonstrar.
- **Link do Vídeo Demonstrativo:**  
  👉 **`[COLOQUE O LINK DO SEU VÍDEO NO YOUTUBE / GOOGLE DRIVE AQUI]`**

---

## 10. Estrutura de Arquivos do Projeto

```text
MiniProjeto2/
├── api-estoque/                # Repositório oficial da API FastAPI do professor
│   ├── app/                    # Código-fonte da API (main, models, repository, services)
│   ├── data/                   # Arquivo de persistência produtos.json
│   └── tests/                  # Testes da API (55 passed)
├── src/                        # Código-fonte do Agente de IA
│   ├── __init__.py
│   ├── config.py               # Configurações e leitura do .env
│   ├── tools/                  # Ferramentas Python do agente
│   │   ├── __init__.py
│   │   └── estoque_tools.py    # Ferramentas consultar_produto e disparar_alerta_n8n
│   └── agent/                  # Orquestração com LangGraph
│       ├── __init__.py
│       ├── state.py            # Estado compartilhado (AgenteEstoqueState)
│       ├── prompts.py          # Prompt de sistema com papel, objetivo e restrições
│       ├── llm_factory.py      # Fábrica de LLM (Gemini, OpenAI, Groq, Mock)
│       ├── nodes.py            # Nós funcionais e transições condicionais
│       └── graph.py            # Montagem e compilação do grafo LangGraph
├── n8n/                        # Automação Complementar
│   ├── README_N8N.md           # Guia detalhado da automação n8n
│   └── workflow_alerta_estoque.json  # Workflow exportado em formato JSON
├── tests/                      # Testes automatizados com Pytest
│   ├── __init__.py
│   └── test_agente.py          # Suíte de testes dos 3 cenários + confiabilidade
├── evidencias/                 # Registros e logs dos cenários de teste
│   ├── cenario_1_analise_estoque.md
│   ├── cenario_2_produto_inexistente.md
│   ├── cenario_3_comportamento_alternativo.md
│   ├── cenario_4_servico_indisponivel_503.md
│   └── cenario_5_integracao_n8n.md
├── scripts/                    # Scripts de apoio e execução
│   ├── run_agent.py            # CLI interativa para operar o agente
│   ├── run_evaluation_tests.py # Execução e gravação automática de evidências
│   └── start_api.sh            # Script para iniciar a API de estoque
├── .env.example                # Modelo de variáveis de ambiente
├── .gitignore                  # Arquivos ignorados no Git
├── requirements.txt            # Dependências do projeto
├── ROTEIRO_VIDEO.md            # Roteiro para gravação do vídeo em até 5 minutos
└── README.md                   # Documentação completa do projeto
```
