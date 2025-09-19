## DEX Copy Bot — MVP (Confirmed Mode)

### Быстрый старт
1. Установите Python 3.10+.
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Отредактируйте `config.yaml` (RPC и список лидеров).
4. Запуск:
   ```bash
   python main.py
   ```

### Поиск прибыльных кошельков (черновой ранкинг)
1. Установите `COVALENT_API_KEY` в окружении.
2. Запустите discovery+scoring и экспорт топа:
   ```bash
   python -c "from copier.cli_profitable import run_discovery_and_score; run_discovery_and_score()"
   ```
3. Результаты в `./outputs/top_wallets.json|csv`.

### Автопоиск "trend-catchers" (без параметров)
Запуск:
```bash
python -c "from copier.cli_trend_auto import run_auto_trend_catchers; run_auto_trend_catchers()"
```
Результат: `./outputs/trend_catchers.json` (для топ-пулов за 24ч, свечи 5м, пороги: объём ≥100k USD, тело ≥2%).

### Пояснение по кошелькам (в каких токенах активны и почему попали)
```bash
python -c "from copier.cli_explain import run_explain_top; run_explain_top()"
```
Сохранит `outputs/top_wallets_explain.json` с ключами: `address`, `top_tokens`, `reasons`.

### P&L по стабильным токенам (аппрокс. ROI)
```bash
python -c "from copier.cli_pnl import run_pnl_for_top; run_pnl_for_top(window_days=30)"
```
Результат: `outputs/top_wallets_pnl.json` с net inflow/outflow и ROI за окно.

### Полный P&L по токенам (учёт газа, цены стейблов)
```bash
python -c "from copier.cli_token_pnl import run_token_pnl_for_top; run_token_pnl_for_top(window_days=30)"
```
Результат: `outputs/top_wallets_token_pnl.json` — по каждому токену: получено/отправлено/нетто, цена (если доступна), net_usd, общий ROI с учётом газа.

### Что входит
- Confirmed-mode трекинг лидеров (poll новых блоков и фильтрация tx по `from`).
- Заглушка исполнения (dry-run) и минимальный риск-менеджер.
- Конфиг в YAML.

### Конфиг
См. `config.yaml` и модуль `copier/config.py`.

### Примечания
- Для реального исполнения и DEX-интеграции потребуется расширение `execution` и парсинг calldata/логов.
 - Ранкинг сейчас использует упрощённую модель P&L (заглушка), в проде её нужно заменить на реконструкцию сделок и оценку в USD.

## Сделано
- Скелет проекта (Python), конфиги, CLI.
- Трекер лидеров (confirmed-mode), парсер Uniswap V2/V3, dry-run исполнение.
- Роутеры DEX, риск-менеджер (минимальный), кеш ERC-20 символов/децималей.
- Discovery активных DEX-кошельков (ончейн и через Covalent).
- Черновой скоринг (ROI/winrate/drawdown суррогаты), экспорт топа JSON/CSV.
- Тренд‑детектор по Uniswap v3 (The Graph → затем Covalent fallback), поиск «вошедших в свечу».
- Объяснение кошельков (какие токены фигурируют и почему попали).
- P&L по стейблам и токен‑level P&L (учёт газа, цены стейблов и ряда токенов с Coingecko).
- Отчёт по сделкам кошелька (выделение свопов из логов Transfer: вход/выход, объёмы, ссылки для проверки).

## Что дальше
- Улучшить ценообразование: расширить источники (DexScreener/1inch quotes/Chainlink) для большего покрытия альткоинов.
- Точный реконструктор свопов (join по пулам, маршрутам, event‑matching) → точный USD‑P&L net of gas.
- ROI/Sharpe/consistency per wallet за окна (7/30/90д), а также per‑token.
- Фильтры лидеров: ликвидность пар, min объёмы, частота, исключение CEX/MEV.
- Экспорт отчётов с ISO‑датами и ссылками на Etherscan/Nansen/DeBank.
- Подготовка к реальному копированию (approve/allowance, калькуляция размеров, реальное исполнение/Flashbots).

