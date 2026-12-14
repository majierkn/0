# Ponto de retomada

A branch work iniciou vazia. Consulte docs/escopo.md e o histórico local. O núcleo de licenças está exercitado com PostgreSQL, HTTP sintético e Chromium. P0 a P4 continuam abertos.

Próximo passo executável em banco descartável após seguir README

```bash
pytest -q tests/test_sale.py::test_sale tests/test_sale.py::test_last
```

Revalidar schemas Orders e OAuth com fontes acessíveis e capturas sanitizadas de sandbox antes de liberar integração. Separar tentativas financeiras, devoluções e direitos por unidade em migrações aditivas. Implementar estorno conciliado e testes de concorrência antes de ampliar produtos. Não considerar aprovação interna como devolução. Ver SECURITY.md para riscos.
