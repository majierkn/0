# Orla · comércio no Discord

Versão 0.2.0 para uma loja por instância. Veja o [guia de carrinho, pagamentos, saques, cargos e privacidade](docs/versao-0.2.md). Apenas testes com dados sintéticos. **Não habilitar vendas reais.** Veja [escopo](docs/escopo.md) e [compatibilidade](docs/compatibilidade.md).

## Executar a partir da raiz do ZIP

Linux com Docker Compose v2, uv e Python 3.12. O inicializador cria .env com chave aleatória e senha do Compose somente se o arquivo estiver ausente. Preserve a chave para recuperar as licenças.

```bash
uv sync --frozen --python 3.12
source .venv/bin/activate
test -f .env || python scripts/init.py
docker compose config -q
docker build -t orla:local .
docker compose up -d --no-build api worker
curl --retry 10 --retry-connrefused -fsS http://127.0.0.1:8000/ready
docker compose exec api python -m commerce doctor
```

Em rede com CA privada confiável use o build abaixo. A montagem dura uma etapa.

```bash
docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t orla:local .
```

A página inicial fica na porta 8000. Sem OAuth somente a página de entrada e as sondas estão disponíveis. O Compose usa banco interno em volume próprio. Para encerrar sem remover dados execute `docker compose down`.

## Banco separado e compra automática

Com a mesma venv, use exclusivamente o banco descartável abaixo para a suíte. A URL de exemplo aponta para ele. A senha pública serve apenas para esse contêiner local. Os testes escrevem dados sintéticos em lojas com IDs aleatórios.

```bash
docker run -d --name commerce-test -e POSTGRES_PASSWORD=localtest -p 127.0.0.1:55432:5432 postgres:17-alpine
until docker exec commerce-test pg_isready -U postgres; do sleep 1; done
alembic upgrade head
command -v chromium || playwright install chromium
pytest -q tests/test_sale.py::test_sale
bash scripts/check.sh
python scripts/load.py
bash scripts/restore-test.sh commerce-test
```

1. O teste cadastra Python por R$ 19,90 e importa uma chave sintética cifrada.
2. Duas finalizações com o mesmo identificador e cupom DEZ geram uma reserva por R$ 17,91.
3. Uma sessão sintética envia o formulário de Pix. O teste entrega 100 notificações assinadas antes da resposta de criação.
4. O adaptador recebe respostas HTTP sintéticas. Após fechar o pool, dois consumidores disputam a consulta. Apenas uma baixa é contabilizada mesmo após 100 repetições.
5. O cliente recupera a mesma licença duas vezes. Outra conta é recusada. A solicitação e a aprovação interna congelam o resgate. Nenhum estorno externo é enviado.

Para executar sem Compose contra o banco selecionado por DATABASE_URL use `python -m commerce api`, `python -m commerce worker` e `python -m commerce bot` em processos separados, ou `python -m commerce all` para desenvolvimento com credenciais. Mantenha um único bot por shard. O teste de reinício fecha o pool, sem derrubar o processo.

## Integração manual pendente

- Crie uma aplicação de testes no Developer Portal. Instale no servidor com bot e applications.commands. Conceda Ver canal e Enviar mensagens à conta do bot na vitrine. Use comandos de aplicativo para os compradores. Não habilite intents privilegiados.
- Configure ORIGIN como origem HTTPS sem barra final, callback exato em ORIGIN/callback, CLIENT_ID e CLIENT_SECRET do OAuth Discord, BOT_TOKEN e GUILD com o ID do servidor. MANAGER e FINANCE são IDs de pessoas distintas de teste. A sessão dura uma hora. O callback exige iss igual a https://discord.com, ainda sujeito a validação oficial.
- Antes de testar Pix, confirme o contrato Orders, a conta, a disponibilidade e as políticas. Configure MP_TOKEN de teste, MP_SECRET de assinatura, SELLER com ID do recebedor e ACCOUNT com referência opaca da conta. Cadastre o tópico order apontando para ORIGIN/webhooks/mercadopago/ACCOUNT. Use somente dados homologados. O vínculo é manual no ambiente. O painel ainda não autoriza vendedores.
- Recrie os serviços após alterar .env. Confira o servidor alvo antes de executar `docker compose run --rm bot python -m commerce sync`. Isso substitui os comandos dessa aplicação no servidor de teste. Inicie com `docker compose --profile discord up -d --no-build`. Não há sincronização global.
- Lojista usa /config iniciar, /categoria criar Cursos, /produto criar com nome Acesso ao curso de Python, preço 19,90 e categoria Cursos. Importe duas licenças fictícias distintas pelo painel e execute /loja publicar.
- Comprador usa /loja abrir e reserva uma unidade no painel. /checkout retoma a área de compras. Confira o total e informe o e-mail de teste. Consulte /pedido consultar com o UUID. Somente após a consulta validada acesse /compras e resgate. Se o contrato divergir, suspenda o teste. Não force a baixa no banco.
- Teste /reembolso solicitar com motivo e /reembolso aprovar com confirmação pelo financeiro. Confira o histórico e o CSV de lançamentos. O envio ao provedor depende de REFUND_ENABLED e vem desligado. O painel soma os pagamentos e as devoluções confirmadas. Taxas externas ficam fora da soma.

Leia [operação](docs/operacao.md) antes de configurar integrações.
