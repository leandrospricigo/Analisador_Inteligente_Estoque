"""Módulo de configuração da aplicação."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env caso exista
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Configurações da API de Estoque
API_ESTOQUE_URL = os.getenv("API_ESTOQUE_URL", "http://127.0.0.1:8000").rstrip("/")
API_TIMEOUT_SECONDS = float(os.getenv("API_TIMEOUT_SECONDS", "5.0"))

# Configurações de Integração com n8n
N8N_WEBHOOK_URL = os.getenv(
    "N8N_WEBHOOK_URL",
    "https://n8n.ipumirimportas.com.br/webhook/alerta-estoque"
).strip()
N8N_TIMEOUT_SECONDS = float(os.getenv("N8N_TIMEOUT_SECONDS", "6.0"))

# Configurações de LLM
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").lower().strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-1.5-flash").strip()
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Regras e Limites de Segurança do Agente
MAX_ITERACOES = int(os.getenv("MAX_ITERACOES", "5"))
PADRAO_CODIGO_PRODUTO = r"^PRD-[0-9]{3}$"
