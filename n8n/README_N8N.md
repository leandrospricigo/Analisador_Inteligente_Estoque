# Automação Complementar com n8n: Notificação de Estoque Baixo ou Esgotado

Este diretório contém a automação complementar desenvolvida para o **Projeto Avaliativo de Agentes de IA**, cumprindo integralmente os requisitos da **Seção 4.4** do documento avaliativo.

---

## 1. Objetivo e Justificativa da Automação

No ciclo de gestão de estoque, a identificação de um produto esgotado ou abaixo da margem mínima de segurança exige uma ação operacional imediata. O agente em **LangGraph** é responsável por raciocinar, consultar a API e diagnosticar a situação. 

Uma vez diagnosticado o estado **BAIXO** ou **ESGOTADO**, a automação no **n8n** é acionada complementarmente via **Webhook** para:
1. Receber o payload padronizado emitido pelo agente Python;
2. Processar e classificar o nível de severidade (`CRÍTICA` para esgotados, `ALTA` para abaixo do mínimo);
3. Gerar um identificador rastreável de alerta (`alerta_id`);
4. Rotear para o canal operacional adequado (Urgência máxima com SLA de 2h vs Reposição programada com SLA de 24h);
5. Responder ao agente Python com a confirmação de recebimento e protocolo de atendimento.

---

## 2. Arquitetura do Workflow no n8n

O fluxo é composto por 6 nós funcionais conectados determinística e confiavelmente:

```mermaid
flowchart LR
    A["Webhook POST<br/>/webhook/alerta-estoque"] --> B["Code Node<br/>Processar e Formatar Alerta"]
    B --> C{"If Node<br/>Status == ESGOTADO?"}
    C -- Sim --> D["Set Node<br/>Canal Emergencial (SLA 2h)"]
    C -- Não --> E["Set Node<br/>Canal Reposição Padrão (SLA 24h)"]
    D --> F["Respond to Webhook<br/>Confirmar ao Agente (HTTP 200)"]
    E --> F
```

### Detalhamento dos Nós:

| Nó | Tipo | Função |
|---|---|---|
| **Webhook Alerta Estoque** | `n8n-nodes-base.webhook` | Recebe a requisição `POST` com os dados da análise realizada pelo agente Python. |
| **Processar e Formatar Alerta** | `n8n-nodes-base.code` | Executa script JavaScript para calcular déficit (`estoque_minimo - quantidade_atual`), gerar `alerta_id` único e montar o corpo formatado do alerta. |
| **Verificar se Esgotado** | `n8n-nodes-base.if` | Avalia condicionalmente a gravidade para direcionar a tratativa. |
| **Canal Emergencial (Esgotado)** | `n8n-nodes-base.set` | Define a tratativa para estoque zerado (`quantidade_atual == 0`), com prioridade imediata. |
| **Canal Reposição Padrão (Baixo)** | `n8n-nodes-base.set` | Define a tratativa para estoque abaixo do mínimo (`quantidade_atual < estoque_minimo`). |
| **Confirmar Recebimento** | `n8n-nodes-base.respondToWebhook` | Devolve HTTP 200 com JSON contendo o protocolo gerado para confirmação no agente Python. |

---

## 3. Como Importar e Ativar na sua Instância n8n

Sua instância n8n está disponível em:  
👉 **`https://n8n.ipumirimportas.com.br`**

### Passo a passo para importação:
1. Acesse `https://n8n.ipumirimportas.com.br` e faça login.
2. No menu lateral esquerdo, clique em **Workflows** e em seguida no botão superior **Add workflow** (ou crie um novo fluxo vazio).
3. No canto superior direito da tela do fluxo, clique no menu de opções **`...`** (três pontos) e selecione **Import from File** (ou **Import from URL / Clipboard**).
4. Selecione o arquivo [`workflow_alerta_estoque.json`](file:///home/leandro/projetos/MiniProjeto2/n8n/workflow_alerta_estoque.json) deste diretório.
5. Todos os nós e conexões serão carregados automaticamente no canvas visual.
6. Clique no botão **Save** (Salvar) no topo direito.
7. Alterne o interruptor no topo de **Inactive** para **Active** para habilitar o Webhook de Produção.

---

## 4. Endereços de Webhook Disponíveis

- **Webhook de Produção (Workflow Ativo):**
  ```text
  POST https://n8n.ipumirimportas.com.br/webhook/alerta-estoque
  ```

- **Webhook de Teste (Durante edição no Canvas do n8n):**
  ```text
  POST https://n8n.ipumirimportas.com.br/webhook-test/alerta-estoque
  ```

Para alternar entre eles, basta atualizar a variável `N8N_WEBHOOK_URL` no arquivo `.env` da aplicação Python.

---

## 5. Exemplo de Troca de Dados (Agente Python ⇄ n8n)

### A. Payload Enviado pelo Python (LangGraph) ao n8n:
```json
{
  "evento": "alerta_estoque",
  "codigo": "PRD-001",
  "nome": "Mouse sem fio",
  "quantidade_atual": 5,
  "estoque_minimo": 10,
  "status_estoque": "BAIXO",
  "justificativa": "Alerta automático: Mouse sem fio com estoque BAIXO (5 un disponíveis, mínimo de 10 un).",
  "timestamp": "2026-11-20T10:00:00.000Z",
  "origem": "Agente_LangGraph_Estoque"
}
```

### B. Payload Retornado pelo n8n ao Agente Python (HTTP 200):
```json
{
  "sucesso": true,
  "status": "alerta_processado",
  "alerta_id": "ALT-1763632800000-PRD001",
  "codigo": "PRD-001",
  "produto": "Mouse sem fio",
  "status_estoque": "BAIXO",
  "severidade": "ALTA",
  "acao": "⚠️ Solicitação de reposição programada adicionada ao lote diário",
  "sla_atendimento": "24 horas",
  "mensagem": "Alerta recebido e encaminhado aos responsáveis com sucesso pelo n8n."
}
```

---

## 6. Tratamento de Falhas e Resiliência

Caso a instância do n8n esteja temporariamente fora do ar ou haja lentidão de rede:
- A ferramenta `disparar_alerta_n8n` possui timeout controlado (`N8N_TIMEOUT_SECONDS=6.0`);
- Falhas de conexão são capturadas pelo bloco `try/except requests.exceptions.RequestException`;
- O agente não interrompe a sua execução, registrando o incidente no log interno e mantendo a resposta analítica ao usuário consistente e sem erros não tratados.
