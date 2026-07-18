# Bot de atendimento — Loja Nimbus

API de atendimento ao cliente para uma loja online fictícia. Combina busca em base de conhecimento (RAG via TF-IDF), consulta de status de pedidos e escalonamento para atendimento humano, usando tool use da API da Anthropic para que o modelo decida quando acionar cada ferramenta.

## Arquitetura

```
Cliente (HTTP / Telegram)
        |
        v
FastAPI (app/main.py)
        |
        v
app/llm.py --> Claude (tool use)
        |            |
        |            +--> get_order_status  -> app/orders.py (SQLite)
        |            +--> escalate_to_human -> app/handoff.py (log / webhook)
        |
        +--> app/rag.py (TF-IDF sobre data/faq.json)
        +--> app/memory.py (historico por sessao: Redis, fallback em memoria)
```

- `app/main.py`: rotas HTTP (`/chat`, `/webhook/telegram`, `/health`).
- `app/llm.py`: monta o prompt com contexto do RAG e roda o loop de tool use com a API da Anthropic.
- `app/rag.py`: recuperação por similaridade de cosseno (TF-IDF) sobre `data/faq.json`.
- `app/orders.py`: pedidos de exemplo em SQLite, criados na inicialização.
- `app/memory.py`: histórico de conversa por `session_id`; usa Redis se `REDIS_URL` estiver definido, senão mantém em memória do processo.
- `app/handoff.py`: registra o pedido de atendimento humano em log e opcionalmente notifica um webhook.
- `app/telegram.py`: parsing de updates e envio de mensagens via API do Telegram.

## Requisitos

- Python 3.12+
- Docker e Docker Compose (opcional, para subir com Redis)
- Chave de API da Anthropic

## Setup

### Docker

```bash
cp .env.example .env
# definir ANTHROPIC_API_KEY no .env
docker compose up --build
```

### Local

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Sem `REDIS_URL` definido, o histórico de conversa fica em memória do processo (não persiste entre reinicializações).

## API

### `GET /health`

```bash
curl http://localhost:8000/health
```

### `POST /chat`

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "cliente-123", "message": "qual o prazo de entrega?"}'
```

```json
{"reply": "O prazo padrao de entrega e de 5 a 10 dias uteis...", "escalated": false}
```

O modelo aciona a ferramenta `get_order_status` automaticamente quando a mensagem menciona um número de pedido:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "cliente-123", "message": "status do pedido 1001"}'
```

### `POST /webhook/telegram`

Endpoint para configurar como webhook do Bot API do Telegram (`setWebhook`), apontando para `https://<deploy>/webhook/telegram`.

## Testes

```bash
pytest -v
```

`tests/test_api.py` faz mock de `app.main.llm_chat`, então roda sem `ANTHROPIC_API_KEY` e sem chamadas de rede.

## Configuração

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | sim, para `/chat` | — | Chave da API da Anthropic |
| `ANTHROPIC_MODEL` | não | `claude-opus-4-8` | Modelo usado nas chamadas |
| `TELEGRAM_BOT_TOKEN` | não | — | Token do bot, necessário só para o canal Telegram |
| `REDIS_URL` | não | — | URL do Redis; sem isso, sessões ficam em memória |
| `HANDOFF_WEBHOOK_URL` | não | — | Webhook notificado quando uma conversa é escalada |
| `DATABASE_PATH` | não | `./data/orders.db` | Caminho do SQLite de pedidos |

## Deploy

Qualquer plataforma que rode um Dockerfile (Railway, Fly.io, Render) serve. Exemplo com Fly.io:

```bash
fly launch --dockerfile Dockerfile
fly secrets set ANTHROPIC_API_KEY=sk-ant-...
fly deploy
```

Para persistir sessões entre deploys, usar um Redis gerenciado (Upstash, Railway Redis) e apontar `REDIS_URL` para ele.

## CI

`.github/workflows/ci.yml` roda `pytest` a cada push/PR na branch `main`.
