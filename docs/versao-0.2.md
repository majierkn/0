# Operação de teste · 0.2.0

Uma instância atende uma única guild e um recebedor por provedor. Nenhuma chave externa foi incluída. Não use dados reais. Após fazer backup, preserve o .env anterior, configure apenas os módulos necessários e reconstrua a imagem. As novas opções têm padrão desativado. A migração conserva pedidos antigos e o resgate de licenças sem linhas de carrinho. Solicitações antigas que não têm registro de devolução precisam de revisão manual. Nunca execute a mesma devolução por dois canais.

## Checkout

No painel use Definir no carrinho em cada produto, ajuste quantidades e revise o total. Zero remove. Cada edição troca a versão e invalida abas antigas. A reserva relê o preço e trava os produtos por UUID. Carrinho e reserva têm prazos separados de 30 minutos. Máximo de 50 unidades e três reservas abertas por comprador. O cupom se aplica ao conjunto. A cobrança externa deve ser positiva. O comprador pode cancelar antes da criação da cobrança.

No Discord use /carrinho alterar com UUID e quantidade e /carrinho ver. /checkout sem produto abre o painel para acompanhar pedidos. O gateway é escolhido ao confirmar. Use Atualizar pedidos para consultar a situação. Somente a consulta autenticada pelo worker libera itens. O botão de retorno não confirma pagamento.

|Módulo|Variáveis|Rota POST no domínio HTTPS|
|---|---|---|
|Pix Orders|MP_TOKEN de teste, SELLER, MP_SECRET, ACCOUNT|/webhooks/mercadopago/ACCOUNT|
|Stripe Checkout|STRIPE_KEY iniciada em sk_test_, STRIPE_ACCOUNT e STRIPE_WEBHOOK para assinatura|/webhooks/stripe|
|PayPal Orders v2|PAYPAL_ID, PAYPAL_SECRET, PAYPAL_MERCHANT, PAYPAL_WEBHOOK com ID do webhook da sandbox|/webhooks/paypal|

Stripe verifica a conta, assinatura sobre o corpo original, modo, sessão, moeda, valor e cobrança. Configure checkout.session.completed, checkout.session.async_payment_succeeded, checkout.session.async_payment_failed, checkout.session.expired, charge.refunded e charge.dispute.created. PayPal usa o host sandbox, verifica a assinatura pelo serviço do provedor, captura após aprovação e consulta a captura. Cadastre CHECKOUT.ORDER.APPROVED, PAYMENT.CAPTURE.COMPLETED, PAYMENT.CAPTURE.REVERSED, PAYMENT.CAPTURE.REFUNDED e CUSTOMER.DISPUTE.CREATED. A disponibilidade de BRL e a elegibilidade de cada conta precisam ser confirmadas.

O comprador solicita devolução em centavos ou deixa o valor vazio para devolver o saldo. A conta FINANCE revisa o motivo no painel, aprova ou rejeita. Pelo Discord use /reembolso listar e depois /reembolso aprovar com pedido, solicitação e confirmação. REFUND_ENABLED=false mantém a fila sem envio. **Ativar a opção também processa pedidos já aprovados.** Confira a fila antes de ativar em sandbox. O worker consulta o resultado antes da baixa e lança uma compensação por devolução. Uma devolução parcial monetária conserva o acesso, a integral bloqueia novos resgates. Nunca recoloque no estoque uma licença revelada. Em review, confronte o recurso com o provedor. O tratamento de chargebacks ainda exige operação manual.

## Benefícios e entregas

- CASHBACK_PERCENT e AFFILIATE_PERCENT aceitam inteiros de 0 a 100. Zero desativa novas concessões. Os valores incidem sobre a parcela externa em centavos, com arredondamento para baixo e carência de sete dias. /cashback saldo e /afiliado codigo consultam a operação. O comprador informa o código no carrinho. Autoindicação é bloqueada. Devoluções revertem os valores proporcionalmente. Saldo negativo após consumo exige análise.
- Saque mínimo de R$ 1,00. A solicitação reserva comissão. O financeiro pode rejeitar ou registrar referência cifrada de comprovante sintético. O registro não efetua transferências nem confirma um extrato bancário.
- FILES_ENABLED=true libera conteúdo TXT de até 64 mil bytes inserido pelo gerente. Não há upload binário. A resposta é um anexo privado obtido por POST autenticado com CSRF e verificação do pedido. A compra mantém o mesmo arquivo cifrado.
- ALLOWED_ROLES recebe IDs de cargos separados por vírgula. Configure apenas cargos sem permissões ou sobrescritas positivas. Conceda ao bot Gerenciar cargos apenas se usar o módulo e mantenha seu cargo acima dos permitidos. Use /produto plano com dias 7, 30, 90 ou 0 para permanente. /assinatura planos abre o perfil. Cada compra inicia um período distinto no pagamento, sem débito recorrente. Para renovar, faça nova compra. Um único bot processa a fila e preserva cargos preexistentes e concessões simultâneas. Interrupção durante alteração externa leva a revisão.
- Em Perfil privado exporte dados próprios, abra solicitação de correção, exclusão ou desvinculação. O sistema revoga sessões e remove o carrinho. A solicitação é exibida ao gerente. A análise de retenção e o atendimento integral do titular são manuais.

## Verificação externa ainda necessária

1. Use servidor Discord de desenvolvimento. Confira permissões, callback HTTPS e emissor, sincronize somente os comandos da guild de teste e verifique o login, um usuário externo e revogação de cargo.
2. Com um provedor habilitado por vez, use os dados oficiais de teste para criar cobrança, registrar notificação e consultar o recurso. Compare contrato, ID do recebedor, centavos, status e origem com as respostas esperadas. Não registre tokens ou respostas completas.
3. Faça um reembolso parcial de teste, confira o lançamento negativo e repita a notificação. Confira o saldo e execute a devolução do restante. Teste uma disputa separadamente. Interrompa em qualquer divergência.
4. Desligue as saídas antes de restaurar backup. Confira saldos de comissões e créditos, saques, estados de devolução e cargos antes de religar os consumidores.
