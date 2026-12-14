# Evidências do incremento

Cada referência L remete a uma linha do documento original requisitos.md. Linhas compostas permanecem pendentes se houver parte incompleta. Testes em tests/test_sale.py.

|Prioridade|Requisito|Arquivo|Teste ou evidência|Estado|
|---|---|---|---|---|
|P0|Migrações e leitura|alembic/versions|upgrade head e check|testado localmente|
|P0|Escopo de loja e gerente|application|test_scope|testado localmente|
|P0|CI|.github/workflows/check.yml|execução no GitHub pendente|implementado|
|P1|Reserva de licença|application|test_last, test_cancel_coupon|testado localmente|
|P1|Fluxo financeiro sintético|workers, providers|test_sale, test_timeout, test_late|testado localmente|
|P1|Cálculo e rateio|domain|test_money|testado localmente|
|P1|Webhook e sessão|web|test_web, test_sale|testado localmente|
|P1|Checkout Orders oficial|providers|sem credenciais e contrato confirmado|bloqueado externamente|
|P1|Conexão Discord e OAuth|discord_app, web|test_commands local apenas|bloqueado externamente|
|P1|Carrinho multiproduto, crédito, reversão parcial|application|test_multicart, test_web_basket, test_credit_reversal|testado localmente|
|P1|Estorno parcial sintético, resposta perdida e reconciliação|providers/returns.py|test_reconcile_refunds|testado localmente|
|P1|Envio e confirmação oficiais de estornos|providers/returns.py|faltam contas de teste|bloqueado externamente|
|P2|TXT e concessões de cargo|discord_app/roles.py, application|test_file, test_roles|testado localmente|
|P2|Login, exportação e solicitação de exclusão|web|test_oauth_privacy com Discord sintético|testado localmente|
|P3|Stripe e PayPal sintéticos|providers/alternative.py|test_hosted, test_signatures|testado localmente|
|P3|Indicação, carência, cashback, saque manual|application|test_multicart, test_payout|testado localmente|
|P2|Reserva e cancelamento no painel|web|test_browser 390 e 1280|testado localmente|
|P2|Chamados e resposta|web|sem teste dedicado|implementado|
|P2|Outras entregas, LGPD, disputas, métricas, permissões completas|SECURITY.md|análise parcial|pendente|
|P3|Premium, níveis, recorrência, pacotes, pré-venda e idiomas|requisitos.md|sem execução|pendente|
|P4|Restauração sintética|scripts/restore-test.sh|389 pedidos, 321 alocações e 151867 centavos iguais|testado localmente|
|P4|Carga em 4 vCPU AMD EPYC 9V74, serialização por produto|scripts/load.py|100 reservas, concorrência 10, 188,9/s, p50 44 ms, p95 90,2 ms, p99 125,4 ms, zero erros|testado localmente|
|P4|Staging e produção|docs/operacao.md|não liberar|pendente|

## Cobertura conservadora do documento

|Linha|Prioridade|Requisito original abreviado|Arquivo de referência|Evidência do requisito integral|Estado|
|---|---|---|---|---|---|
|L9|P0|1. Se houver repositório, leia as instruções locais, a árvore, o histórico recente, o estado do Git, as dependência…|[original](requisitos.md#L9)|sem validação integral|pendente|
|L10|P0|2. Antes do primeiro patch, apresente arquitetura, fluxo de compra, decisões técnicas, riscos e plano por etapas. D…|[original](requisitos.md#L10)|sem validação integral|pendente|
|L11|P0|3. Confirme as versões estáveis, dependências transitivas, requisitos de runtime, changelogs, políticas e contratos…|[original](requisitos.md#L11)|sem validação integral|pendente|
|L12|P0|4. Mantenha docs/escopo.md com uma linha por requisito, prioridade, arquivo, teste, evidência e estado. Use os esta…|[original](requisitos.md#L12)|sem validação integral|pendente|
|L13|P0|5. Em Git, use uma branch por melhoria, commits pequenos com Conventional Commits e revisão por diff. Inclua modelo…|[original](requisitos.md#L13)|sem validação integral|pendente|
|L30|P0|O lojista executa /config iniciar, vincula o recebedor no painel, cria a categoria “Cursos” com /categoria criar, c…|[original](requisitos.md#L30)|sem validação integral|pendente|
|L34|P0|Adote um monólito modular com três pontos de entrada que compartilham o domínio e o banco. O bot atende interações …|[original](requisitos.md#L34)|sem validação integral|pendente|
|L36|P0|Ofereça também um modo compacto supervisionado no mesmo processo para ambientes pequenos, sem depender de Docker ou…|[original](requisitos.md#L36)|sem validação integral|pendente|
|L40|P0|Runtime  ·  Python 3.12+ como alvo, priorizando a versão estável mais recente que passe na matriz de compatibilidad…|[original](requisitos.md#L40)|sem validação integral|pendente|
|L41|P0|Discord  ·  discord.py estável, app_commands, Cogs, Interactions e discord.ui. Adaptadores isolam diferenças de ver…|[original](requisitos.md#L41)|sem validação integral|pendente|
|L42|P0|Dados  ·  PostgreSQL suportado, SQLAlchemy 2.x assíncrono, driver compatível e Alembic. SQLite apenas para desenvol…|[original](requisitos.md#L42)|sem validação integral|pendente|
|L43|P0|Configuração  ·  Pydantic v2, pydantic-settings, .env local com python-dotenv e validação por ambiente, processo e …|[original](requisitos.md#L43)|sem validação integral|pendente|
|L44|P0|Web  ·  FastAPI, Uvicorn, HTTPX assíncrono com pool por processo. Frontend responsivo com templates e JavaScript mo…|[original](requisitos.md#L44)|sem validação integral|pendente|
|L45|P0|Qualidade  ·  pytest, pytest-asyncio, testes HTTP, testes de navegador, Ruff para lint/imports, Black para formataç…|[original](requisitos.md#L45)|sem validação integral|pendente|
|L46|P0|Operação  ·  Docker, Compose, GitHub Actions, logs JSON e métricas. Redis opcional para cache, sessões e limites co…|[original](requisitos.md#L46)|sem validação integral|pendente|
|L48|P0|Use pyproject.toml como fonte de dependências, lock reproduzível e requirements.txt gerado para hospedagens que o e…|[original](requisitos.md#L48)|sem validação integral|pendente|
|L52|P0|Local  ·  Responsabilidade…|[original](requisitos.md#L52)|sem validação integral|pendente|
|L54|P0|src/commerce/domain/  ·  Entidades, dinheiro, invariantes, políticas comerciais e máquinas de estado sem dependênci…|[original](requisitos.md#L54)|sem validação integral|pendente|
|L55|P0|src/commerce/application/  ·  Casos de uso, DTOs, autorização, portas, transações, idempotência e eventos…|[original](requisitos.md#L55)|sem validação integral|pendente|
|L56|P0|src/commerce/infrastructure/  ·  Banco, repositórios, sessões, criptografia, arquivos privados, filas e cache…|[original](requisitos.md#L56)|sem validação integral|pendente|
|L57|P0|src/commerce/providers/  ·  Mercado Pago, Stripe, PayPal, Discord Premium quando aplicável e simulador exclusivo de…|[original](requisitos.md#L57)|sem validação integral|pendente|
|L58|P0|src/commerce/discord_app/  ·  Cliente, Cogs, comandos, componentes, modais, traduções e tratamento de erros…|[original](requisitos.md#L58)|sem validação integral|pendente|
|L59|P0|src/commerce/web/  ·  API versionada, autenticação, checkout, webhooks, templates, estáticos e painel…|[original](requisitos.md#L59)|sem validação integral|pendente|
|L60|P0|src/commerce/workers/  ·  Consumidores, agendamentos, recuperação e tratamento de falhas definitivas…|[original](requisitos.md#L60)|sem validação integral|pendente|
|L61|P0|src/commerce/core/  ·  Configuração, logging, observabilidade, relógio e composição de dependências…|[original](requisitos.md#L61)|sem validação integral|pendente|
|L62|P0|alembic/, tests/, scripts/, docs/, deploy/  ·  Migrações, testes, utilitários, guias operacionais e implantação…|[original](requisitos.md#L62)|sem validação integral|pendente|
|L64|P0|Inclua os __init__.py necessários e um main.py na raiz para hospedagens simples. Disponibilize python -m commerce b…|[original](requisitos.md#L64)|sem validação integral|pendente|
|L68|P1|- Use instalação em servidor para a loja. Documente o convite com bot e applications.commands e a matriz de permiss…|[original](requisitos.md#L68)|sem validação integral|pendente|
|L69|P1|- Use comandos de guild em desenvolvimento. Para produção, forneça script de sincronização global com prévia de alt…|[original](requisitos.md#L69)|sem validação integral|pendente|
|L70|P1|- Comece sem intents privilegiados. A compra precisa funcionar sem leitura de mensagens, presença ou lista completa…|[original](requisitos.md#L70)|sem validação integral|pendente|
|L71|P1|- Verifique os canais pelo ID e pelas permissões efetivas do usuário e do bot. Trate CHANNEL_OBFUSCATED, canal ause…|[original](requisitos.md#L71)|sem validação integral|pendente|
|L72|P1|- Responda em até 3 segundos. Se houver I/O lento, faça defer cedo e escolha a privacidade na resposta inicial. Se …|[original](requisitos.md#L72)|sem validação integral|pendente|
|L73|P1|- Use Components V2 com discord.ui.LayoutView para vitrines ricas, respeitando 40 componentes totais por mensagem, …|[original](requisitos.md#L73)|sem validação integral|pendente|
|L74|P1|- Nos modais, use Label e componentes suportados como RadioGroup para variação e Checkbox para aceite explícito. Co…|[original](requisitos.md#L74)|sem validação integral|pendente|
|L75|P1|- Registre views públicas persistentes na inicialização com timeout=None, identificadores estáveis e estado recuper…|[original](requisitos.md#L75)|sem validação integral|pendente|
|L76|P1|- Priorize o celular. Use títulos curtos, preço total visível antes da confirmação, paginação, busca, controles de …|[original](requisitos.md#L76)|sem validação integral|pendente|
|L78|P2|**Jornada esperada** — O cliente abre a vitrine, filtra produtos, escolhe a variante e quantidade, revisa o carrinh…|[original](requisitos.md#L78)|sem validação integral|pendente|
|L82|P2|Implemente os grupos abaixo. Cada palavra após o grupo indica um subcomando, exceto quando a linha lista comandos i…|[original](requisitos.md#L82)|sem validação integral|pendente|
|L86|P2|/loja  ·  abrir, buscar, publicar, atualizar, status, manutencao…|[original](requisitos.md#L86)|sem validação integral|pendente|
|L87|P2|/produto  ·  criar, editar, listar, ver, preco, estoque, ativar, desativar, arquivar…|[original](requisitos.md#L87)|sem validação integral|pendente|
|L88|P2|/categoria  ·  criar, editar, listar, ordenar, arquivar…|[original](requisitos.md#L88)|sem validação integral|pendente|
|L89|P2|/estoque  ·  consultar, adicionar, remover, importar, exportar, reservas, alertas, limpar…|[original](requisitos.md#L89)|sem validação integral|pendente|
|L90|P2|/carrinho  ·  ver, adicionar, alterar, remover, cupom, limpar, finalizar…|[original](requisitos.md#L90)|sem validação integral|pendente|
|L91|P2|/checkout  ·  Iniciar ou retomar a tentativa válida…|[original](requisitos.md#L91)|sem validação integral|pendente|
|L92|P2|/pedido  ·  consultar, historico, cancelar, entrega, reembolsar…|[original](requisitos.md#L92)|sem validação integral|pendente|
|L93|P2|/pagamento  ·  consultar, reconciliar, pendentes, divergencias…|[original](requisitos.md#L93)|sem validação integral|pendente|
|L94|P2|/cupom  ·  criar, editar, listar, ativar, desativar, arquivar…|[original](requisitos.md#L94)|sem validação integral|pendente|
|L95|P2|/reembolso  ·  solicitar, listar, consultar, aprovar, rejeitar…|[original](requisitos.md#L95)|sem validação integral|pendente|
|L96|P2|/ticket  ·  abrir, assumir, adicionar, remover, fechar, reabrir, transcrever…|[original](requisitos.md#L96)|sem validação integral|pendente|
|L97|P3|/afiliado  ·  cadastrar, codigo, indicacoes, comissoes, solicitar-saque…|[original](requisitos.md#L97)|sem validação integral|pendente|
|L98|P3|/cashback  ·  saldo, extrato, usar…|[original](requisitos.md#L98)|sem validação integral|pendente|
|L99|P3|/ranking  ·  compras, gastos, indicacoes, preferencias…|[original](requisitos.md#L99)|sem validação integral|pendente|
|L100|P3|/assinatura  ·  planos, consultar, cancelar…|[original](requisitos.md#L100)|sem validação integral|pendente|
|L101|P2|/relatorio  ·  vendas, produtos, clientes, cupons, pagamentos, reembolsos, exportar…|[original](requisitos.md#L101)|sem validação integral|pendente|
|L102|P2|/config  ·  iniciar, canais, cargos, pagamentos, tema, politicas, faq, validar…|[original](requisitos.md#L102)|sem validação integral|pendente|
|L103|P2|/admin  ·  diagnostico, auditoria, filas, reprocessar, revisoes…|[original](requisitos.md#L103)|sem validação integral|pendente|
|L104|P2|/privacidade  ·  consultar, exportar, corrigir, excluir, desvincular…|[original](requisitos.md#L104)|sem validação integral|pendente|
|L105|P2|Comandos individuais  ·  /perfil, /compras, /saldo, /faq, /suporte, /termos, /status, /ping, /help…|[original](requisitos.md#L105)|sem validação integral|pendente|
|L107|P2|No painel e no bot, ações destrutivas como limpar estoque, arquivar produto em venda e reembolsar exigem prévia do …|[original](requisitos.md#L107)|sem validação integral|pendente|
|L109|P2|Aplique autocomplete com isolamento por loja e permissões. Por padrão, o cliente acessa somente os próprios pedidos…|[original](requisitos.md#L109)|sem validação integral|pendente|
|L113|P2|- Cadastre ID, SKU por loja, categoria, nome, descrição, tags, mídia, variantes, preço normal/promocional, datas de…|[original](requisitos.md#L113)|sem validação integral|pendente|
|L114|P2|- Suporte conteúdo digital, arquivo, chave individual, licença, cargo, serviço, produto físico, conteúdo personaliz…|[original](requisitos.md#L114)|sem validação integral|pendente|
|L115|P2|- Mantenha carrinho persistente por cliente, loja e moeda, com expiração e controle de versão. Recalcule todos os p…|[original](requisitos.md#L115)|sem validação integral|pendente|
|L116|P2|- Suporte cupons fixos, percentuais e de frete, com janela de validade, valor mínimo, limite global e individual, S…|[original](requisitos.md#L116)|sem validação integral|pendente|
|L117|P2|- Use inteiros em unidades mínimas com código de moeda ou Decimal quantizado. Proíba float, inclusive na desseriali…|[original](requisitos.md#L117)|sem validação integral|pendente|
|L118|P2|- Registre movimentos de entrada, ajuste, reserva, consumo, perda e devolução com motivo. Defina disponível como sa…|[original](requisitos.md#L118)|sem validação integral|pendente|
|L119|P2|- Permita importação com validação, limite, prévia, deduplicação e relatório de erros por linha. Exporte por padrão…|[original](requisitos.md#L119)|sem validação integral|pendente|
|L120|P2|- Em manutenção ou loja fechada, bloqueie novas compras e explique o motivo. Continue recebendo eventos e atendendo…|[original](requisitos.md#L120)|sem validação integral|pendente|
|L124|P2|Projete um diagrama de entidades e migrações reais. Cubra, pelo menos, estas famílias de tabelas.…|[original](requisitos.md#L124)|sem validação integral|pendente|
|L128|P2|Organização  ·  guilds, users, guild_customers, store_settings, staff_grants, gateway_accounts, policy_versions, po…|[original](requisitos.md#L128)|sem validação integral|pendente|
|L129|P2|Comércio  ·  categories, products, product_variants, bundles, bundle_items, price_rules, inventory, inventory_items…|[original](requisitos.md#L129)|sem validação integral|pendente|
|L130|P2|Compra  ·  carts, cart_items, orders, order_items, order_transitions, coupons, coupon_redemptions…|[original](requisitos.md#L130)|sem validação integral|pendente|
|L131|P2|Financeiro  ·  payment_attempts, payment_events, refunds, refund_items, disputes, reconciliation_cases, ledger_acco…|[original](requisitos.md#L131)|sem validação integral|pendente|
|L132|P2|Entrega  ·  fulfillments, delivery_attempts, entitlements, access_grants, shipments, subscriptions, subscription_cy…|[original](requisitos.md#L132)|sem validação integral|pendente|
|L133|P3|Relacionamento  ·  tickets, ticket_participants, ticket_events, transcripts, faq, loyalty_tiers, cashback_accounts,…|[original](requisitos.md#L133)|sem validação integral|pendente|
|L134|P2|Operação  ·  audit_logs, notification_preferences, notifications, idempotency_keys, inbox_events, outbox_events, jo…|[original](requisitos.md#L134)|sem validação integral|pendente|
|L136|P2|Defina chaves estrangeiras, índices alinhados às consultas, restrições únicas, checks, versionamento e exclusão lóg…|[original](requisitos.md#L136)|sem validação integral|pendente|
|L138|P2|Admita que várias lojas possam pertencer ao mesmo vendedor e que vendedores distintos tenham credenciais separadas.…|[original](requisitos.md#L138)|sem validação integral|pendente|
|L142|P1|Implemente OrderService com criar pedido, calcular total, reservar/liberar estoque, confirmar recebimento verificad…|[original](requisitos.md#L142)|sem validação integral|pendente|
|L146|P1|Pedido  ·  pending → awaiting_payment → paid → processing → delivered → completed. Aceite cancelled ou expired apen…|[original](requisitos.md#L146)|sem validação integral|pendente|
|L147|P1|Tentativa de pagamento  ·  creating, pending, authorized, paid, declined, cancelled, expired, unknown, partially_re…|[original](requisitos.md#L147)|sem validação integral|pendente|
|L148|P1|Reserva  ·  active → consumed, released ou expired. A mudança terminal ocorre uma única vez…|[original](requisitos.md#L148)|sem validação integral|pendente|
|L149|P1|Entrega por unidade  ·  pending, processing, available, delivered, retry_wait, unknown, manual_review, revoked…|[original](requisitos.md#L149)|sem validação integral|pendente|
|L150|P1|Reembolso  ·  requested → reviewing → approved → submitting → pending → refunded. Inclua rejected, failed e unknown…|[original](requisitos.md#L150)|sem validação integral|pendente|
|L151|P1|Disputa  ·  opened, under_review, won, lost, closed. Registre ajustes sem apagar o pagamento original…|[original](requisitos.md#L151)|sem validação integral|pendente|
|L155|P1|1. **Início.** Gere uma chave idempotente para loja, comprador, carrinho e versão. Guarde hash dos parâmetros e res…|[original](requisitos.md#L155)|sem validação integral|pendente|
|L156|P1|2. **Reserva local.** Em transação curta, trave as linhas relevantes em ordem determinística ou faça atualizações c…|[original](requisitos.md#L156)|sem validação integral|pendente|
|L157|P1|3. **Cobrança.** Crie a cobrança com a chave persistida. Se perder a resposta, marque resultado desconhecido e reco…|[original](requisitos.md#L157)|sem validação integral|pendente|
|L158|P1|4. **Baixa.** Após consulta autenticada ao provedor, trave pedido, tentativa e reservas. Confira a identidade do re…|[original](requisitos.md#L158)|sem validação integral|pendente|
|L159|P1|5. **Expiração e cancelamento.** Diferencie vencimento local, vencimento oficial e cancelamento confirmado. Em corr…|[original](requisitos.md#L159)|sem validação integral|pendente|
|L160|P1|6. **Recuperação.** Use inbox para eventos recebidos e outbox transacional para efeitos pendentes. Faça deduplicaçã…|[original](requisitos.md#L160)|sem validação integral|pendente|
|L161|P1|7. **Workers.** Use uma AsyncSession por tarefa. Processe lotes limitados com reivindicação transacional, FOR UPDAT…|[original](requisitos.md#L161)|sem validação integral|pendente|
|L162|P1|8. **Limites da atomicidade.** Não prometa entrega externa exatamente uma vez. Torne único o direito de resgate no …|[original](requisitos.md#L162)|sem validação integral|pendente|
|L166|P1|Dois itens de R$ 19,90 somam R$ 39,80. Com cupom de 10%, o desconto é R$ 3,98. Se o cliente usar R$ 5,00 de crédito…|[original](requisitos.md#L166)|sem validação integral|pendente|
|L170|P1|Defina PaymentProvider assíncrono e tipado com create_payment, get_payment, cancel_payment, refund_payment, get_ref…|[original](requisitos.md#L170)|sem validação integral|pendente|
|L174|P1|1. Pix é o método de pagamento. Para uma integração nova no Brasil, priorize o Checkout Transparente via Orders API…|[original](requisitos.md#L174)|sem validação integral|pendente|
|L175|P1|2. Abra uma página HTTPS privada a partir de um botão efêmero. Use acesso curto, opaco, vinculado à compra e ao cli…|[original](requisitos.md#L175)|sem validação integral|pendente|
|L176|P1|3. No backend, crie a order com POST /v1/orders, Bearer token, X-Idempotency-Key e external_reference persistida. C…|[original](requisitos.md#L176)|sem validação integral|pendente|
|L177|P1|4. Se a criação for assíncrona e não houver QR ainda, mostre “Preparando Pix” e aguarde atualização ou consulta lim…|[original](requisitos.md#L177)|sem validação integral|pendente|
|L178|P3|5. Configure o tópico order e a rota POST /webhooks/mercadopago/{conta_opaca}. Valide a assinatura com o SDK oficia…|[original](requisitos.md#L178)|sem validação integral|pendente|
|L179|P1|6. Persista o evento verificado e o trabalho de processamento antes de retornar 200 ou 201 rapidamente. Em falha de…|[original](requisitos.md#L179)|sem validação integral|pendente|
|L180|P1|7. Consulte GET /v1/orders/{id} com a conta correta. Para o fluxo simples de um Pix, valide processed com accredite…|[original](requisitos.md#L180)|sem validação integral|pendente|
|L181|P1|8. Use os valores de teste definidos pelo Mercado Pago para validar a criação via API. Teste a entrega de notificaç…|[original](requisitos.md#L181)|sem validação integral|pendente|
|L185|P3|- **Stripe** — Implemente Checkout hospedado, verificação de Stripe-Signature sobre os bytes originais, consulta da…|[original](requisitos.md#L185)|sem validação integral|pendente|
|L186|P3|- **PayPal** — Use Orders v2, aprovação, captura idempotente quando exigida, consulta e verificação oficial do webh…|[original](requisitos.md#L186)|sem validação integral|pendente|
|L187|P1|- **Discord** — Classifique o que pertence ao comerciante e o que monetiza recursos do próprio aplicativo. Verifiqu…|[original](requisitos.md#L187)|sem validação integral|pendente|
|L188|P1|- **Todos** — Isole rotas, credenciais, formatos, versões e tratamento de erros por provedor. Limite tamanho, duraç…|[original](requisitos.md#L188)|sem validação integral|pendente|
|L192|P2|- Crie um direito de resgate por unidade com vínculo a cliente, servidor e pedido. Disponibilize a área “Minhas com…|[original](requisitos.md#L192)|sem validação integral|pendente|
|L193|P2|- Use arquivos privados, links assinados curtos, verificação de titularidade, limite de tamanho, varredura apropria…|[original](requisitos.md#L193)|sem validação integral|pendente|
|L194|P2|- Para cargos, valide servidor, membro, permissões, hierarquia, cargo gerenciado e lista permitida antes de vender …|[original](requisitos.md#L194)|sem validação integral|pendente|
|L195|P2|- Implemente períodos configuráveis de 7, 30, 90 dias e permanente, além de renovação, tolerância, cancelamento no …|[original](requisitos.md#L195)|sem validação integral|pendente|
|L196|P2|- Para serviços e físicos, separe aceite, preparação, despacho, conclusão e devolução. Permita entregas parciais em…|[original](requisitos.md#L196)|sem validação integral|pendente|
|L197|P2|- Reembolso integral ou parcial exige pedido elegível, motivo, permissão, confirmação e chave idempotente. Reserve …|[original](requisitos.md#L197)|sem validação integral|pendente|
|L198|P2|- Para disputas, registre prazo, evidências protegidas, responsável e resultado. Evite compensação dupla entre char…|[original](requisitos.md#L198)|sem validação integral|pendente|
|L202|P2|- Tickets de compra, pagamento, suporte técnico, troca, reembolso e parceria. Crie canal ou thread privada com veri…|[original](requisitos.md#L202)|sem validação integral|pendente|
|L203|P2|- Por padrão, gere transcrição dos eventos e formulários disponíveis. Declare a cobertura. Transcrição de mensagens…|[original](requisitos.md#L203)|sem validação integral|pendente|
|L204|P3|- Perfil privado por loja com data de cadastro, histórico, total líquido, compras concluídas, estornos, cupons, pon…|[original](requisitos.md#L204)|sem validação integral|pendente|
|L205|P3|- Implemente livro-razão imutável com lançamentos balanceados por moeda e reversões compensatórias. Para cashback, …|[original](requisitos.md#L205)|sem validação integral|pendente|
|L206|P3|- Para afiliados, registre código, janela e regra de atribuição, autoindicação bloqueada, venda líquida, comissão f…|[original](requisitos.md#L206)|sem validação integral|pendente|
|L207|P2|- Rankings de compras, gastos e indicações ficam desativados por padrão. Se permitidos e ativados, use adesão explí…|[original](requisitos.md#L207)|sem validação integral|pendente|
|L208|P2|- Aplique limites por conta, servidor, recurso e operação. Detecte tentativas repetidas, abuso de reservas, cupons,…|[original](requisitos.md#L208)|sem validação integral|pendente|
|L209|P2|- Notifique sobre criação, confirmação, vencimento, entrega, falha, ticket, reembolso e baixo estoque. Respeite pre…|[original](requisitos.md#L209)|sem validação integral|pendente|
|L213|P2|Implemente um painel funcional, responsivo desde 360 px, com tema claro e escuro, navegação por teclado, contraste,…|[original](requisitos.md#L213)|sem validação integral|pendente|
|L215|P2|1. **Acesso.** Use OAuth2 Discord Authorization Code, state imprevisível de uso único, callback registrado exatamen…|[original](requisitos.md#L215)|sem validação integral|pendente|
|L216|P2|2. **Sessão.** Use sessão revogável no servidor, cookie opaco Secure, HttpOnly e SameSite adequado, rotação, expira…|[original](requisitos.md#L216)|sem validação integral|pendente|
|L217|P2|3. **Permissões.** Mostre apenas servidores autorizados em que o bot opera. Revalide titularidade, cargos e permiss…|[original](requisitos.md#L217)|sem validação integral|pendente|
|L218|P3|4. **Operação.** Entregue visão geral, produtos, categorias, variações, estoque, pedidos, pagamentos, entregas, cli…|[original](requisitos.md#L218)|sem validação integral|pendente|
|L219|P2|5. **Configuração guiada.** Permita definir nome, logo, banner, cores, textos, moeda, fuso, idioma, canais, cargos,…|[original](requisitos.md#L219)|sem validação integral|pendente|
|L220|P2|6. **Relatórios.** Calcule vendas do dia/mês, recebido bruto, descontos, taxas conhecidas, devoluções, receita líqu…|[original](requisitos.md#L220)|sem validação integral|pendente|
|L224|P2|- Documente o modelo de ameaças do checkout, painel, Discord, webhooks, uploads, importações e integrações. Valide …|[original](requisitos.md#L224)|sem validação integral|pendente|
|L225|P2|- Segredos operacionais chegam por ambiente ou gerenciador de segredos injetado no serviço. Restrinja cada processo…|[original](requisitos.md#L225)|sem validação integral|pendente|
|L226|P3|- Registre ações administrativas, alterações de preços, estoque, permissões, cupons, pagamentos, reembolsos, comand…|[original](requisitos.md#L226)|sem validação integral|pendente|
|L227|P2|- Centralize exceções. Diferencie falhas esperadas, de infraestrutura e de contrato. Informe ao usuário o que ocorr…|[original](requisitos.md#L227)|sem validação integral|pendente|
|L228|P2|- Para LGPD, registre finalidade, base legal a validar, minimização, operadores, retenção por classe e fluxo de ate…|[original](requisitos.md#L228)|sem validação integral|pendente|
|L229|P2|- Exponha GET /health para vida do processo e GET /ready para prontidão das dependências obrigatórias. Verifique ba…|[original](requisitos.md#L229)|sem validação integral|pendente|
|L230|P2|- Meça latência p50/p95/p99, tempo até primeira resposta Discord, ocorrências 429, atrasos de fila e webhooks, apro…|[original](requisitos.md#L230)|sem validação integral|pendente|
|L231|P2|- Implemente jobs persistentes para recuperar pendências no início, fechar carrinhos, expirar reservas e benefícios…|[original](requisitos.md#L231)|sem validação integral|pendente|
|L235|P4|Entregue .env.example preenchido apenas com valores não secretos e campos vazios para credenciais. Use os nomes aba…|[original](requisitos.md#L235)|sem validação integral|pendente|
|L242|P4|STORE_TIMEZONE=America/Sao_Paulo…|[original](requisitos.md#L242)|sem validação integral|pendente|
|L257|P4|ENABLED_GATEWAYS=mercadopago…|[original](requisitos.md#L257)|sem validação integral|pendente|
|L267|P4|Explique que as variáveis simples de gateway servem para um vendedor inicial. Configure as demais contas por referê…|[original](requisitos.md#L267)|sem validação integral|pendente|
|L269|P4|- **Desenvolvimento local.** Documente criação da aplicação no Developer Portal, instalação, intents, callbacks, cr…|[original](requisitos.md#L269)|sem validação integral|pendente|
|L270|P4|- **Android e Termux.** Inclua um roteiro de comandos copiáveis para extrair o projeto em $HOME/projetos, criar .ve…|[original](requisitos.md#L270)|sem validação integral|pendente|
|L271|P4|- **Wispbyte.** Forneça guia com estrutura correta do ZIP, arquivo inicial, comando, instalação de dependências, va…|[original](requisitos.md#L271)|sem validação integral|pendente|
|L272|P4|- **Linux/VPS e nuvem.** Entregue Dockerfile com imagem suportada fixada, build enxuto e usuário sem root. Inclua .…|[original](requisitos.md#L272)|sem validação integral|pendente|
|L273|P4|- **Banco e recuperação.** Versione migrações desde a primeira tabela. Use alterações compatíveis em etapas, sem cr…|[original](requisitos.md#L273)|sem validação integral|pendente|
|L274|P4|- **CI/CD.** Execute lint, formatação, tipagem, compilação, imports, testes, verificação de migrações, auditoria de…|[original](requisitos.md#L274)|sem validação integral|pendente|
|L278|P4|Use pytest, relógio controlável, fixtures sintéticas, testes de contrato e PostgreSQL real para concorrência. Teste…|[original](requisitos.md#L278)|sem validação integral|pendente|
|L282|P4|50 checkouts para a última unidade  ·  Uma reserva vencedora, nenhuma quantidade negativa e nenhuma cobrança dos pe…|[original](requisitos.md#L282)|sem validação integral|pendente|
|L283|P4|Duplo clique em finalizar e timeout depois de criar cobrança  ·  Uma tentativa lógica, mesma chave e recuperação se…|[original](requisitos.md#L283)|sem validação integral|pendente|
|L284|P4|100 notificações repetidas com dois workers  ·  Uma baixa, uma alocação por unidade, um lançamento por efeito e uma…|[original](requisitos.md#L284)|sem validação integral|pendente|
|L285|P4|Eventos fora de ordem, versões diferentes da mesma order e webhook antes de salvar o ID remoto  ·  Evento válido re…|[original](requisitos.md#L285)|sem validação integral|pendente|
|L286|P4|Assinatura inválida, replay, alteração de recurso, valor, conta, moeda ou ambiente  ·  Nenhuma liberação indevida e…|[original](requisitos.md#L286)|sem validação integral|pendente|
|L287|P4|Webhook ausente e confirmação oficial posterior  ·  Conciliação recupera o pagamento e dispara a entrega uma vez…|[original](requisitos.md#L287)|sem validação integral|pendente|
|L288|P4|Duas tentativas do mesmo pedido realmente pagas  ·  Dois recebimentos registrados, uma compra entregue e duplicidad…|[original](requisitos.md#L288)|sem validação integral|pendente|
|L289|P4|Expiração e pagamento simultâneos ou Pix tardio com estoque revendido  ·  Cliente anterior não recebe a unidade de …|[original](requisitos.md#L289)|sem validação integral|pendente|
|L290|P4|Queda após commit, antes da publicação ou após envio externo sem confirmação local  ·  Outbox recuperável e resgate…|[original](requisitos.md#L290)|sem validação integral|pendente|
|L291|P4|Carrinho expirado, preço alterado, último cupom e último saldo em duas compras  ·  Nova revisão quando necessária e…|[original](requisitos.md#L291)|sem validação integral|pendente|
|L292|P4|Duas devoluções concorrentes e chargeback posterior  ·  Total restituído conciliado, sem ultrapassar o recebido nem…|[original](requisitos.md#L292)|sem validação integral|pendente|
|L293|P4|Item já revelado, arquivo expirado, DM bloqueada e entrega parcial de pacote  ·  Recuperação privada do mesmo direi…|[original](requisitos.md#L293)|sem validação integral|pendente|
|L294|P4|Cargo preexistente, dois planos ativos ou perda de hierarquia  ·  Nenhuma remoção indevida e alerta acionável…|[original](requisitos.md#L294)|sem validação integral|pendente|
|L295|P4|Sessão revogada ou expirada, OAuth state ou iss inválido, CSRF e troca de ID de servidor  ·  Acesso negado, sessão …|[original](requisitos.md#L295)|sem validação integral|pendente|
|L296|P4|Bot sem intents privilegiados, canal oculto e botão antigo após reinício  ·  Jornada principal disponível, acesso r…|[original](requisitos.md#L296)|sem validação integral|pendente|
|L297|P4|Banco, Redis opcional, Discord ou gateway indisponível, erro 429 e fila atrasada  ·  Sem confirmação fictícia, perd…|[original](requisitos.md#L297)|sem validação integral|pendente|
|L298|P4|Modo manutenção, migração, restauração e retorno ao serviço  ·  Pedidos anteriores preservados e reconciliação conc…|[original](requisitos.md#L298)|sem validação integral|pendente|
|L299|P4|Exportação, relatório de fechamento e exclusão de dados  ·  Totais conferem por moeda e fuso. Sem credenciais, fórm…|[original](requisitos.md#L299)|sem validação integral|pendente|
|L301|P4|Acrescente testes unitários de todas as transições e cálculos, geração de casos para arredondamento e limites, test…|[original](requisitos.md#L301)|sem validação integral|pendente|
|L305|P4|Entregue repositório organizado e ZIP limpo com código-fonte integral, configurações, migrações, comandos, componen…|[original](requisitos.md#L305)|sem validação integral|pendente|
