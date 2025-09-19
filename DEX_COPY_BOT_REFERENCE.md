## DEX Copy Bot — Reference Memo

Краткий, самодостаточный конспект архитектуры, метрик и рабочего промпта для быстрого восстановления контекста и производства дизайна/кода/симуляций.

### Цель
- **Что**: DEX-копировщик сделок «лидер-кошельков» с контролем рисков и исполнением on-chain.
- **Зачем**: Автоматизировать повтор лучших стратегий, минимизируя проскальзывание, издержки по газу и риск фронтраннинга.

### Архитектура — высокоуровневый обзор
- **Инпут (источники данных)**:
  - Полные ноды / публичные RPC: Ethereum, BSC, Arbitrum, Optimism и др.
  - Индексаторы / API: The Graph, Covalent, Etherscan, Moralis — историка и быстрые запросы.
  - Mempool: подписки на pending txs для «почти реального времени».
  - Опционально: приватный/быстрый RPC провайдер и/или Flashbots Relay для приватных транзакций.
- **Ingest Layer (сбор данных)**:
  - WebSocket-подписки на новые блоки и pending txs.
  - Периодический парсинг исторических блоков/токен-транзакций для метрик ROI.
  - Очередь сообщений: Kafka / Redis Streams для горизонтального масштабирования.
- **Wallet Tracker (отслеживание кошельков)**:
  - Сбор всех транзакций по множеству кошельков (или сбор всех tx и агрегация по кошелькам).
  - Нормализация: распознавание swap/approve/add/remove liquidity/bridge.
  - Учёт позиций: количество, средняя цена, realized P&L по споту.
- **Scoring / Analytics Engine**:
  - Метрики: ROI (за N дней), Sharpe-приближённый, winrate, среднее время удержания, средний profit per trade, consistency score, история drawdown.
  - Фильтры: ликвидность пар, частота сделок, минимальный объём, паттерны (арбитраж/провокации).
  - Рейтинг: probabilistic score = f(ROI, consistency, slippage_risk, liquidity_score).
  - ML/статистика (опционально): кластеризация кошельков, предиктивные модели.
- **Strategy Selector / Rule Engine**:
  - Правила: каких лидеров копировать, когда, на сколько; игнор лист по парам.
  - Политики: полное/частичное копирование (scale factor), лимит ставки, макс число параллельных сделок.
- **Execution Engine (он-чейн)**:
  - Генерация транзакций: swap, add/remove liquidity.
  - Тактики: confirmed-mode (ждать подтверждения), pending-mode (слушать mempool), Flashbots/private relays.
  - Gas bidding и/или приватная отправка; ограничение slippage %, TWAP/split orders при необходимости.
- **Risk Manager**:
  - Параметры: max exposure per trade, max daily loss, stop-loss per position, circuit breaker.
  - Частичное копирование, усреднение, trailing stop.
  - Лимиты по gas spend и max частоте сделок.
- **Backtester / Simulator**:
  - Эмуляция исполнения с учётом slippage и ликвидности пула.
  - Метрики: net P&L, max drawdown, Sharpe, realized/unrealized P&L, latency sensitivity.
- **Storage & Persistence**:
  - Time-series DB (Influx/Prometheus) для метрик; Postgres для состояния; object store (S3) для дампов.
  - Secrets store: Vault / AWS Secrets Manager для приватных ключей.
- **UI / Dashboard / Alerts**:
  - Веб-интерфейс: управление правилами, лидерами, метриками, логами.
  - Оповещения: Telegram / Email / Webhook (риски, аномалии, фейлы).
- **Monitoring & Observability**:
  - Liveness, метрики (trade success rate, average latency), логи (Sentry).
  - On-chain sanity checks: nonce mismatch, failed txs.
- **Security / Compliance**:
  - Ключи: оффлайн/HSM, без возможности произвольного withdraw.
  - Rate limits, DDoS защита, audit trail.
  - Юридические аспекты: логгирование источников данных, предупреждения о рисках (MEV, market manipulation).

### Детали реализации (тех. рекомендации)
- **Язык/SDK**: Python (web3.py) или Node.js (ethers.js). Python — удобнее для аналитики, JS — популярен для ончейн-исполнения.
- **RPC**: собственная нода (geth/parity) или premium провайдер (Infura/Alchemy/QuickNode) + приватный Flashbots Relay.
- **Индексирование/запросы**: The Graph для кастомных субграфов; Covalent/Moralis для исторических выгрузок.
- **Очередь/воркеры**: Redis/RQ или Kafka (под большой масштаб).
- **БД**: Postgres для кошельков/метрик; ClickHouse для быстрой аналитики по объёмам.
- **Backtesting**: реконструкция стейтов пулов и учёт slippage; исторические snapshots DEX-пулов (или через subgraph).

### Логика копирования (пошагово)
1) Выбор кошелька: периодический скоринг/ранжирование.
2) Фильтрация сделки: только swap, min volume, ликвидная пара.
3) Оценка исполнения: прогноз slippage = f(pool_depth, size). Если > threshold → пропуск.
4) Размер позиции: size = min(maxAllocation, scaleFactor × walletVolumeAdjusted).
5) Отправка tx: private relay / gas strategy; slippage_tolerance и deadline.
6) Мониторинг: при fail или сильном отклонении → rollbacks / alerts / снижение score лидера.
7) Post-trade: логируем P&L, обновляем ROI и consistency.

### Риски и как их минимизировать
- **Slippage & liquidity**: фильтры по глубине, дробление ордеров, TWAP.
- **Frontrunning / MEV**: приватные relays (Flashbots), избегать публичного mempool в чувствительных стратегиях.
- **Overfitting лидеров**: cross-validation (train/test), штрафы за one-off крупные трейды.
- **Hidden hedges (offchain)**: консервативные risk multipliers.
- **Gas costs**: мониторить ROI net of gas; отключать частое мелкое копирование.

### Варианты быстрого MVP
- **MVP A — Passive copier (confirmed mode)**: подтверждённые сделки с 1-блоковой задержкой; ниже риск.
- **MVP B — Near-real-time (pending + gas push)**: mempool, ускорение газом, Flashbots опционально; выше требования к инфраструктуре.
- **MVP C — Strategy-replayer**: частичное копирование логики входов/выходов, стоп-лоссы.

### Пример гиперпараметров (по умолчанию)
- **min_wallet_roi**: 0.2 (20% за 30д)
- **min_trade_volume**: $500
- **liquidity_depth_threshold**: $50k
- **scale_factor**: 0.1 (копируем 10% от объёма лидера)
- **max_exposure_per_asset**: 5% капитала
- **slippage_tolerance**: 1.5%
- **execution_mode**: confirmed | pending | flashbots

### Метрики для оценки и мониторинга
- **Net P&L** (realized/unrealized)
- **Win rate** (по лидеру/паре)
- **Average slippage vs expected**
- **Latency** (leader tx → our tx)
- **Failed tx rate**
- **Max drawdown**

### Шаблон запроса (промпт) для генерации дизайна/кода
Используй как формальный инпут для уточнения контекста и выдачи целевого результата:

```
Нарисуй архитектуру DEX-копи-бота для [сеть(и): e.g. Ethereum, BSC, Arbitrum], целевая стратегия: [confirmed|pending|flashbots], MVP-тип: [Passive copier / Near-real-time / Strategy-replayer], бюджет и ограничения: [макс капитал, gas budget, допустимый риск], метрики которые важны: [ROI, drawdown, latency], и выдай: 1) компонентную диаграмму, 2) минимальный набор сервисов и стек, 3) пример конфиг-файла с гиперпараметрами, 4) простой pseudo-code execution loop.
```

### Быстрый референс: минимальный стек по ролям
- **Сбор/индексация**: Python/Node + web3, The Graph/Covalent, Redis/Kafka.
- **Хранение**: Postgres, ClickHouse (опционально), S3-совместимое хранилище.
- **Аналитика/скоринг**: Python (pandas, numpy, sklearn — опционально).
- **Исполнение**: Node (ethers.js) или Python (web3.py); Flashbots SDK при необходимости.
- **Мониторинг**: Prometheus + Grafana, Sentry, Telegram-бот для алертов.
- **Секреты**: Vault или AWS Secrets Manager; HSM/кастодиальное хранение ключей.

### Мини-шаблон YAML конфигурации (пример)
```yaml
networks: [Ethereum, BSC]
execution_mode: confirmed
min_wallet_roi: 0.2
min_trade_volume_usd: 500
liquidity_depth_threshold_usd: 50000
scale_factor: 0.1
max_exposure_per_asset_pct: 5
slippage_tolerance_pct: 1.5
risk:
  max_daily_loss_pct: 3
  circuit_breaker_enabled: true
alerts:
  telegram: true
  webhooks: []
```

### Нота бене
- В исполнении на pending-потоке обязательны приватные релей/бандлы и защита от MEV.
- Всегда считать ROI «net of gas». Фильтровать лидеров по стабильности, а не по одиночным «выстрелам».
- Для бэктестов восстанавливать ликвидность пула во времени; не использовать фиксированный slippage.


