#!/bin/bash
set -euo pipefail
container=${1:?Informe o contêiner PostgreSQL de testes}
db="check_$(date +%s)"
docker exec "$container" createdb -U postgres "$db"
docker exec "$container" pg_dump -U postgres -Fc postgres | docker exec -i "$container" pg_restore -U postgres -d "$db" --exit-on-error
summary() {
 docker exec "$container" psql -U postgres -d "$1" -At -v ON_ERROR_STOP=1 -c "select (select count(*) from orders),(select count(*) from stock where purchase is not null),(select coalesce(sum(amount),0) from ledger)"
}
a=$(summary postgres)
b=$(summary "$db")
test "$a" = "$b"
echo "$db pedidos|alocações|saldo em centavos $b"
