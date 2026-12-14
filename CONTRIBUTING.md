# Contribuição

Crie uma branch por melhoria e use Conventional Commits. Execute bash scripts/check.sh contra PostgreSQL descartável. Gere migrações incrementais e mantenha compatibilidade com o release anterior. Após mudar dependências execute uv lock e uv export --frozen --no-dev --no-emit-project -o requirements.txt. Revise o diff e o modelo de PR. Configure proteção de main com CI obrigatória, revisão independente, sem push direto nem force push. Publicação exige aprovação e teste prévio em staging.
