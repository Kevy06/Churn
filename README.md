# Previsão de Churn em Telecomunicações

Pipeline de análise de dados e aprendizado de máquina para identificar padrões de cancelamento e organizar registros por **score estimado de risco**. O projeto integra preparação de dados, comparação de modelos, avaliação estatística, inferência e um dashboard interativo que acompanha os resultados de cada execução.

A base utilizada é a **IBM Telco Customer Churn**, com 7.043 registros históricos. A solução permite explorar fatores associados ao churn e apoiar a definição de prioridades para análises de retenção.

## Execução com um comando

Dentro da pasta do projeto, execute:

```sh
python main.py
```

Esse comando:

1. Cria e utiliza automaticamente o ambiente virtual `.venv`.
2. Instala as dependências caso estejam ausentes.
3. Executa o pipeline completo sobre a base padrão.
4. Gera os resultados, gráficos, modelo e dashboard em `resultados/`.
5. Executa a suíte de testes.
6. Abre o dashboard no navegador após a conclusão bem-sucedida das etapas anteriores.

**Não é necessário ativar o ambiente virtual manualmente.** A instalação inicial requer internet; com as dependências instaladas e a base disponível, o pipeline e o painel podem ser executados offline. Se uma etapa falhar, o comando interrompe a execução e exibe o erro.

Para executar tudo sem abrir o navegador:

```sh
python main.py --sem-abrir
```

### Primeiro acesso

Pré-requisitos: Git para clonagem e Python instalado, disponível no terminal. Ambiente validado: **Python 3.14.0 no Windows**.

```sh
git clone https://github.com/Kevy06/Churn.git
cd Churn
python main.py
```

No Linux/macOS, use `python3` se esse for o comando da instalação local. O inicializador contempla a estrutura de ambientes virtuais desses sistemas; a execução documentada e validada foi realizada no Windows.

## O que o projeto entrega

| Recurso | Aplicação |
|---|---|
| Inspeção e limpeza dos dados | Identifica inconsistências, trata valores ausentes e registra as alterações realizadas. |
| Análise exploratória | Compara cancelamentos por contrato, tempo de vínculo, cobrança, internet e serviços. |
| Engenharia de features | Resume padrões de consumo, quantidade de serviços e vínculo recente. |
| Comparação de modelos | Avalia Regressão Logística, Árvore de Decisão e Random Forest com critérios explícitos. |
| Score individual | Organiza os registros por risco estimado e faixa de priorização. |
| Inferência sem rótulo | Aplica o pipeline salvo a novos registros sem a coluna `Churn`. |
| Dashboard offline | Reúne métricas, indicadores, filtros, busca por ID e paginação da lista completa. |
| Rastreabilidade | Registra fonte, hash do CSV, execução, limpeza, partições e resultados. |
| Testes automatizados | Verifica regras de tratamento, validação dos modelos e integração com o dashboard. |

## Benefícios e riscos mitigados

O projeto organiza uma sequência reproduzível que vai do CSV até a análise dos resultados. Isso reduz etapas manuais e facilita a conferência entre dados, modelos e apresentação.

| Problema | Como o projeto contribui |
|---|---|
| Dificuldade para definir prioridades de análise | Ordena registros por score e permite explorar grupos por risco, contrato e internet. |
| Avaliação excessivamente otimista | Mantém o teste reservado e ajusta transformações somente no treino de cada divisão. |
| Escolha de modelo sem critério claro | Compara três algoritmos usando validação cruzada e prioriza recall da classe churn. |
| Overfitting pouco visível | Reporta métricas de treino e validação, médias e desvios-padrão, permitindo avaliar diferenças de desempenho. |
| Dados inconsistentes ou entrada incorreta | Valida campos obrigatórios, valores numéricos e suficiência das classes; não substitui silenciosamente um CSV ausente. |
| Painel desatualizado | Constrói os dados e o HTML a partir da execução atual, na pasta de saída configurada. |
| Perda de rastreabilidade | Preserva o CSV bruto e gera relatórios e arquivos intermediários para auditoria. |
| Interpretação indevida dos indicadores | Separa histórico, registros não cancelados no recorte, scores e métricas; explicita populações e fórmulas monetárias. |

A priorização pode apoiar o planejamento de análises e contatos preventivos. Seu efeito sobre cancelamentos e custos precisa ser medido em uma aplicação real: o projeto não demonstra redução de churn ou retorno financeiro decorrente de intervenções.

## Arquitetura do pipeline

```text
CSV de entrada
    → Inspeção, validação e limpeza
    → Separação estratificada entre treino e teste
    → Validação cruzada no treino
        → Features aprendidas na dobra
        → Imputação, padronização e codificação
        → Comparação dos três modelos
    → Seleção e ajuste do modelo no conjunto de treino
    → Avaliação final no teste reservado
    → Scores históricos e modelo para inferência
    → Relatórios, gráficos e dashboard
```

### Preparação dos dados

- O CSV bruto é preservado.
- IDs ausentes são removidos; para IDs duplicados, mantém-se a primeira ocorrência, com contagens no relatório.
- `TotalCharges` vazio com `tenure = 0` é preenchido com zero; quando `tenure > 0`, a linha é removida e reportada.
- Rótulos de `Churn` diferentes de `Yes` e `No` são removidos e reportados.
- Valores numéricos negativos, infinitos, textos numéricos inválidos e valores de `tenure` incompatíveis interrompem a execução.
- Valores ausentes restantes são tratados pelos imputadores ajustados no treino.
- Categorias como `No` e `No internet service` mantêm seus significados distintos.
- Outliers são reportados pelo método IQR, sem remoção automática.

### Features derivadas

| Feature | Definição e uso |
|---|---|
| `gasto_medio_observado` | `TotalCharges / tenure`; quando o vínculo é zero, o valor fica ausente para imputação no treino. |
| `qtd_servicos_ativos` | Contagem dos serviços ativos, incluindo internet DSL ou fibra. |
| `cliente_recente` | Indicador baseado em um corte de `tenure` aprendido por uma árvore de profundidade 1 exclusivamente no treino de cada divisão. |
| `contrato_mensal` | Disponível na função exploratória; excluída do modelo por duplicar a informação do one-hot de `Contract`. |

A ablação conjunta das derivadas não mostrou ganho consistente. As três features utilizadas são mantidas como hipóteses de representação dos dados, sem alegação de superioridade. A análise de redundância e os resultados estão documentados em [docs/resultados.md](docs/resultados.md).

## Avaliação dos modelos

- **Separação:** 80% para treino e 20% para teste, com estratificação e semente 42.
- **Comparação:** cinco dobras estratificadas exclusivamente no treino.
- **Seleção:** maior recall; desempates por F1, ROC-AUC e nome em ordem alfabética.
- **Métricas:** recall, precisão, F1, acurácia, ROC-AUC e matriz de confusão.
- **Controle de vazamento:** features aprendidas, imputação, escala e one-hot fazem parte do mesmo Pipeline.
- **Avaliação final:** somente o modelo selecionado é avaliado no teste reservado, sem usar esse conjunto para ajustar features, hiperparâmetros ou limiares.

O recall prioriza a identificação de cancelamentos, mas precisa ser interpretado junto à precisão. Falsos positivos podem gerar contatos ou benefícios desnecessários; falsos negativos deixam cancelamentos sem identificação.

### Resultados da execução validada

Base IBM: **7.043 registros**, sendo **5.634 de treino** e **1.409 de teste**. Modelo selecionado: **Regressão Logística**.

| Métrica | Teste reservado |
|---|---:|
| Recall | 78,34% |
| Precisão | 49,66% |
| F1 | 60,79% |
| Acurácia | 73,17% |
| ROC-AUC | 0,8420 |

Matriz de confusão: **738 verdadeiros negativos, 297 falsos positivos, 81 falsos negativos e 293 verdadeiros positivos**. Recall médio da validação cruzada: **79,80% ± 3,50 pontos percentuais**.

Esses números correspondem à execução documentada da base IBM. Novas entradas podem produzir resultados diferentes; os arquivos e o dashboard da execução devem ser usados para consultar os valores atuais. A suíte validada possui **22 testes aprovados**. Testes de software aprovados não comprovam ausência de overfitting ou generalização para outras populações.

## Dashboard e priorização

O painel é gerado em `resultados/dashboard.html`, com os dados incorporados ao HTML e sem dependência de CDN. Inclui:

- Identificação da fonte, execução e método de avaliação.
- Comparação das métricas de validação cruzada e avaliação final do modelo selecionado.
- Separação entre todos os registros históricos e os não cancelados no recorte.
- Busca por ID, filtros combinados por faixa de risco, contrato e internet e paginação de 50 registros.
- Indicadores com populações e fórmulas explícitas.
- Registro de intenção local ao navegador, com status e opção de limpeza.

O registro de intenção não envia mensagens ou comprova contato ou retenção. Sua persistência depende do armazenamento local permitido pelo navegador.

| Faixa | Score estimado de risco |
|---|---|
| Baixo | Menor que 0,40 |
| Médio | De 0,40 a menos de 0,70 |
| Alto | Maior ou igual a 0,70, incluindo 1,0 |

As faixas servem à priorização. O limiar de classificação utilizado nas métricas é **0,50**. Sem validação de calibração suficiente, o score não deve ser interpretado como probabilidade calibrada.

## Execuções específicas

Os comandos abaixo permitem executar etapas individuais. Não é necessário utilizá-los para a execução completa com `python main.py`.

### Outra entrada ou pasta de saída

```sh
.venv/Scripts/python churn.py --csv caminho/outra.csv --saida resultados-outra --sem-graficos
```

No Linux/macOS, substitua `.venv/Scripts/python` por `.venv/bin/python`. Também é possível ativar o ambiente virtual e usar apenas `python`: no PowerShell, `.\.venv\Scripts\Activate.ps1`; no Linux/macOS, `source .venv/bin/activate`.

Opções disponíveis no pipeline:

| Opção | Função |
|---|---|
| `--csv` | Define o CSV de entrada. |
| `--saida` | Define a pasta dos resultados e do painel. |
| `--sem-graficos` | Omite os PNGs; o dashboard continua disponível. |
| `--data-referencia` | Define a âncora das coortes de adesão estimada; padrão fixo `2026-12-02`. |
| `--coluna-data` | Agrupa registros pela coluna de data informada, validando sua existência e seus valores. |

### Predição para novos registros

```sh
.venv/Scripts/python churn.py --csv novos-sem-churn.csv --modelo resultados/modelo.joblib --saida predicoes
```

O CSV deve conter `customerID` e os campos originais exigidos pelo modelo salvo, sem `Churn`. A preparação e o corte de cliente recente aprendidos no treino são reutilizados. Categorias novas são aceitas pelo codificador; campos adicionais não entram no modelo. O resultado é salvo em `predicoes/predicoes_novos.csv`.

### Testes e regeneração do painel

```sh
.venv/Scripts/python -m pytest -q
.venv/Scripts/python gerar_dashboard.py --saida resultados
```

O segundo comando reconstrói o HTML a partir dos resultados já existentes; para processar uma nova entrada, execute o pipeline.

## Estrutura do projeto

```text
Churn/
├── main.py                    # Execução completa com um comando
├── churn.py                   # Preparação, avaliação, scores e inferência
├── gerar_dashboard.py         # Construção dos dados e HTML do painel
├── dashboard_template.html    # Interface offline
├── test_churn.py              # Testes automatizados
├── conftest.py                # Isolamento das pastas temporárias de teste
├── pytest.ini                 # Configuração dos testes
├── requirements.txt           # Dependências de execução
├── requirements-dev.txt       # Dependências de desenvolvimento
├── requirements-lock.txt      # Versões do ambiente validado
├── data/                      # Base bruta preservada
├── resultados/                # Saídas geradas por execução
└── docs/                      # Arquitetura, resultados e evidências
```

### Principais saídas

| Arquivo | Conteúdo |
|---|---|
| `dados_limpos.csv` | Dados após as regras de limpeza. |
| `dados_com_features.csv` | Transformação com o corte aprendido no treino; arquivo de auditoria, não entrada para validar modelos. |
| `metricas_modelos.csv` | Médias, desvios-padrão de treino e validação e matrizes agregadas das dobras. |
| `metricas_teste.csv` | Avaliação final do modelo selecionado. |
| `ablacao_sem_derivadas.csv` | Comparação com somente os campos originais, usando o treino. |
| `correlacoes_treino.csv` | Correlações numéricas calculadas exclusivamente no treino. |
| `particoes.csv` | Identificação dos registros de treino e teste. |
| `score_risco_clientes.csv` | Scores históricos, faixas e origem de cada score. |
| `modelo.joblib` | Pipeline ajustado nos 80% de treino, disponível para inferência. |
| `importancia_global.csv` | Coeficientes absolutos ou importância por impureza, conforme o modelo selecionado. |
| `churn_por_*.csv` | Análises descritivas por categoria ou faixa. |
| `coortes_*.csv` | Agrupamentos temporais descritivos, com origem indicada no relatório. |
| `relatorio.json` | Fonte, hash da entrada, execução, regras, métricas e indicadores. |
| `dashboard_data.json` e `dashboard.html` | Dados e interface referentes à mesma execução. |

Os scores históricos distinguem observações do treino pontuadas fora da dobra e observações do teste reservado. Os scores fora da dobra, após a seleção nesse mesmo treino, não constituem uma avaliação independente da seleção. Predições para novos registros são uma saída separada, sem métricas quando não há rótulos observados.

## Limitações e cuidados de interpretação

- **Recorte histórico:** a base pública não representa uma carteira operacional atual. A priorização dos registros não cancelados é ilustrativa.
- **Tempo:** a base padrão não contém datas reais. Coortes calculadas por referência menos `tenure` não representam evolução mensal de churn. Uma coluna de data isolada também não comprova churn operacional por período.
- **Indicadores monetários:** soma de mensalidades de alto risco e soma de mensalidade × score têm populações e fórmulas diferentes. São expressas em **UM**, sem conversão para reais, e não representam receita recuperada ou economia comprovada. A ponderação pelo score não comprova perda esperada calibrada.
- **Interpretação:** associações estatísticas não demonstram causalidade. Importância global de variáveis não explica motivos individuais de cancelamento.
- **Generalização:** há sinais de overfitting, especialmente na Random Forest. Não foram realizadas validação externa, avaliação longitudinal ou demonstração de efeitos de intervenções.
- **Escopo:** a solução oferece análise, priorização e registro local de intenção; não inclui CRM, autenticação ou execução de campanhas.

## Dependências e resolução de problemas

O comando único instala `requirements-lock.txt` quando detecta dependências ausentes. Esse arquivo registra as versões diretas e transitivas do ambiente Windows/Python 3.14 validado. `requirements.txt` contém as dependências de execução; `requirements-dev.txt` acrescenta as de desenvolvimento.

| Situação | Orientação |
|---|---|
| `python` não encontrado | Verifique a instalação e a configuração do PATH; no Linux/macOS, tente `python3`. |
| Falha na primeira instalação | Verifique o acesso à internet e as permissões de escrita na pasta do projeto. |
| Ambiente existente com versões incompatíveis | Instale as versões registradas com `.venv/Scripts/python -m pip install -r requirements-lock.txt`. |
| CSV personalizado ausente | Corrija o caminho; a execução não substitui o arquivo pela base padrão. |
| Campos ausentes ou classes insuficientes | Confira o esquema exigido e a mensagem de validação. |
| Dashboard não abre automaticamente | Abra `resultados/dashboard.html` ou o arquivo na pasta definida em `--saida`. |
| Registro local não persiste | Verifique se o navegador permite armazenamento local para o arquivo. |

Os caminhos personalizados são relativos ao diretório do comando; a base padrão é resolvida em relação ao script. Carregue arquivos `joblib` apenas de fontes confiáveis e com ambiente compatível. As pastas temporárias dos testes são isoladas por execução e ignoradas pelo Git.

## Documentação técnica e fonte dos dados

- [Arquitetura, regras de limpeza e dicionário de features](docs/arquitetura.md).
- [Comparação dos modelos, avaliação final e limitações](docs/resultados.md).
- [Comandos executados e evidências de testes](docs/evidencias.md).
- [Roteiro de demonstração](docs/demonstracao.md).
- [IBM Telco Customer Churn — repositório de origem](https://github.com/IBM/telco-customer-churn-on-icp4d).
