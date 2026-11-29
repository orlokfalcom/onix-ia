# Base de Conhecimento ONIX — Ciência de Dados, Estatística e Machine Learning

Guia operacional completo de Ciência de Dados para a ONIX (100% compatível com o motor local `skills/data_science_engine.py`):

## 1. Metodologia CRISP-DM
1. **Entendimento do Negócio:** definir pergunta clara, métrica de sucesso e impacto.
2. **Entendimento dos Dados (EDA):** distribuições, nulos, cardinalidade, outliers (IQR / Z-score) e correlações (Pearson / Spearman).
3. **Preparação (ETL & Feature Engineering):** deduplicação, imputação sem *data leakage* (calcular mediana/média apenas no treino), normalização Z-score/Min-Max e codificação categórica.
4. **Modelagem:** escolher modelo proporcional ao problema (Regressão Linear, k-NN, Naive Bayes, Árvores/Ensembles, K-Means, Séries Temporais).
5. **Avaliação Rigorosa:** divisão treino/teste ou validação cruzada (*k-fold*), evitando vazamento de dados (*data leakage*).
   - Regressão: $R^2$, RMSE, MAE.
   - Classificação: Acurácia, Precisão, Recall, F1-Score e Matriz de Confusão.
   - Clustering: Inércia e coerência de grupos.
6. **Implantação e Monitoramento (MLOps):** rastrear *data drift*, latência, métricas em produção e retreinar periodicamente.

## 2. Boas Práticas de Estatística e Visualização
- Correlação não implica causalidade: valide hipóteses com experimentos controlados (Testes A/B) ou análise causal.
- Relate sempre tamanho da amostra ($n$), dispersão (desvio padrão / IQR) e presença de outliers antes de concluir a partir de médias.
- Gere relatórios visuais claros (HTML/SVG) e resumos executivos em linguagem humana.
