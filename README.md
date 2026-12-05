# shopee-br-ads-bid-to-margin-optimizer (SHOPEE)

Automates real-time bid adjustments by calculating the 'True Net Margin' per SKU—subtracting the 20% total platform take (14% commission + 6% FSS) and fixed item fees—to ensure ad spend never exceeds the break-even ROAS threshold.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopee-br-ads-bid-to-margin-optimizer
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopee-br-ads-bid-to-margin-optimizer/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopee-br-ads-bid-to-margin-optimizer`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopee-br-ads-bid-to-margin-optimizer/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
