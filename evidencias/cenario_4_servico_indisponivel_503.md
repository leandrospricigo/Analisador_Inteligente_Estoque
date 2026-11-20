# Evidência de Teste - Cenário 4: Falha Simulada 503 (Serviço Indisponível)

- **Data/Hora de Execução:** 2026-11-20 13:06:46 UTC
- **Componente:** Tratamento de Falha 503 na Ferramenta Python
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
Verifique o status do produto PRD-503.
```

## 2. Resultado Esperado
- Consulta ao código reservado `PRD-503`;
- A API retorna `HTTP 503 Service Unavailable`;
- O agente captura o status sem falha catastrófica;
- Emissão de mensagem clara orientando o usuário sobre a indisponibilidade temporária.

## 3. Resultado Observado (Execução Real)
```text
### Falha Temporária de Serviço

A consulta para o código **PRD-503** retornou indisponibilidade do serviço (HTTP 503 - simulação determinística).

- **Diagnóstico:** A API de estoque está temporariamente impossibilitada de atender esta requisição.
- **Conduta do Agente:** Nenhuma informação falsa foi produzida. Recomenda-se tentar novamente mais tarde.
```

## 4. Evidência Técnica
```json
{
  "dados_consulta": {
  "sucesso": false,
  "erro": "servico_indisponivel",
  "status_code": 503,
  "codigo": "PRD-503",
  "mensagem": "A API de estoque reportou indisponibilidade temporária do serviço (simulação PRD-503)."
}
}
```
