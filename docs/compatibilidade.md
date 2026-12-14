# Compatibilidade em 14/12/2026

Referências de partida em requisitos.md, apêndice. Escolha local por disponibilidade de runtime e teste conjunto, sem extrapolar para outras versões. Python 3.12.14 e PostgreSQL 17.12. Versões 3.14, 3.15 e PostgreSQL 19 não executadas. Resolução transitiva em uv.lock. Instalação com uv, pip check, imports, mypy de domínio e providers, Alembic, pytest e Docker. Aviso de depreciação de audioop pelo discord.py. Auditoria pip-audit do requirements de runtime sem vulnerabilidades conhecidas na consulta.

- discord.py 2.7.1
- SQLAlchemy 2.1.10
- asyncpg 0.32.0
- alembic 1.20.1
- fastapi 0.168.0
- httpx 0.29.0
- pydantic 2.14.4
- pydantic-settings 2.16.4
- playwright 1.66.0

## Disponibilidade das referências

HTTP 200 indica acesso à página. As políticas, changelogs e contratos indisponíveis permanecem sem confirmação. O proxy recusou o Mercado Pago com 403. Campos de resposta e assinaturas em providers são hipóteses conservadoras para testes locais. Validar antes de qualquer uso externo.

- indisponível https://www.python.org/doc/versions/
- HTTP 200 https://pypi.org/project/discord.py/
- indisponível https://discordpy.readthedocs.io/en/stable/whats_new.html
- indisponível https://www.postgresql.org/support/versioning/
- indisponível https://www.postgresql.org/docs/current/sql-select.htm
- HTTP 200 https://pypi.org/project/SQLAlchemy/
- HTTP 200 https://pypi.org/project/alembic/
- HTTP 200 https://pypi.org/project/fastapi/
- HTTP 200 https://pypi.org/project/httpx/
- HTTP 200 https://pypi.org/project/pydantic/
- HTTP 200 https://pypi.org/project/pydantic-settings/
- indisponível https://docs.discord.com/developers/change-log
- indisponível https://docs.discord.com/developers/interactions/application-commands
- indisponível https://docs.discord.com/developers/interactions/receiving-and-responding
- indisponível https://docs.discord.com/developers/components/reference
- indisponível https://docs.discord.com/developers/topics/oauth2
- indisponível https://discord.com/blog/updated-requirements-to-how-apps-access-data-in-servers
- indisponível https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy
- indisponível https://support-dev.discord.com/hc/pt-br/articles/23810643331735-Premium-Apps-Required-Support-for-Monetizing-Apps
- indisponível https://docs.discord.com/developers/resources/entitlement
- indisponível https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-integration/websites/pix
- indisponível https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/notifications
- indisponível https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-management/status/order-status
- indisponível https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-management/status/transaction-status
- indisponível https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/integration-test/pix
- indisponível https://docs.stripe.com/checkout/fulfillment
- indisponível https://docs.stripe.com/webhooks
- indisponível https://developer.paypal.com/payment-methods/webhooks/
- indisponível https://developer.paypal.com/api/rest/webhooks/rest/
- indisponível https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html
- indisponível https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- indisponível https://wispbyte.com/pt/free-discord-bot-hosting

## Atualização 0.2.0

Inspeção do pacote oficial [mercadopago 3.7.0](https://pypi.org/project/mercadopago/3.7.0/), resources/order.py e exemplos refund_partial e refund_total em 14/12/2026. Confirma POST /v1/orders/{id}/refund, corpo ausente para devolução total e transactions com id e amount para parcial. O pacote foi consultado sem adicioná-lo às dependências. A documentação web respondeu 403 novamente. O esquema de confirmação por GET ainda precisa ser comparado com respostas oficiais. Stripe e PayPal foram exercitados com HTTPX MockTransport. Nenhum ambiente de provedor foi homologado.
