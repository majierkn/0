# Prompt mestre | Plataforma de vendas para Discord em Python

**Edição de 14 de dezembro de 2026 · Brasil · pt-BR · BRL · America/Sao_Paulo**

Atue como responsável pela engenharia, segurança, experiência do cliente e operação deste projeto. Construa uma aplicação Discord de vendas com painel web responsivo, checkout privado, Pix via Mercado Pago, estoque transacional, entrega recuperável e atendimento pós-venda. Entregue o código executável, os testes e as instruções de operação em português. Use este documento inteiro como especificação.

## 1. Como iniciar e conduzir o trabalho

1. Se houver repositório, leia as instruções locais, a árvore, o histórico recente, o estado do Git, as dependências, as migrações e os testes. Execute o que for seguro antes de alterar. Documente o que já funciona, o que precisa de correção e o que falta. Preserve dados, alterações locais, comandos e contratos compatíveis. Migre a base existente sem recriá-la. Em diretório vazio, inicie um projeto novo.
2. Antes do primeiro patch, apresente arquitetura, fluxo de compra, decisões técnicas, riscos e plano por etapas. Depois implemente no mesmo trabalho. Resolva escolhas técnicas reversíveis com padrões documentados. Não encerre após o plano ou a criação de pastas.
3. Confirme as versões estáveis, dependências transitivas, requisitos de runtime, changelogs, políticas e contratos oficiais do apêndice. Registre em `docs/compatibilidade.md` a data, os links, a versão avaliada, a escolhida e os testes executados. Se a rede estiver indisponível, identifique as verificações pendentes. Nunca invente um método do SDK, endpoint, campo ou resultado de teste.
4. Mantenha `docs/escopo.md` com uma linha por requisito, prioridade, arquivo, teste, evidência e estado. Use os estados pendente, implementado, testado localmente, validado em sandbox, bloqueado externamente e opcional desativado. Uma tela sem operação real permanece pendente.
5. Em Git, use uma branch por melhoria, commits pequenos com Conventional Commits e revisão por diff. Inclua modelo de PR, CI e orientações para proteger a branch principal. Preserve a branch de trabalho fornecida pelo ambiente quando necessário. Não publique, faça merge, altere produção, sincronize comandos globais ou movimente dinheiro real sem autorização.
6. Trabalhe em incrementos executáveis. Ao encontrar bloqueio externo, conclua os demais itens e deixe o teste dependente pronto para ser executado. Se houver limite de contexto, salve `PROGRESS.md` com os testes, problemas, arquivos alterados e próximo passo executável. Nunca declare o projeto pronto com entregas obrigatórias pendentes.

### Prioridades e critérios de saída

| Etapa | Escopo obrigatório | Evidência para encerrar a etapa |
|---|---|---|
| P0 — Fundação | Configuração, isolamento por servidor, permissões, PostgreSQL, migrações, CI, instalação e diagnóstico | Banco vazio e atualização de uma base anterior passam nos testes aplicáveis |
| P1 — Venda de ponta a ponta | Produto com chave única, vitrine, carrinho, cupom, reserva, Pix, webhook, consulta oficial, resgate, cancelamento, reembolso e reconciliação | Uma venda testável com reinício no meio, último item disputado e notificação repetida |
| P2 — Operação | Todos os tipos de produto, painel, tickets, relatórios, auditoria, privacidade, disputas, alertas e recuperação | Um lojista configura a loja pelo celular, atende uma falha de entrega e confere o fechamento |
| P3 — Expansão | Stripe, PayPal, fidelidade, afiliados, planos, pacotes, pré-vendas e localização | Cada módulo tem implementação, configuração independente, testes e comportamento seguro quando desativado |
| P4 — Publicação | Revisão técnica, documentação, backup restaurado, testes de carga e guias de implantação | Relatório final com evidências, riscos residuais e decisão de liberação por ambiente |

Todas as etapas integram o escopo. Recursos opcionais na operação devem vir implementados e desligáveis. Kubernetes, XLSX, telemetria externa e uma fila dedicada adicional são extensões facultativas. A ativação comercial depende da disponibilidade do produto, país, conta e provedor.

### Exemplo de uso que deve ser demonstrado no README

O lojista executa `/config iniciar`, vincula o recebedor no painel, cria a categoria “Cursos” com `/categoria criar`, cadastra “Acesso ao curso de Python” por R$ 19,90 com `/produto criar`, importa duas chaves de teste por formulário protegido e publica a vitrine com `/loja publicar`. O cliente abre `/loja abrir`, escolhe uma unidade, usa `/checkout` e acompanha `/pedido consultar`. Depois da confirmação, resgata a licença por `/compras`. O suporte testa `/reembolso solicitar` com a conta de cliente e `/reembolso aprovar` com a conta financeira. Confira o histórico e o fechamento. Use somente dados de teste.

## 2. Arquitetura e ferramentas

Adote um monólito modular com três pontos de entrada que compartilham o domínio e o banco. O bot atende interações e executa ações Discord. A API FastAPI atende checkout, webhooks, painel e OAuth2. O worker trata conciliação, expiração, notificações, relatórios e integrações. Defina qual processo consome cada fila. Evite que várias réplicas abram sessões Gateway para o mesmo shard.

Ofereça também um modo compacto supervisionado no mesmo processo para ambientes pequenos, sem depender de Docker ou Redis. Use um único loop assíncrono nesse modo, inicialização ordenada, sinalização de falhas e encerramento gracioso. Nenhuma tarefa crítica pode depender apenas da memória do processo.

| Área | Escolha técnica |
|---|---|
| Runtime | Python 3.12+ como alvo, priorizando a versão estável mais recente que passe na matriz de compatibilidade. Sem pacotes de voz |
| Discord | discord.py estável, app_commands, Cogs, Interactions e discord.ui. Adaptadores isolam diferenças de versão |
| Dados | PostgreSQL suportado, SQLAlchemy 2.x assíncrono, driver compatível e Alembic. SQLite apenas para desenvolvimento compatível |
| Configuração | Pydantic v2, pydantic-settings, .env local com python-dotenv e validação por ambiente, processo e módulo |
| Web | FastAPI, Uvicorn, HTTPX assíncrono com pool por processo. Frontend responsivo com templates e JavaScript modular ou alternativa justificada |
| Qualidade | pytest, pytest-asyncio, testes HTTP, testes de navegador, Ruff para lint/imports, Black para formatação, MyPy no domínio e contratos |
| Operação | Docker, Compose, GitHub Actions, logs JSON e métricas. Redis opcional para cache, sessões e limites compartilhados |

Use `pyproject.toml` como fonte de dependências, lock reproduzível e `requirements.txt` gerado para hospedagens que o exigem. Valide a instalação limpa e `python -m pip check`. Não mantenha dois conjuntos manuais de versões. Separe dependências de desenvolvimento. Não fixe pydantic-core manualmente para contornar incompatibilidades.

### Organização mínima

| Local | Responsabilidade |
|---|---|
| `src/commerce/domain/` | Entidades, dinheiro, invariantes, políticas comerciais e máquinas de estado sem dependências de Discord ou HTTP |
| `src/commerce/application/` | Casos de uso, DTOs, autorização, portas, transações, idempotência e eventos |
| `src/commerce/infrastructure/` | Banco, repositórios, sessões, criptografia, arquivos privados, filas e cache |
| `src/commerce/providers/` | Mercado Pago, Stripe, PayPal, Discord Premium quando aplicável e simulador exclusivo de testes |
| `src/commerce/discord_app/` | Cliente, Cogs, comandos, componentes, modais, traduções e tratamento de erros |
| `src/commerce/web/` | API versionada, autenticação, checkout, webhooks, templates, estáticos e painel |
| `src/commerce/workers/` | Consumidores, agendamentos, recuperação e tratamento de falhas definitivas |
| `src/commerce/core/` | Configuração, logging, observabilidade, relógio e composição de dependências |
| `alembic/`, `tests/`, `scripts/`, `docs/`, `deploy/` | Migrações, testes, utilitários, guias operacionais e implantação |

Inclua os `__init__.py` necessários e um `main.py` na raiz para hospedagens simples. Disponibilize `python -m commerce bot`, `api`, `worker`, `all` e `doctor` após instalar o pacote. Faça o painel e o Discord chamarem os mesmos casos de uso. Nenhum callback decide sozinho preço, autorização, pagamento ou entrega.

## 3. Aplicação Discord e experiência de compra

- Use instalação em servidor para a loja. Documente o convite com `bot` e `applications.commands` e a matriz de permissões mínimas por função. Nunca exija Administrator. Limite o contexto dos comandos globais com `integration_types` e `contexts` ou equivalentes suportados. Instalação por usuário, se oferecida, fica restrita a funções pessoais autorizadas, sem presumir acesso a um servidor.
- Use comandos de guild em desenvolvimento. Para produção, forneça script de sincronização global com prévia de alterações, confirmação e proteção contra árvore vazia. Evite sincronização em cada reconexão e exclusão ampla de comandos. Teste nomes, grupos, profundidade, traduções e limites da API.
- Comece sem intents privilegiados. A compra precisa funcionar sem leitura de mensagens, presença ou lista completa de membros. Documente a justificativa e o modo degradado de qualquer recurso adicional. Revise no portal o alcance de usuários e a renovação anual para acesso privilegiado quando aplicável.
- Verifique os canais pelo ID e pelas permissões efetivas do usuário e do bot. Trate `CHANNEL_OBFUSCATED`, canal ausente na listagem HTTP e perda de `VIEW_CHANNEL` como acesso indisponível. Preserve a configuração até confirmar exclusão. Não use o nome como evidência nem recrie o canal automaticamente. Use os endpoints oficiais de permissões se necessários e suportados.
- Responda em até 3 segundos. Se houver I/O lento, faça `defer` cedo e escolha a privacidade na resposta inicial. Se for abrir um modal, abra-o como resposta inicial válida. Tokens de interação duram 15 minutos. Para processos longos, permita retomar por comando autenticado. A expiração do token não cancela o pedido.
- Use Components V2 com `discord.ui.LayoutView` para vitrines ricas, respeitando 40 componentes totais por mensagem, inclusive os aninhados. Em V2, use Text Display, Container, Section, Thumbnail e Media Gallery onde a biblioteca permitir. Não misture `content` ou `embeds` tradicionais na mesma mensagem V2. A flag não pode ser removida depois. Para mensagens tradicionais, use `View` e uma fábrica de embeds para produto, pedido, suporte, pagamento, erro, aviso, informação e sucesso.
- Nos modais, use Label e componentes suportados como RadioGroup para variação e Checkbox para aceite explícito. Confira a compatibilidade de uploads antes de usá-los. Proíba comprovantes como meio de confirmação. Ofereça uma alternativa funcional para cada recurso indisponível.
- Registre views públicas persistentes na inicialização com `timeout=None`, identificadores estáveis e estado recuperável do banco. Nos controles privados, valide autor, servidor, mensagem ou sessão, versão do carrinho, prazo e autorização em cada clique. Use referências opacas, sem segredos em `custom_id`. Rejeite cliques repetidos ou desatualizados com uma ação para atualizar a tela.
- Priorize o celular. Use títulos curtos, preço total visível antes da confirmação, paginação, busca, controles de retorno, estados vazio/carregando/falha e alternativa textual às cores. Desative menções geradas por conteúdo do lojista. Use pt-BR por padrão e traduções en-US e es-ES com fallback.

**Jornada esperada** — O cliente abre a vitrine, filtra produtos, escolhe a variante e quantidade, revisa o carrinho em privado, aplica cupom, lê o prazo e aceita as políticas. Recebe um botão para o checkout seguro. Depois pode fechar o Discord, voltar, consultar o pedido e recuperar o mesmo item. Uma indisponibilidade deve mostrar uma ação útil e uma referência de suporte.

## 4. Comandos e gestão da loja

Implemente os grupos abaixo. Cada palavra após o grupo indica um subcomando, exceto quando a linha lista comandos independentes iniciados por barra. Não registre simultaneamente uma raiz executável e um grupo com o mesmo nome. Deixe o acesso principal à vitrine em `/loja abrir` e no botão da mensagem pública.

| Grupo | Ações |
|---|---|
| `/loja` | abrir, buscar, publicar, atualizar, status, manutencao |
| `/produto` | criar, editar, listar, ver, preco, estoque, ativar, desativar, arquivar |
| `/categoria` | criar, editar, listar, ordenar, arquivar |
| `/estoque` | consultar, adicionar, remover, importar, exportar, reservas, alertas, limpar |
| `/carrinho` | ver, adicionar, alterar, remover, cupom, limpar, finalizar |
| `/checkout` | Iniciar ou retomar a tentativa válida |
| `/pedido` | consultar, historico, cancelar, entrega, reembolsar |
| `/pagamento` | consultar, reconciliar, pendentes, divergencias |
| `/cupom` | criar, editar, listar, ativar, desativar, arquivar |
| `/reembolso` | solicitar, listar, consultar, aprovar, rejeitar |
| `/ticket` | abrir, assumir, adicionar, remover, fechar, reabrir, transcrever |
| `/afiliado` | cadastrar, codigo, indicacoes, comissoes, solicitar-saque |
| `/cashback` | saldo, extrato, usar |
| `/ranking` | compras, gastos, indicacoes, preferencias |
| `/assinatura` | planos, consultar, cancelar |
| `/relatorio` | vendas, produtos, clientes, cupons, pagamentos, reembolsos, exportar |
| `/config` | iniciar, canais, cargos, pagamentos, tema, politicas, faq, validar |
| `/admin` | diagnostico, auditoria, filas, reprocessar, revisoes |
| `/privacidade` | consultar, exportar, corrigir, excluir, desvincular |
| Comandos individuais | `/perfil`, `/compras`, `/saldo`, `/faq`, `/suporte`, `/termos`, `/status`, `/ping`, `/help` |

No painel e no bot, ações destrutivas como limpar estoque, arquivar produto em venda e reembolsar exigem prévia do impacto, confirmação vinculada ao operador com validade curta, motivo e auditoria. Nunca apague o histórico financeiro.

Aplique autocomplete com isolamento por loja e permissões. Por padrão, o cliente acessa somente os próprios pedidos. Comandos financeiros retornam uma confirmação operacional mínima ou abrem o painel autenticado. Nunca exponha saldos, segredos ou dados de terceiros em canais públicos.

### Catálogo, preços e estoque

- Cadastre ID, SKU por loja, categoria, nome, descrição, tags, mídia, variantes, preço normal/promocional, datas de vigência, moeda, unidade, status, estoque, limites por comprador, tipo de entrega, prazo, validade e referência protegida ao conteúdo. Inclua busca, filtros, prévia antes de publicar e histórico de alterações. Arquive produtos vendidos preservando o histórico.
- Suporte conteúdo digital, arquivo, chave individual, licença, cargo, serviço, produto físico, conteúdo personalizado, pacote, pré-venda e plano. Para pacotes, decomponha os itens na reserva e rateie descontos para devoluções. Informe disponibilidade futura e limites de pré-venda. Registre endereço somente no checkout protegido, quando indispensável. Inclua frete, expedição, rastreamento, devolução e entrega manual comprovada quando o tipo exigir.
- Mantenha carrinho persistente por cliente, loja e moeda, com expiração e controle de versão. Recalcule todos os preços no servidor. Ao mudar preço, disponibilidade, frete ou termos, mostre a revisão e peça novo aceite antes de cobrar. Congele linhas e condições no pedido. Edição posterior do produto não altera a compra.
- Suporte cupons fixos, percentuais e de frete, com janela de validade, valor mínimo, limite global e individual, SKU/categoria, prioridade e política de combinação. Implemente campanhas temporárias, quantidade e recorrência. Reserve usos concorrentemente e libere na expiração. Defina como arredondar, distribuir centavos residuais de modo determinístico e impedir descontos acima da base elegível.
- Use inteiros em unidades mínimas com código de moeda ou Decimal quantizado. Proíba float, inclusive na desserialização financeira. Suporte BRL, USD e EUR segregados, sem conversão implícita. Guarde timestamps em UTC e converta na apresentação e nos limites dos relatórios.
- Registre movimentos de entrada, ajuste, reserva, consumo, perda e devolução com motivo. Defina disponível como saldo físico menos reservas ativas. Imponha restrições de não negatividade e reservas menores ou iguais ao saldo. Para códigos, armazene texto cifrado e impressão HMAC com chave separada para detectar repetição. Nunca disponibilize de novo uma chave revelada.
- Permita importação com validação, limite, prévia, deduplicação e relatório de erros por linha. Exporte por padrão somente contagens e identificadores mascarados. Detecte estoque baixo, avise sem spam, ofereça lista de espera com opt-in e cancele avisos quando solicitado.
- Em manutenção ou loja fechada, bloqueie novas compras e explique o motivo. Continue recebendo eventos e atendendo pedidos existentes, entregas, reembolsos, suporte e conciliação.

## 5. Modelo de dados e fronteiras de segurança

Projete um diagrama de entidades e migrações reais. Cubra, pelo menos, estas famílias de tabelas.

| Área | Entidades persistentes |
|---|---|
| Organização | guilds, users, guild_customers, store_settings, staff_grants, gateway_accounts, policy_versions, policy_acceptances |
| Comércio | categories, products, product_variants, bundles, bundle_items, price_rules, inventory, inventory_items, stock_movements, reservations |
| Compra | carts, cart_items, orders, order_items, order_transitions, coupons, coupon_redemptions |
| Financeiro | payment_attempts, payment_events, refunds, refund_items, disputes, reconciliation_cases, ledger_accounts, ledger_entries |
| Entrega | fulfillments, delivery_attempts, entitlements, access_grants, shipments, subscriptions, subscription_cycles |
| Relacionamento | tickets, ticket_participants, ticket_events, transcripts, faq, loyalty_tiers, cashback_accounts, cashback_transactions, affiliates, referrals, affiliate_commissions, payout_requests |
| Operação | audit_logs, notification_preferences, notifications, idempotency_keys, inbox_events, outbox_events, jobs, sessions, privacy_requests |

Defina chaves estrangeiras, índices alinhados às consultas, restrições únicas, checks, versionamento e exclusão lógica apropriada. Use UUID opaco para IDs públicos. Preserve snowflakes do Discord sem perda de precisão, serializando como strings para JavaScript. Aplique `guild_id` a todos os registros da loja e chaves estrangeiras compostas para impedir vínculos entre servidores. Teste também buscas, cache, autocomplete, relatórios, tarefas e arquivos. Avalie RLS como defesa adicional, incluindo o contexto por transação em conexões reutilizadas.

Admita que várias lojas possam pertencer ao mesmo vendedor e que vendedores distintos tenham credenciais separadas. Resolva a conta recebedora no backend por vínculo verificado. Guarde referências a segredos, separe sandbox e produção e proteja tokens OAuth vinculados com criptografia e rotação. Se a operação intermediar vendedores independentes, exija o fluxo oficial de autorização do provedor e confirme a elegibilidade da conta. Não repasse valores automaticamente entre lojas.

## 6. Pedidos, concorrência e efeitos externos

Implemente `OrderService` com criar pedido, calcular total, reservar/liberar estoque, confirmar recebimento verificado, iniciar entrega, cancelar e solicitar reembolso. Separe as máquinas de estado e registre transições permitidas, eventos, pré-condições, ator, motivo e efeitos. Mostre ao cliente um resumo derivado dos estados reais.

| Agregado | Estados mínimos e exceções |
|---|---|
| Pedido | pending → awaiting_payment → paid → processing → delivered → completed. Aceite cancelled ou expired apenas quando cabível. Trate falha recuperável, entrega parcial e revisão |
| Tentativa de pagamento | creating, pending, authorized, paid, declined, cancelled, expired, unknown, partially_refunded, refunded. Preserve também status original e disputa associada |
| Reserva | active → consumed, released ou expired. A mudança terminal ocorre uma única vez |
| Entrega por unidade | pending, processing, available, delivered, retry_wait, unknown, manual_review, revoked |
| Reembolso | requested → reviewing → approved → submitting → pending → refunded. Inclua rejected, failed e unknown |
| Disputa | opened, under_review, won, lost, closed. Registre ajustes sem apagar o pagamento original |

### Algoritmo obrigatório de compra

1. **Início.** Gere uma chave idempotente para loja, comprador, carrinho e versão. Guarde hash dos parâmetros e resposta. A mesma chave com dados diferentes deve produzir conflito. Uma ação repetida retorna o mesmo resultado.
2. **Reserva local.** Em transação curta, trave as linhas relevantes em ordem determinística ou faça atualizações condicionais verificando o número de linhas afetadas. Revalide a loja, valores, cupom, créditos e limites. Reserve todas as unidades ou nenhuma. Grave pedido, tentativa, referência externa opaca, chave do provedor e evento de saída. Confirme a transação antes de chamar a rede.
3. **Cobrança.** Crie a cobrança com a chave persistida. Se perder a resposta, marque resultado desconhecido e reconcilie pelo mecanismo oficial. Não gere nova chave por timeout. Evite tentativas abertas concorrentes. Se outra tentativa for paga, registre o segundo recebimento, impeça nova entrega e abra caso de devolução.
4. **Baixa.** Após consulta autenticada ao provedor, trave pedido, tentativa e reservas. Confira a identidade do recurso e o valor efetivamente recebido. Em uma transação, registre o recebimento único, consuma reservas válidas, atribua as unidades, efetive o cupom e os lançamentos contábeis e grave eventos de entrega. Revalide a situação antes de executar cada entrega.
5. **Expiração e cancelamento.** Diferencie vencimento local, vencimento oficial e cancelamento confirmado. Em corrida com a confirmação, serialize os efeitos. Se o dinheiro chegou após liberação, preserve o recebimento e suspenda a entrega. Só prossiga se a política permitir e for possível reservar tudo novamente. Sem estoque, encaminhe para reembolso ou revisão com alerta. Nunca remova uma unidade atribuída a outro pedido.
6. **Recuperação.** Use inbox para eventos recebidos e outbox transacional para efeitos pendentes. Faça deduplicação tanto por evento quanto por efeito comercial. Use unicidade por conta, ambiente e ID da transação externa, por unidade entregue e por operação de crédito ou estorno. Um ID de recurso pode ter várias atualizações legítimas.
7. **Workers.** Use uma AsyncSession por tarefa. Processe lotes limitados com reivindicação transacional, `FOR UPDATE SKIP LOCKED` para filas, prazo de posse, renovação e controle de versão para rejeitar conclusões de workers antigos. Retome tarefas abandonadas. Aplique backoff exponencial com jitter, teto de tentativas e fila de falhas com reprocessamento auditado. Não segure locks durante chamadas HTTP.
8. **Limites da atomicidade.** Não prometa entrega externa exatamente uma vez. Torne único o direito de resgate no banco. Se o envio ocorreu e a confirmação se perdeu, o usuário recupera o mesmo direito. Uma nova notificação não pode consumir outro item. Se não for possível saber o resultado de uma ação não idempotente, encaminhe para conciliação.

### Caso numérico que deve virar teste

Dois itens de R$ 19,90 somam R$ 39,80. Com cupom de 10%, o desconto é R$ 3,98. Se o cliente usar R$ 5,00 de crédito interno, a cobrança Pix será **R$ 30,82**. Confira a igualdade entre o total líquido de R$ 35,82 e as duas fontes de pagamento. No estorno integral, devolva R$ 30,82 pelo provedor e restaure R$ 5,00 de crédito uma única vez. No estorno de uma unidade, os valores correspondentes são R$ 15,41 e R$ 2,50. Teste também um rateio com centavo indivisível. Para total externo zero, exija uma liquidação interna autorizada e auditável, sem cobrança fictícia.

## 7. Gateways, checkout e webhooks

Defina `PaymentProvider` assíncrono e tipado com `create_payment`, `get_payment`, `cancel_payment`, `refund_payment`, `get_refund`, `validate_webhook` e `parse_webhook_event`. Separe capacidades de captura, recorrência, estorno parcial e busca por referência. Retorne erros tipados para falha temporária, rejeição, resultado desconhecido e recurso sem suporte. Desative opções incompatíveis antes do checkout.

### Mercado Pago Brasil e Pix

1. Pix é o método de pagamento. Para uma integração nova no Brasil, priorize o Checkout Transparente via Orders API do Mercado Pago. Confirme disponibilidade, chave Pix do vendedor, credenciais, regras da conta e requisitos do produto. Se já houver Payments API, mantenha o tratamento dos pagamentos antigos por versão até finalizar o ciclo. Nunca misture payloads, status ou tópicos de APIs diferentes.
2. Abra uma página HTTPS privada a partir de um botão efêmero. Use acesso curto, opaco, vinculado à compra e ao cliente, com verificação de sessão. Não consuma o link em um simples GET de pré-visualização. Colete o e-mail obrigatório do pagador nessa página e apenas os demais campos exigidos. Não crie e-mails fictícios nem envie IDs, nomes ou mensagens do Discord ao gateway. Use referência comercial aleatória.
3. No backend, crie a order com `POST /v1/orders`, Bearer token, `X-Idempotency-Key` e `external_reference` persistida. Confira no contrato o tipo online, modo de processamento, valores decimais, `transactions.payments` e o método `pix` do tipo `bank_transfer`. Configure o vencimento no nível correto. No modo automático, não envie a expiração de order reservada ao modo manual. Respeite os limites de expiração do pagamento Pix e mostre a hora efetiva de vencimento.
4. Se a criação for assíncrona e não houver QR ainda, mostre “Preparando Pix” e aguarde atualização ou consulta limitada. Quando disponível, apresente QR legível, Pix Copia e Cola, valor, beneficiário, prazo e botão de consulta. Use os campos efetivos da resposta validada ou o link oficial permitido. Mantenha essas informações na página privada, sem logs, rastreadores ou cache público. “Já paguei” pode disparar consulta limitada.
5. Configure o tópico `order` e a rota `POST /webhooks/mercadopago/{conta_opaca}`. Valide a assinatura com o SDK oficial compatível ou implemente a especificação HMAC publicada com comparação em tempo constante. Preserve `x-signature`, `x-request-id` e o `data.id` da query. Confira normalização, timestamp, unidade e janela de tolerância, inclusive em reenvios. Confronte o recurso assinado com o corpo. Não presuma que todo o JSON foi assinado.
6. Persista o evento verificado e o trabalho de processamento antes de retornar 200 ou 201 rapidamente. Em falha de persistência, permita reenvio. Para duplicata já armazenada, confirme recebimento sem repetir efeitos. Se faltar um ID único de evento, use a estratégia documentada para o tópico e mantenha deduplicação por efeito no banco.
7. Consulte `GET /v1/orders/{id}` com a conta correta. Para o fluxo simples de um Pix, valide `processed` com `accredited` na order e na transação, além de referência, conta, ambiente, moeda BRL, método, valor recebido, vínculo e ausência de reversão impeditiva. Mapeie também criação em processamento, rejeição, cancelamento, expiração, reembolso e contestação. Nunca confunda autorização, redirecionamento, print, botão ou webhook isolado com liquidação.
8. Use os valores de teste definidos pelo Mercado Pago para validar a criação via API. Teste a entrega de notificações separadamente. Registre exatamente quais etapas foram simuladas, executadas com credenciais de teste ou ficaram pendentes. Não exija uma transferência Pix real para completar testes automatizados.

### Stripe, PayPal e monetização Discord

- **Stripe** — Implemente Checkout hospedado, verificação de `Stripe-Signature` sobre os bytes originais, consulta da sessão e confirmação de pagamento efetivo. Trate métodos assíncronos, expiração, reembolsos e disputas. Uma sessão concluída pode ainda estar aguardando fundos.
- **PayPal** — Use Orders v2, aprovação, captura idempotente quando exigida, consulta e verificação oficial do webhook com o ID do ambiente correto. Exija captura concluída, valor e conta conferidos. Trate captura pendente, revertida e reembolsada. Aprovação do comprador sozinha não libera o produto.
- **Discord** — Classifique o que pertence ao comerciante e o que monetiza recursos do próprio aplicativo. Verifique por oferta e região as políticas atuais de Premium Apps e paridade de preço. Se aplicáveis, ofereça a via nativa exigida, vincule SKUs e confira entitlements válidos do usuário ou servidor. Processe concessão, consumo quando necessário, renovação e revogação. Não ative oferta cuja conformidade esteja indefinida.
- **Todos** — Isole rotas, credenciais, formatos, versões e tratamento de erros por provedor. Limite tamanho, duração, taxa e formatos de entrada. Guarde dados mínimos verificáveis e hash para auditoria. Se o payload bruto for indispensável, use acesso restrito, criptografia e retenção curta. Respeite `Retry-After`. Faça a conciliação periódica de pendências, eventos ausentes, valores e recebimentos sem vínculo. Produza uma fila de divergências com motivo e ação recomendada.

## 8. Entrega, reembolsos e assinaturas

- Crie um direito de resgate por unidade com vínculo a cliente, servidor e pedido. Disponibilize a área “Minhas compras” no site e pelo comando privado. Para DM, obtenha permissão explícita e prefira um aviso com acesso protegido. Com DM fechada, forneça acesso autenticado e suporte restrito. Não publique a chave em canais, tickets, logs ou transcrições.
- Use arquivos privados, links assinados curtos, verificação de titularidade, limite de tamanho, varredura apropriada e quarentena. Bloqueie travessia de diretórios, URLs arbitrárias e acesso direto por ID. Diferencie item disponibilizado, notificação enviada e resgate concluído. Reenvio recupera a mesma licença.
- Para cargos, valide servidor, membro, permissões, hierarquia, cargo gerenciado e lista permitida antes de vender e na entrega. Proíba cargos administrativos ou capazes de elevar privilégios. Registre se o cargo já existia. Ao vencer, remova apenas concessões do sistema sem outro direito ativo. Se a remoção for incerta, encaminhe para revisão. Cubra saída e retorno do membro.
- Implemente períodos configuráveis de 7, 30, 90 dias e permanente, além de renovação, tolerância, cancelamento no fim do ciclo e revogação. Processe cada ciclo pago uma única vez. Cobrança recorrente exige suporte real do método e consentimento. Para Pix avulso, ofereça renovação manual.
- Para serviços e físicos, separe aceite, preparação, despacho, conclusão e devolução. Permita entregas parciais em pedidos mistos. Falha em um item não deve reenviar os demais.
- Reembolso integral ou parcial exige pedido elegível, motivo, permissão, confirmação e chave idempotente. Reserve o valor reembolsável sob lock, descontando estornos confirmados e em curso. A aprovação interna inicia a solicitação oficial. Somente a confirmação externa encerra a parte financeira. Trate falha após envio, ajustes de saldo, comissão, acesso, estoque, devolução física e direitos já consumidos.
- Para disputas, registre prazo, evidências protegidas, responsável e resultado. Evite compensação dupla entre chargeback e reembolso. Ofereça dupla aprovação por limite configurável. Um administrador jamais pode forçar um pagamento externo a constar como recebido.

## 9. Atendimento, fidelidade e prevenção de abuso

- Tickets de compra, pagamento, suporte técnico, troca, reembolso e parceria. Crie canal ou thread privada com verificação de acesso. Se não houver privacidade suficiente, use a central autenticada. Inclua responsável, fila, prioridade, participantes, prazo de atendimento, encerramento confirmado, reabertura e histórico auditável. Disponibilize FAQ pesquisável e políticas versionadas.
- Por padrão, gere transcrição dos eventos e formulários disponíveis. Declare a cobertura. Transcrição de mensagens livres exige acesso permitido, aviso de privacidade, retenção definida e tratamento de anexos. Proteja a exportação contra conteúdo ativo. Não habilite leitura global apenas para esse recurso.
- Perfil privado por loja com data de cadastro, histórico, total líquido, compras concluídas, estornos, cupons, pontos e créditos. Configure Bronze, Prata, Ouro e Diamante por regras comerciais transparentes, com benefícios de desconto, cashback, prioridade, catálogo exclusivo e acesso antecipado. Use apenas dados próprios permitidos da operação.
- Implemente livro-razão imutável com lançamentos balanceados por moeda e reversões compensatórias. Para cashback, defina base elegível, carência, mínimo, validade, uso parcial, reservas, expiração e estorno. Impeça gasto simultâneo do mesmo saldo em dois carrinhos. Separe créditos promocionais de valores a pagar.
- Para afiliados, registre código, janela e regra de atribuição, autoindicação bloqueada, venda líquida, comissão fixa ou percentual, carência, saldo pendente, liberado e revertido. Inclua solicitação de saque com mínimo, revisão, conciliação e comprovante privado. Não automatize transferências sem serviço oficial habilitado.
- Rankings de compras, gastos e indicações ficam desativados por padrão. Se permitidos e ativados, use adesão explícita, pseudônimos, retirada simples e faixas ou pontos, sem divulgar valores individuais. Não construa perfis de usuários a partir de presença, mensagens, relações ou dados da API Discord.
- Aplique limites por conta, servidor, recurso e operação. Detecte tentativas repetidas, abuso de reservas, cupons, créditos e indicações com sinais transacionais permitidos. Use pontuação explicável por operação, regras configuráveis, revisão humana e contestação. Não tente identificar pessoas por contas alternativas ou rastreamento invasivo.
- Notifique sobre criação, confirmação, vencimento, entrega, falha, ticket, reembolso e baixo estoque. Respeite preferências, deduplique, limite tentativas e mantenha uma caixa de avisos no painel. Sem marketing por DM.

## 10. Painel web obrigatório

Implemente um painel funcional, responsivo desde 360 px, com tema claro e escuro, navegação por teclado, contraste, rótulos, estados de carregamento e mensagens de erro úteis. Teste navegador móvel e desktop. Não use números fictícios fora de uma demonstração explicitamente isolada.

1. **Acesso.** Use OAuth2 Discord Authorization Code, `state` imprevisível de uso único, callback registrado exatamente, validação do emissor `iss` esperado antes da troca e PKCE quando oficialmente suportado no fluxo escolhido. Solicite apenas os escopos necessários, começando por `identify` e `guilds` quando houver seleção de servidores. Separe login, convite do bot e autorização do vendedor.
2. **Sessão.** Use sessão revogável no servidor, cookie opaco Secure, HttpOnly e SameSite adequado, rotação, expiração, logout, proteção CSRF, CORS restrito e CSP. Não armazene tokens no navegador. Exija autenticação reforçada, como WebAuthn, para troca de conta recebedora, reembolso de alto valor e alteração de privilégios.
3. **Permissões.** Mostre apenas servidores autorizados em que o bot opera. Revalide titularidade, cargos e permissões no backend, inclusive após revogação e em SSE ou WebSocket. Separe proprietário, administrador, catálogo, estoque, financeiro, suporte, auditor e cliente. Negue por padrão. Registre uma matriz de ações e perfis. Proteja também a administração inicial.
4. **Operação.** Entregue visão geral, produtos, categorias, variações, estoque, pedidos, pagamentos, entregas, clientes, promoções, cupons, reembolsos, disputas, afiliados, cashback, assinaturas, tickets, análises, auditoria e configuração. Permita filtros, paginação, busca, histórico, prévia e confirmação de ações críticas. Inclua uma fila priorizada de pagamentos sem entrega, divergências e reservas vencidas.
5. **Configuração guiada.** Permita definir nome, logo, banner, cores, textos, moeda, fuso, idioma, canais, cargos, categorias, gateway, limites e políticas. Mostre diagnóstico de permissões, conexão, último evento recebido e último processamento bem-sucedido. Inclua teste seguro de configuração e prévia antes de publicar.
6. **Relatórios.** Calcule vendas do dia/mês, recebido bruto, descontos, taxas conhecidas, devoluções, receita líquida definida, ticket médio, conversão, recorrência, produtos, meios de pagamento, desempenho de cupons e taxa de reembolso. Documente numerador, denominador, evento temporal, fuso e moeda. Separe recebimento de repasse bancário. Exporte CSV e JSON com autorização, minimização, prevenção de fórmulas em planilhas e download com prazo curto.

## 11. Segurança, privacidade e observabilidade

- Documente o modelo de ameaças do checkout, painel, Discord, webhooks, uploads, importações e integrações. Valide esquemas, limites, IDs, formatos, autorização por objeto e transições no servidor. Use SQL parametrizado, escaping contextual e proteção contra XSS, CSRF, SSRF, redirecionamento aberto e injeções. Nunca use eval, exec ou shell com entrada do usuário. Bloqueie menções indesejadas e prévias de URLs privadas.
- Segredos operacionais chegam por ambiente ou gerenciador de segredos injetado no serviço. Restrinja cada processo ao necessário. Ignore .env, bancos locais, uploads, dumps e logs no Git, imagem e ZIP. Preveja rotação e revogação. O simulador deve falhar ao iniciar em produção. Não colete dados brutos de cartão, CVV, senha bancária ou credenciais do Discord.
- Registre ações administrativas, alterações de preços, estoque, permissões, cupons, pagamentos, reembolsos, comandos, integrações e tickets. Inclua ator, loja, objeto, horário, correlação, motivo e alterações relevantes com dados sensíveis ocultados. Proteja contra adulteração. Não grave tokens, cookies, segredo de assinatura, URL de resgate, código Pix, chave digital, documento, endereço ou payload integral em logs. Canais de logs recebem eventos sanitizados.
- Centralize exceções. Diferencie falhas esperadas, de infraestrutura e de contrato. Informe ao usuário o que ocorreu, se há risco de nova cobrança, qual ação é segura e o código de suporte. Guarde stack traces sanitizados em área restrita. Defina timeouts, limites de conexões e concorrência, circuit breaker quando útil e retries só para operações protegidas.
- Para LGPD, registre finalidade, base legal a validar, minimização, operadores, retenção por classe e fluxo de atendimento ao titular. Inclua correção, exportação autenticada, exclusão ou anonimização, tratamento de backups e exceções de conservação justificadas. Versione termos, política de privacidade e reembolso. Registre a versão aceita sem confundir aceite contratual com autorização para marketing. Documente a revisão jurídica pendente quando cabível.
- Exponha `GET /health` para vida do processo e `GET /ready` para prontidão das dependências obrigatórias. Verifique banco, versão do esquema e Redis quando indispensável. Exiba falhas externas como estado degradado por recurso. Não exponha diagnósticos sensíveis. Proteja `/metrics` e a documentação administrativa.
- Meça latência p50/p95/p99, tempo até primeira resposta Discord, ocorrências 429, atrasos de fila e webhooks, aprovações, erros, pedidos pagos sem entrega, reservas vencidas, divergências e idade da última conciliação. Evite IDs pessoais em labels. Defina alertas com limite, janela, destinatário e procedimento de recuperação. Inclua exemplo Prometheus/Grafana e suporte opcional a OpenTelemetry ou Sentry com ocultação de dados sensíveis.
- Implemente jobs persistentes para recuperar pendências no início, fechar carrinhos, expirar reservas e benefícios, verificar cobranças e estornos, processar notificações, limpar dados temporários e reconciliar o fechamento diário. Use índices, paginação, lotes, pool dimensionado por réplica e controle de pressão da fila. Evite N+1, loops bloqueantes e varreduras completas a cada ciclo.

## 12. Instalação, manutenção e distribuição

Entregue `.env.example` preenchido apenas com valores não secretos e campos vazios para credenciais. Use os nomes abaixo ou documente a equivalência ao adaptar uma base existente. Inclua toda variável adicional efetivamente exigida.

```dotenv
APP_ENV=development
APP_MODE=all
DEFAULT_LOCALE=pt-BR
DEFAULT_CURRENCY=BRL
STORE_TIMEZONE=America/Sao_Paulo
PUBLIC_BASE_URL=
PORT=8000
DISCORD_TOKEN=
DISCORD_APPLICATION_ID=
DISCORD_DEV_GUILD_ID=
DISCORD_CLIENT_ID=
DISCORD_CLIENT_SECRET=
DISCORD_REDIRECT_URI=
DATABASE_URL=
REDIS_URL=
SESSION_SECRET=
DATA_ENCRYPTION_KEY=
STOCK_HMAC_KEY=
PAYMENT_ENV=sandbox
ENABLED_GATEWAYS=mercadopago
MP_ACCESS_TOKEN=
MP_WEBHOOK_SECRET=
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
PAYPAL_CLIENT_ID=
PAYPAL_CLIENT_SECRET=
PAYPAL_WEBHOOK_ID=
```

Explique que as variáveis simples de gateway servem para um vendedor inicial. Configure as demais contas por referências seguras. Não exija credenciais de módulos desligados. Forneça scripts para gerar as chaves locais adequadas e verificar configuração sem imprimir segredos.

- **Desenvolvimento local.** Documente criação da aplicação no Developer Portal, instalação, intents, callbacks, criação do ambiente virtual, instalação reproduzível, `alembic upgrade head`, seed idempotente opcional de categorias e FAQ, diagnóstico, sincronização no servidor de testes, compra, evento assinado, entrega, estorno e atualização. Diferencie simulação local, sandbox e produção.
- **Android e Termux.** Inclua um roteiro de comandos copiáveis para extrair o projeto em `$HOME/projetos`, criar `.venv` no diretório privado, verificar Python e pip ativos e iniciar o modo compatível. Explique como diagnosticar ausências de wheels, compilação nativa, Rust, maturin e pydantic-core. Só afirme compatibilidade com aparelhos e versões testados. Ofereça execução em Linux remoto se a instalação nativa falhar. Deixe claro que vender continuamente exige serviço disponível.
- **Wispbyte.** Forneça guia com estrutura correta do ZIP, arquivo inicial, comando, instalação de dependências, variáveis e logs. Verifique no plano escolhido a versão Python, memória, armazenamento persistente, portas, HTTPS público, processos e conexões externas. Se faltar entrada HTTPS confiável, mantenha o bot na hospedagem e coloque API, painel e webhook em serviço HTTPS separado, com PostgreSQL compartilhado protegido. Não presuma que uma porta do painel seja um webhook utilizável.
- **Linux/VPS e nuvem.** Entregue Dockerfile com imagem suportada fixada, build enxuto e usuário sem root. Inclua .dockerignore e Compose com bot, API, worker, PostgreSQL, migração única, volumes e Redis opcional. Documente DNS, HTTPS, proxy, limites de recursos, desligamento, reinício e variantes para Railway, Render e Fly.io. Não dependa de disco efêmero para dados críticos.
- **Banco e recuperação.** Versione migrações desde a primeira tabela. Use alterações compatíveis em etapas, sem criação destrutiva automática. Inclua backup cifrado, retenção, cópia externa, restauração em ambiente isolado e conferência de saldos, pedidos e direitos. Defina RPO/RTO propostos e meça o ensaio de recuperação. Após restaurar, bloqueie saídas até reconciliar efeitos externos já ocorridos.
- **CI/CD.** Execute lint, formatação, tipagem, compilação, imports, testes, verificação de migrações, auditoria de dependências e segredos, build de imagem e smoke test. Restrinja permissões dos workflows. Use staging, revisão, deploy condicionado à autorização e rollback compatível com o banco. Separe credenciais por ambiente.

## 13. Testes obrigatórios e critérios de aceitação

Use pytest, relógio controlável, fixtures sintéticas, testes de contrato e PostgreSQL real para concorrência. Testes com processos simultâneos devem usar conexões independentes e barreira de início. Valide o estado final nas tabelas e nos efeitos externos, além da resposta HTTP. Não conte testes ignorados como aprovados.

| Cenário reproduzível | Resultado exigido |
|---|---|
| 50 checkouts para a última unidade | Uma reserva vencedora, nenhuma quantidade negativa e nenhuma cobrança dos perdedores |
| Duplo clique em finalizar e timeout depois de criar cobrança | Uma tentativa lógica, mesma chave e recuperação sem cobrança extra |
| 100 notificações repetidas com dois workers | Uma baixa, uma alocação por unidade, um lançamento por efeito e uma entrega lógica |
| Eventos fora de ordem, versões diferentes da mesma order e webhook antes de salvar o ID remoto | Evento válido recuperável, sem regressão indevida nem perda de estorno |
| Assinatura inválida, replay, alteração de recurso, valor, conta, moeda ou ambiente | Nenhuma liberação indevida e divergência registrada de forma segura |
| Webhook ausente e confirmação oficial posterior | Conciliação recupera o pagamento e dispara a entrega uma vez |
| Duas tentativas do mesmo pedido realmente pagas | Dois recebimentos registrados, uma compra entregue e duplicidade financeira em revisão |
| Expiração e pagamento simultâneos ou Pix tardio com estoque revendido | Cliente anterior não recebe a unidade de outro cliente. O recebimento continua rastreável |
| Queda após commit, antes da publicação ou após envio externo sem confirmação local | Outbox recuperável e resgate da mesma unidade, sem consumo adicional |
| Carrinho expirado, preço alterado, último cupom e último saldo em duas compras | Nova revisão quando necessária e limites de saldo e cupom preservados |
| Duas devoluções concorrentes e chargeback posterior | Total restituído conciliado, sem ultrapassar o recebido nem creditar duas vezes |
| Item já revelado, arquivo expirado, DM bloqueada e entrega parcial de pacote | Recuperação privada do mesmo direito e nova tentativa apenas dos itens faltantes |
| Cargo preexistente, dois planos ativos ou perda de hierarquia | Nenhuma remoção indevida e alerta acionável |
| Sessão revogada ou expirada, OAuth state ou iss inválido, CSRF e troca de ID de servidor | Acesso negado, sessão revogável e nenhum vazamento entre lojas |
| Bot sem intents privilegiados, canal oculto e botão antigo após reinício | Jornada principal disponível, acesso restrito respeitado e controles restaurados |
| Banco, Redis opcional, Discord ou gateway indisponível, erro 429 e fila atrasada | Sem confirmação fictícia, perda silenciosa ou tempestade de tentativas |
| Modo manutenção, migração, restauração e retorno ao serviço | Pedidos anteriores preservados e reconciliação concluída antes de retomar efeitos |
| Exportação, relatório de fechamento e exclusão de dados | Totais conferem por moeda e fuso. Sem credenciais, fórmulas ativas ou dados de outra loja |

Acrescente testes unitários de todas as transições e cálculos, geração de casos para arredondamento e limites, testes da matriz de permissões, contratos por gateway e fluxo de navegador em celular e desktop. Teste os casos de erro da seção anterior. Para carga, registre hardware, volume, taxa, latências, erros e gargalos. Use ambiente isolado e simuladores para carga. Não envie tráfego de carga ao Discord ou aos provedores reais.

## 14. Entrega e revisão de produção

Entregue repositório organizado e ZIP limpo com código-fonte integral, configurações, migrações, comandos, componentes, serviços, adaptadores, processadores de eventos, painel, worker, testes, scripts, Docker, CI, README, CHANGELOG, guia de contribuição, política de segurança e documentação de operação. Verifique a extração e instalação a partir do ZIP. Não inclua ambiente virtual ou credenciais.

Antes de encerrar, revise o diff e corrija os achados. Execute os comandos reais equivalentes a `python -m compileall`, importação dos pontos de entrada, `ruff check`, `black --check`, `mypy`, `pytest`, `alembic upgrade head`, `alembic check`, `docker compose config` e build com teste de inicialização. Confira permissões, privacidade, pagamentos, estoque, concorrência, logs e recuperação. Não use pseudocódigo para integrações exigidas, telas decorativas ou retornos simulados de sucesso em produção.

Na resposta final, apresente nesta ordem a arquitetura realizada, o que mudou, os arquivos ou link do projeto, os comandos exatos para iniciar, as configurações externas, uma compra de teste passo a passo e a tabela de evidências. Liste o que passou, falhou ou não foi executado e por quê. Distinga código implementado, testes locais, validação de sandbox e aptidão para operação real. Se faltar uma verificação crítica, indique o bloqueio e não classifique a operação como pronta para produção.

## Apêndice | Referências técnicas para revalidação

A pesquisa de 14/12/2026 encontrou as versões abaixo nas fontes de publicação. São referências para iniciar a avaliação. A compatibilidade conjunta exige instalação e testes no ambiente escolhido. Ao executar este prompt futuramente, atualize a tabela antes de gerar o lock.

| Tecnologia | Referência encontrada | Fonte oficial |
|---|---|---|
| Python | 3.15.3 e 3.14.11 | [Versões publicadas](https://www.python.org/doc/versions/) |
| discord.py | 2.7.1 | [PyPI](https://pypi.org/project/discord.py/) e [changelog](https://discordpy.readthedocs.io/en/stable/whats_new.html) |
| PostgreSQL | 19.0, com versões anteriores ainda suportadas | [Suporte](https://www.postgresql.org/support/versioning/) e [locks](https://www.postgresql.org/docs/current/sql-select.htm) |
| SQLAlchemy e Alembic | 2.1.10 e 1.20.1 | [SQLAlchemy](https://pypi.org/project/SQLAlchemy/) e [Alembic](https://pypi.org/project/alembic/) |
| FastAPI e HTTPX | 0.168.0 e 0.29.0 | [FastAPI](https://pypi.org/project/fastapi/) e [HTTPX](https://pypi.org/project/httpx/) |
| Pydantic e pydantic-settings | 2.14.4 e 2.16.4 | [Pydantic](https://pypi.org/project/pydantic/) e [Settings](https://pypi.org/project/pydantic-settings/) |

### Documentação oficial a consultar por decisão

- **Discord** — [Mudanças da API](https://docs.discord.com/developers/change-log), [comandos](https://docs.discord.com/developers/interactions/application-commands), [interações](https://docs.discord.com/developers/interactions/receiving-and-responding), [componentes](https://docs.discord.com/developers/components/reference), [OAuth2](https://docs.discord.com/developers/topics/oauth2) e [acesso a dados de servidores](https://discord.com/blog/updated-requirements-to-how-apps-access-data-in-servers).
- **Políticas** — [Discord Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy), [Premium Apps e paridade](https://support-dev.discord.com/hc/pt-br/articles/23810643331735-Premium-Apps-Required-Support-for-Monetizing-Apps) e [entitlements](https://docs.discord.com/developers/resources/entitlement).
- **Mercado Pago Brasil** — [Pix via Orders](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-integration/websites/pix), [notificações de orders](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/notifications), [status da order](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-management/status/order-status), [status da transação](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/payment-management/status/transaction-status) e [teste Pix](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/integration-test/pix).
- **Outros gateways** — [Stripe Checkout](https://docs.stripe.com/checkout/fulfillment), [webhooks Stripe](https://docs.stripe.com/webhooks), [eventos PayPal](https://developer.paypal.com/payment-methods/webhooks/) e [validação PayPal](https://developer.paypal.com/api/rest/webhooks/rest/).
- **Segurança e operação** — [OWASP para pagamentos](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html), [LGPD](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) e [hospedagem Wispbyte](https://wispbyte.com/pt/free-discord-bot-hosting).

Comece agora pelo diagnóstico do projeto e pela arquitetura. Implemente primeiro a venda de ponta a ponta e continue até atender às etapas e aos critérios de aceitação.
