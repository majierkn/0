# Operação de laboratório

## Dados e recuperação

```mermaid
erDiagram
  categories ||--o{ products : "nome lógico"
  products ||--o{ stock : guarda
  products ||--o{ orders : vende
  orders o|--o{ stock : reserva
  orders ||--o{ ledger : contabiliza
  orders ||--o{ tickets : atende
  orders o|--o{ inbox : "ID remoto"
```

A API recebe formulários e grava o inbox. A fila usa estado, next_run e attempts no pedido. O worker pega uma linha por vez com SKIP LOCKED, guarda a posse por 60 segundos e compara o prazo antes de gravar. A chamada HTTP ocorre fora da transação. Em timeout reutiliza a chave do pedido. O worker consulta pendências mesmo sem webhook. A expiração libera a reserva. Um recebimento tardio vai para revisão. O bot atende interações. Postgres é obrigatório. Redis do perfil cache ainda não é consumido.

Para atualizar, pause entradas, worker e bot, gere backup, teste restauração e aplique alembic upgrade head uma vez. Valide alembic check e /ready. Restaure apenas em ambiente isolado. Antes de religar as saídas, confronte pedidos e lançamentos com o provedor, inclusive casos review, expired e approved. Não reenvie cobranças manualmente. Volte à imagem anterior somente se o esquema for compatível. Não faça downgrade destrutivo. /health verifica o processo. /ready verifica a revisão e leitura do banco. O diagnóstico informa presença de configuração, sem autenticar contas.

Backup proposto para VPS com age instalado e chave pública de recuperação em AGE_RECIPIENT, em Bash com pipefail. Guarde a chave da aplicação separadamente.

```bash
set -eo pipefail
umask 077
docker compose exec -T db pg_dump -U postgres -Fc postgres | age -r "$AGE_RECIPIENT" -o "orla-$(date +%s).dump.age"
```

Proposta de retenção por 30 dias em cópia externa cifrada, RPO 24h e RTO 4h ainda não medidos. scripts/restore-test.sh restaura o dump sintético via pipe para outra base e compara contagens e soma. Não exercita age nem desastre regional.

## Hospedagem a validar

Em VPS aponte DNS para o proxy HTTPS, encaminhe somente à API na porta 8000, limite corpo a 300 kB e aplique limite de frequência. Desative logs de query, cookies, corpos e URLs de webhook. Restrinja Postgres por rede privada e TLS. Use limites de memória e CPU medidos em staging, reinício supervisionado e SIGTERM com tempo para finalizar transações. Railway, Render e Fly.io precisam de um serviço web, worker contínuo, bot único e etapa de migração. Use banco persistente externo e ajuste a porta da plataforma para 8000.

Wispbyte requer confirmar Python, memória, saída para Discord e Postgres, persistência, processos e HTTPS no plano. Extraia o ZIP com main.py na raiz, instale requirements.txt com hashes, defina PYTHONPATH=src e use python main.py bot. Sem HTTPS confiável mantenha API e worker em Linux separado com banco compartilhado. Confira logs sanitizados.

Termux experimental, com ZIP em Downloads após conceder acesso ao armazenamento e banco de testes remoto configurado em .env.

```bash
pkg install python unzip rust clang
mkdir -p "$HOME/projetos/orla"
cd "$HOME/projetos/orla"
unzip "$HOME/storage/downloads/orla.zip"
python -m venv .venv
. .venv/bin/activate
python -V
python -m pip --version
python -m pip install --require-hashes -r requirements.txt
python scripts/init.py
export PYTHONPATH=src
# Configure DATABASE_URL e credenciais antes de continuar
alembic upgrade head
python main.py doctor
```

Se não houver wheel para Android, confira python -m pip debug --verbose, rustc e maturin. Falhas de compilação de pydantic-core exigem revisar a matriz de versões e toolchain. Preserve o lock. Prefira Linux remoto se o aparelho não suportar o conjunto. Atendimento contínuo exige processos disponíveis.
