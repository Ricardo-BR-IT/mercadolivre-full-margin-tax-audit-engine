# MercadoLivre Full Margin & Tax Audit Engine (MERCADOLIVRE)

Automates precise net margin calculations by reconciling Mercado Livre Classic (11%) vs Premium (19%) fees, fixed tariffs under R$79, Mercado Envios Full/Flex freight deductions, and tax obligations to eliminate hidden losses and protect cash flow.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadolivre/mercadolivre-full-margin-tax-audit-engine
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadolivre/mercadolivre-full-margin-tax-audit-engine/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadolivre/mercadolivre-full-margin-tax-audit-engine`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercadolivre-full-margin-tax-audit-engine/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
