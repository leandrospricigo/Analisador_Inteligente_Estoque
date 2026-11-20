#!/usr/bin/env python3
"""Script de execução interativa do Analisador Inteligente de Estoque."""

import argparse
import sys
from pathlib import Path

# Garante que a raiz do projeto esteja no sys.path
PROJETO_ROOT = Path(__file__).resolve().parent.parent
if str(PROJETO_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJETO_ROOT))

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from src.agent.graph import executar_agente
from src.config import API_ESTOQUE_URL, LLM_PROVIDER, N8N_WEBHOOK_URL

console = Console()


def imprimir_cabecalho():
    texto = f"""[bold cyan]Analisador Inteligente de Estoque[/bold cyan]
[dim]Projeto Avaliativo - Agentes de IA com LangGraph[/dim]

• [bold]API de Estoque:[/bold] {API_ESTOQUE_URL}
• [bold]Webhook n8n:[/bold] {N8N_WEBHOOK_URL}
• [bold]Provedor LLM:[/bold] {LLM_PROVIDER}

[italic]Digite sua solicitação ou escolha um dos comandos de apoio:[/italic]
  • [yellow]1[/yellow] - Testar Cenário 1 (Análise de Estoque: PRD-001)
  • [yellow]2[/yellow] - Testar Cenário 2 (Produto Inexistente: PRD-999)
  • [yellow]3[/yellow] - Testar Cenário 3 (Comportamento Alternativo: Pergunta Conceitual)
  • [yellow]sair[/yellow] ou [yellow]exit[/yellow] - Encerrar a aplicação
"""
    console.print(Panel(texto, title="🤖 Agente de Suprimentos", border_style="cyan"))


def processar_pergunta(pergunta: str):
    console.print(f"\n[bold green]Usuário:[/bold green] {pergunta}")
    console.print("[dim]Executando fluxo LangGraph...[/dim]")

    try:
        resultado = executar_agente(pergunta)
        resposta_final = resultado.get("resposta_final", "Nenhuma resposta gerada.")
        iteracoes = resultado.get("iteracoes", 0)
        alerta_n8n = resultado.get("alerta_n8n_enviado", False)

        console.print(
            f"[dim]Ciclos de execução: {iteracoes} | Alerta n8n: {'Enviado ✅' if alerta_n8n else 'Não disparado / Não crítico'}[/dim]\n"
        )
        console.print(Panel(Markdown(resposta_final), title="💡 Diagnóstico do Agente", border_style="green"))

    except Exception as exc:
        console.print(f"[bold red]Erro durante a execução do agente:[/bold red] {exc}")


def modo_interativo():
    imprimir_cabecalho()
    atalhos = {
        "1": "Por favor, consulte a situação de estoque do produto PRD-001 e me diga se precisa de reposição.",
        "2": "Qual é a quantidade disponível do produto PRD-999?",
        "3": "O que é estoque de segurança e para que serve?",
    }

    while True:
        try:
            entrada = console.input("[bold blue]Pergunta > [/bold blue]").strip()
            if not entrada:
                continue
            if entrada.lower() in ("sair", "exit", "quit"):
                console.print("[yellow]Encerrando o agente. Até logo![/yellow]")
                break

            pergunta = atalhos.get(entrada, entrada)
            processar_pergunta(pergunta)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Execução interrompida pelo usuário.[/yellow]")
            break


def main():
    parser = argparse.ArgumentParser(description="CLI do Analisador Inteligente de Estoque")
    parser.add_argument("--query", "-q", type=str, help="Executa uma consulta pontual sem entrar no modo interativo")
    args = parser.parse_args()

    if args.query:
        processar_pergunta(args.query)
    else:
        modo_interativo()


if __name__ == "__main__":
    main()
