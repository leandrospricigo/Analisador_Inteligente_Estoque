# Evidência de Teste - Cenário 2: Produto Inexistente

- **Data/Hora de Execução:** 2026-11-20 13:06:46 UTC
- **Componente:** Agente LangGraph + Ferramenta `consultar_produto` + Tratamento de Falha 404
- **Status:** **SUCESSO (PASS)**

---

## 1. Entrada do Usuário
```text
Qual é a quantidade disponível do produto com código PRD-999?
```

## 2. Resultado Esperado
- Extração do código `PRD-999`;
- Invocação da ferramenta `consultar_produto("PRD-999")`;
- Consulta HTTP `GET /produtos/PRD-999` retornando status **404 Not Found** com `erro: produto_nao_encontrado`;
- Tratamento controlado da ausência de dados, **sem alucinar** informações sobre o produto;
- Resposta transparente informando que o produto não consta no catálogo.

## 3. Resultado Observado (Execução Real)
```text
### Consulta de Estoque: Produto Inexistente

O código **PRD-999** não foi encontrado no catálogo de produtos cadastrados.

- **Código de Status HTTP:** 404 (Not Found)
- **Diagnóstico:** Ausência de registro no banco de dados.
- **Recomendação:** Verifique a digitação ou consulte a lista de códigos disponíveis (ex: PRD-001 a PRD-012).
```

## 4. Evidência Técnica (Estado Compartilhado do LangGraph)
```json
{
  "codigo_produto": "PRD-999",
  "iteracoes": 1,
  "dados_consulta": {
  "sucesso": false,
  "erro": "produto_nao_encontrado",
  "status_code": 404,
  "codigo": "PRD-999",
  "mensagem": "O produto com código 'PRD-999' não existe ou não está cadastrado no sistema."
}
}
```
