# SOL/USD direction experiment

The primary endpoint is the direction of the daily CoinGecko SOL/USD close after 14 days. Secondary analyses cover seven and 30 days and Coinbase daily replication. Keep hourly, four-hour and other-asset results exploratory. Prior V3 outcomes were already known.

Require the training outcome to be observable before its evaluation block. Exclude flat prices from binary training and score either direction as incorrect for a flat all-date outcome. Balanced accuracy averages upward and downward recall on moving dates. Never include series identity, future outcomes, dates or AI labels as features.

Compare Random Forest, XGBoost, LightGBM and compact MultiROCKET-Hydra against constant direction, historical training majority and 20-bar momentum. Break ties upwards. Select using 2024–25, report 2026 separately and retain sample counts for shared signal dates.

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/v4/PROTOCOL-ML.md)
