# Resultados reais da base IBM

Execucao UTC: 2026-12-02T20:15:42.709311+00:00. Entrada SHA-256: `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`.

Base: 7043 registros; treino 5634; teste 1409. Modelo selecionado: Regressao Logistica.

## Validacao cruzada somente no treino

| Modelo | Recall media +/- DP | Precisao | F1 | Acuracia | ROC-AUC | Recall treino | AUC treino |
|---|---:|---:|---:|---:|---:|---:|---:|
| Regressao Logistica | 0.7980 +/- 0.0350 | 0.5190 | 0.6288 | 0.7501 | 0.8449 | 0.8062 | 0.8504 |
| Arvore de Decisao | 0.7759 +/- 0.0364 | 0.5118 | 0.6163 | 0.7439 | 0.8304 | 0.8090 | 0.8544 |
| Random Forest | 0.7171 +/- 0.0410 | 0.5607 | 0.6291 | 0.7760 | 0.8447 | 0.8788 | 0.9411 |

Todos os desvios por metrica estao no CSV; DP populacional das cinco dobras, sem alegacao de intervalo de confianca.

## Teste reservado

```json
{
  "acuracia": 0.7317,
  "precisao": 0.4966,
  "recall": 0.7834,
  "f1": 0.6079,
  "roc_auc": 0.842,
  "vp": 293,
  "fp": 297,
  "fn": 81,
  "vn": 738
}
```

Matriz: linhas reais No/Yes, colunas previstas No/Yes: [[738, 297], [81, 293]]. Falsos positivos: 297 oportunidades de contato desnecessario; falsos negativos: 81 cancelamentos nao identificados. Nenhum custo financeiro foi estimado.

## Overfitting e features

Random Forest: recall treino 0.8788 contra validacao 0.7171; AUC 0.9411 contra 0.8447. A diferenca evidencia ajuste maior ao treino. Logistica: recall 0.8062 contra 0.7980 e AUC 0.8504 contra 0.8449; diferencas menores neste recorte nao provam ausencia de overfitting. A arvore tem recall treino 0.8090 contra 0.7759. Os testes de software nao demonstram generalizacao estatistica.

| Modelo | Recall com derivadas | Recall sem derivadas | AUC com | AUC sem |
|---|---:|---:|---:|---:|
| Regressao Logistica | 0.7980 | 0.8013 | 0.8449 | 0.8460 |
| Arvore de Decisao | 0.7759 | 0.7773 | 0.8304 | 0.8287 |
| Random Forest | 0.7171 | 0.7251 | 0.8447 | 0.8449 |

A ablacao conjunta nao demonstra ganho consistente. As tres derivadas foram mantidas como hipoteses previstas no escopo, sem alegar superioridade e sem escolher pelo teste. A regressao sem derivadas tem recall ligeiramente maior; isso e uma alternativa plausivel para trabalho futuro. A avaliacao final publicada corresponde apenas a configuracao pre-especificada com derivadas. Nao foi feita busca individual extensa de features.

Correlacoes exclusivamente no treino: gasto_medio_observado vs MonthlyCharges = 0.9963 (forte redundancia aproximada); qtd_servicos_ativos vs MonthlyCharges = 0.8521; cliente_recente vs tenure = -0.8060. cliente_recente facilita um corte nao linear para a logistica; contagem de servicos resume combinacoes. As correlacoes nao comprovam utilidade incremental. contrato_mensal foi excluida por duplicar exatamente o one-hot de Contract. Limite aprendido no treino completo: 16 meses; cada dobra aprende seu proprio limite.

## Diagnostico e interpretacao

Churn historico: 26.54%. Nao cancelados no recorte: 5174; destes, alto risco: 641. Soma de mensalidades dos nao cancelados de alto risco: 50832.25 UM. Soma mensalidade x score sobre todos os nao cancelados: 114630.62 UM.

Sao ilustracoes em dados historicos, sem prova de perda esperada calibrada, receita recuperada, causalidade ou efeito de intervencao. Nao ha validacao externa, calibracao ou avaliacao longitudinal. Scores OOF do treino usam o modelo escolhido nesse mesmo treino, portanto nao sao avaliacao independente da selecao.

### Padroes historicos: Contract

```
      Contract  clientes  churn  taxa_churn_pct
Month-to-month      3875   1655           42.71
      One year      1473    166           11.27
      Two year      1695     48            2.83
```

### Padroes historicos: tenure

```
 faixa_tenure  clientes  churn  taxa_churn_pct
(-0.001, 6.0]      1481    784           52.94
  (6.0, 12.0]       705    253           35.89
 (12.0, 24.0]      1024    294           28.71
 (24.0, 48.0]      1594    325           20.39
 (48.0, 72.0]      2239    213            9.51
```

### Padroes historicos: cobranca

```
faixa_mensalidade  clientes  churn  taxa_churn_pct
   (18.249, 35.5]      1762    198           11.24
    (35.5, 70.35]      1766    434           24.58
   (70.35, 89.85]      1757    659           37.51
  (89.85, 118.75]      1758    578           32.88
```

### Padroes historicos: InternetService

```
InternetService  clientes  churn  taxa_churn_pct
    Fiber optic      3096   1297           41.89
            DSL      2421    459           18.96
             No      1526    113            7.40
```

### Padroes historicos: TechSupport

```
        TechSupport  clientes  churn  taxa_churn_pct
                 No      3473   1446           41.64
                Yes      2044    310           15.17
No internet service      1526    113            7.40
```

## Matrizes agregadas das dobras de validacao

Cada observacao do treino e validada uma vez. Essas matrizes nao incluem o teste reservado.

| Modelo | VN | FP | FN | VP |
|---|---:|---:|---:|---:|
| Regressao Logistica | 3033 | 1106 | 302 | 1193 |
| Arvore de Decisao | 3031 | 1108 | 335 | 1160 |
| Random Forest | 3300 | 839 | 423 | 1072 |
