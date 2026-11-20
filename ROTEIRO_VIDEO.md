# Roteiro para Gravação do Vídeo Demonstrativo (Até 5 Minutos)

> **Instrução Oficial (Seção 5.4 do Projeto Avaliativo):**  
> *"Cada aluno ou grupo deverá produzir um único vídeo demonstrativo, com duração máxima de cinco minutos, contemplando os elementos descritos a seguir:  
> 1. Problema de análise de estoque e o objetivo da aplicação;  
> 2. Arquitetura e funcionamento do LangGraph;  
> 3. Demonstração da ferramenta integrada à API;  
> 4. Automação complementar desenvolvida no n8n;  
> 5. Tratamento de erro, limite ou supervisão do agente."*

---

## ⏱️ Cronograma e Divisão de Tempo Sugerida

| Bloco | Tema | Tempo Estimado |
|---|---|---|
| **Parte 1** | Abertura, Apresentação e Problema de Negócio | 00:00 a 00:45 (45s) |
| **Parte 2** | Arquitetura do Agente e Grafo no LangGraph | 00:45 a 01:45 (60s) |
| **Parte 3** | Demonstração Prática: Ferramenta integrada à API (Cenário 1 e 3) | 01:45 a 03:00 (75s) |
| **Parte 4** | Automação Complementar no n8n (Troca de Dados e Notificação) | 03:00 a 04:00 (60s) |
| **Parte 5** | Confiabilidade, Tratamento de Falhas (404/503), Supervisão e Fechamento | 04:00 a 04:55 (55s) |

---

## 🎬 Script Passo a Passo (O Que Falar e O Que Mostrar)

### PARTE 1: Apresentação e Problema de Negócio (00:00 - 00:45)
- **O que mostrar na tela:** O slide inicial ou o arquivo `README.md` aberto no VS Code.
- **O que falar:**  
  > *"Olá professor e colegas! Meu nome é [Seu Nome] e hoje apresento o projeto avaliativo do curso Agentes de IA: o **Analisador Inteligente de Estoque**.*  
  > *O objetivo desta aplicação é resolver o desafio clássico de controle de suprimentos: a equipe precisa acompanhar constantemente o estoque de produtos, identificar itens em risco de ruptura (*stockout*) e tomar decisões ágeis de reposição sem depender de análises manuais.*  
  > *Para isso, desenvolvemos um agente inteligente que combina **Python**, orquestração com **LangGraph**, integração com a **API de Estoque em FastAPI** e uma automação complementar no **n8n**."*

---

### PARTE 2: Arquitetura e Funcionamento do LangGraph (00:45 - 01:45)
- **O que mostrar na tela:** O arquivo `src/agent/graph.py` ou o diagrama Mermaid do fluxo no `README.md`.
- **O que falar:**  
  > *"Vamos observar a arquitetura do nosso agente. Utilizamos o framework **LangGraph** para criar uma máquina de estados finita, segura e determinística.*  
  > *O nosso fluxo é composto por:*  
  > *1. **Estado Compartilhado (`AgenteEstoqueState`):** onde armazenamos as mensagens, o código do produto, os dados da API, a classificação do estoque e o status do n8n.*  
  > *2. **Nó 1 - `no_interpretador_llm`:** onde o modelo de linguagem interpreta a intenção do usuário.*  
  > *3. **Transição Condicional (`transicao_decisao`):** aqui o agente decide de forma autônoma: se for uma pergunta sobre dados de produtos, ele invoca a ferramenta; se for uma pergunta puramente conceitual, ele segue direto para a resposta sem chamadas desnecessárias.*  
  > *4. **Nó 2 - `no_executar_ferramenta`:** onde a chamada HTTP à API é realizada e, se o estoque for crítico, o webhook do n8n é disparado.*  
  > *5. **Nó 3 - `no_sintetizar_resposta`:** que elabora o relatório fundamentado nos dados reais.*  
  > *Possuímos também uma condição de encerramento estrita com limite máximo de iterações, garantindo que o agente jamais entre em loop infinito."*

---

### PARTE 3: Demonstração Prática da Ferramenta e API (01:45 - 03:00)
- **O que mostrar na tela:** O terminal executando o agente:
  ```bash
  .venv/bin/python3 scripts/run_agent.py
  ```
- **O que falar e executar:**  
  > *"Vamos agora à demonstração prática.*  
  > *Primeiro, vamos testar o **Cenário 1**: Análise do produto `PRD-001` (Mouse sem fio)."*  
  > *(Digite a opção 1 ou a pergunta e dê Enter)*  
  > *"Vejam que o agente acionou a ferramenta `consultar_produto` via requisição HTTP na nossa API FastAPI local. A API retornou que temos 5 unidades e o mínimo é 10. O agente diagnosticou o estoque como **BAIXO**, calculou o déficit de 5 unidades e fundamentou a resposta estritamente nos dados oficiais.*  
  > *Agora vamos demonstrar o **Cenário 3 (Comportamento Alternativo)**, fazendo uma pergunta conceitual: 'O que é estoque de segurança e para que serve?'"*  
  > *(Digite a opção 3 ou a pergunta e dê Enter)*  
  > *"Percebam que o agente respondeu conceitualmente com precisão técnica e **não fez nenhuma consulta desnecessária à API**, poupando processamento e seguindo a transição condicional corretamente."*

---

### PARTE 4: Automação Complementar no n8n (03:00 - 04:00)
- **O que mostrar na tela:** O navegador com o fluxo aberto na instância `https://n8n.ipumirimportas.com.br` e o arquivo `n8n/README_N8N.md`.
- **O que falar:**  
  > *"A quarta exigência do projeto é a automação complementar no **n8n**. Disponibilizamos o workflow na nossa instância em `https://n8n.ipumirimportas.com.br`.*  
  > *Como funciona a integração?*  
  > *Quando o agente Python detecta que um produto está com estoque BAIXO ou ESGOTADO, a ferramenta `disparar_alerta_n8n` envia um `POST` no formato JSON para o webhook do n8n.*  
  > *No n8n, o nó de código calcula a gravidade do alerta, gera um protocolo exclusivo `alerta_id`, classifica o SLA de compras (2 horas para itens esgotados e 24 horas para itens baixos) e devolve a confirmação com HTTP 200 ao agente Python.*  
  > *Temos aqui a troca efetiva e observável de dados entre a aplicação Python e o n8n, com o arquivo exportado em JSON versionado no repositório."*

---

### PARTE 5: Confiabilidade, Tratamento de Falhas e Conclusão (04:00 - 05:00)
- **O que mostrar na tela:** Terminal executando a consulta do produto `PRD-999` e `PRD-503`, ou rodando `pytest`.
- **O que falar e executar:**  
  > *"Por fim, abordamos os requisitos de **Confiabilidade, Segurança e Supervisão**.*  
  > *1. **Produto Inexistente (Cenário 2):** Ao consultar `PRD-999`, a ferramenta trata o erro 404 da API e informa ao usuário a ausência do produto, sem inventar dados ou alucinar.*  
  > *2. **Falhas de Serviço:** Testamos também o código `PRD-503`, e o agente relata com transparência a indisponibilidade temporária do serviço.*  
  > *3. **Supervisão Humana:** Nosso agente possui salvaguarda que impede mutações de banco de dados (`POST`) sem aprovação humana expressa.*  
  > *4. **Credenciais:** Todas as chaves e variáveis sensíveis são protegidas via `.env`.*  
  > *Rodando o comando `pytest tests/test_agente.py`, vemos que todos os 8 testes unitários e de integração passam com 100% de sucesso.*  
  > *Com isso, cumprimos todos os requisitos do projeto avaliativo: LangGraph funcional, ferramentas com API FastAPI, automação n8n, suíte de testes e documentação completa. Muito obrigado!"*

---

## 💡 Dicas Importantes para a Gravação
1. **Duração:** Fique atento para **NÃO ultrapassar 5 minutos** (o critério 8 da avaliação penaliza vídeos acima de 5 min).
2. **Resolução de Tela:** Grave em 1080p (Full HD) com fonte do terminal e do VS Code legível.
3. **Áudio:** Use um microfone claro e sem ruídos de fundo.
4. **Hospedagem:** Suba o vídeo no YouTube (como "Não Listado") ou Google Drive (com permissão "Qualquer pessoa com o link pode visualizar") e insira o link no `README.md` antes de submeter no AVA!
