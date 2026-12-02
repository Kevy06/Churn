# Arquitetura, regras e rastreabilidade

Fluxo: CSV preservado → validação e limpeza determinística → separação estratificada 80/20 → validação cruzada no treino → seleção → ajuste nos 80% → teste final → scores históricos e modelo de inferência → arquivos e painel gerados pela mesma execução, via função Python.

A transformação `FeaturesTelco.fit(X, y)` ajusta uma árvore de profundidade 1 para aprender o corte de tenure exclusivamente na partição de treino. `transform(X)` reutiliza o corte, sem ler Churn. Nenhum dataframe com features aprendidas globalmente é usado como entrada da validação. `preparar_xy` descarta inclusive features derivadas preexistentes. Imputadores numéricos (mediana) e categóricos (moda), escala e codificador pertencem ao mesmo Pipeline.

## Dicionário

- customerID: chave textual; não entra no modelo. Ausentes removidos; duplicados mantêm primeira ocorrência (política simples, exige revisão em dados reais).
- Churn: Yes=1, No=0. Outros valores removidos com contagem, sem inferir rótulos.
- tenure: meses inteiros não negativos, obrigatórios; usado no corte supervisionado.
- MonthlyCharges e TotalCharges: valores monetários originais, UM. TotalCharges vazio com tenure zero vira zero; com tenure positivo é removido. Mensalidade ausente é imputada no treino. Negativos, infinito e texto numérico inválido são rejeitados.
- gasto_medio_observado: TotalCharges / tenure; tenure zero resulta em ausente e imputação no treino. Possível redundância aproximada com mensalidade, mas pode refletir diferença entre histórico e cobrança atual.
- qtd_servicos_ativos: quantidade de Yes nos oito serviços mais internet DSL ou Fiber optic; resume os campos, com possível redundância parcial.
- contrato_mensal: indicador exatamente equivalente a Contract=Month-to-month. Calculado apenas para compatibilidade da função exploratória; removido do modelo por redundância exata com one-hot.
- cliente_recente: tenure menor ou igual ao corte aprendido na dobra. Corte degenera para zero se a árvore não encontra divisão; não é regra comercial universal.
- Demais campos originais: gênero, dependência, parceria, idoso, serviços, contrato e cobrança; categorias preservadas (No não equivale a No internet service). Datas e campos extras são excluídos.

Outliers IQR são somente reportados. Limpeza não depende de limiares aprendidos globalmente. Faixas de tenure e cobrança são descritivas, não parâmetros do treinamento.

## Decisões de features

Mantêm-se três derivadas como hipótese acadêmica pré-especificada, sem otimização no teste. A ablação conjunta sem derivadas usa as mesmas dobras de treino e os mesmos estimadores; os resultados reais constam em evidencias.md. Essa ablação não identifica contribuição causal ou isolada de cada feature. contrato_mensal é removida por identidade algébrica; as outras podem ser parcialmente redundantes. Ganhos pequenos não demonstram superioridade estatística.

## Fontes consultadas

Consulta em 2026-12-02:

- [Repositório IBM da base](https://github.com/IBM/telco-customer-churn-on-icp4d): origem do CSV e contexto do exemplo. Não foi encontrada nesta consulta base suficiente para converter cobranças para reais; adota-se UM.
- [scikit-learn: common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): isolamento de treino e teste e prevenção de vazamento com Pipeline. Implementação local fixada em 1.7.2.
- Código e testes locais originais: vazamento em criar_features antes da divisão, seleção por teste, scores sempre logísticos e integração que somente relia JSON antigo. Painel anterior continha métricas e autoria fixas, limite de registros e falsa confirmação de retenção.

Não houve criação de slides, PDF, publicação ou push. Decisões e textos técnicos precisam de revisão do grupo, sem atribuição automática de autoria.
