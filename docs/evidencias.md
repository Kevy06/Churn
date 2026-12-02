# Evidências de execução e testes

Auditoria local em 2026-12-02, Windows, Python 3.14.0. Dependências diretas e transitivas em `requirements-lock.txt`. Base IBM preservada (nenhuma alteração em `data/` no diff). O hash completo da entrada consta em `resultados/relatorio.json` e no painel.

## Comandos executados

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pandas==2.3.3 numpy==2.3.5 scikit-learn==1.7.2 matplotlib==3.10.7 pytest==9.0.1 joblib==1.5.2
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python churn.py --data-referencia 2026-12-02
.\.venv\Scripts\python churn.py --csv resultados-alternativos/entrada.csv --saida resultados-alternativos/execucao --sem-graficos
.\.venv\Scripts\python churn.py --csv resultados-alternativos/novos.csv --modelo resultados-alternativos/execucao/modelo.joblib --saida resultados-alternativos/predicao
.\.venv\Scripts\python churn.py --csv resultados-alternativos/novos-ibm.csv --modelo resultados/modelo.joblib --saida resultados-alternativos/predicao-ibm
.\.venv\Scripts\python gerar_dashboard.py --saida resultados
node verificar_dashboard.cjs resultados/dashboard.html
node verificar_dashboard.cjs resultados-alternativos/execucao/dashboard.html
git diff --check
```

As entradas alternativas foram geradas com `base_sintetica(400, seed=25)` de test_churn.py, salvando CSV em resultados-alternativos/entrada.csv; `novos.csv` contém os primeiros 12 desses registros sem Churn. `novos-ibm.csv` contém os primeiros 12 registros IBM sem Churn. São cenários de verificação, sem alegação de validade científica da base sintética.

## Resultados observados

- Suíte: 22 testes aprovados. Inclui corte aprendido somente por partição de treino, transformação sem alvo, métricas de CV e contagens da matriz, limpeza, campos ausentes, dados vazios, valores inválidos, classes insuficientes, IDs ausentes/duplicados, limites 0,40/0,70/1,0, pipeline customizado, dados atuais do painel e inferência persistida.
- IBM: 7.043 linhas antes e depois da limpeza; 11 TotalCharges vazios com tenure zero corrigidos para zero. Treino 5.634, teste 1.409. Selecionado: Regressão Logística. Métricas e discussão em resultados.md.
- Alternativa: 400 registros; selecionada Árvore de Decisão. Teste sintético: acurácia 0,5125, precisão 0,2941, recall 0,4000, F1 0,3390, ROC-AUC 0,5411. O resultado fraco é reportado sem mascaramento: esse cenário serve para integração e atualização dos dados.
- Inferência sem Churn: 12 predições com o modelo alternativo e 12 com o modelo IBM. Uma tentativa de usar o modelo IBM com o esquema reduzido sintético foi corretamente rejeitada por ausência dos campos originais adicionais.
- Consistência automática: relatório JSON igual ao resumo incorporado no painel; quantidade completa de linhas igual ao CSV de scores; métricas de teste iguais ao CSV; modelo e soma de mensalidades conferidos nas duas execuções.
- Chrome headless via Playwright disponível no cache local: nenhum erro JavaScript. Busca encontrou registro situado após os primeiros 150; consulta inexistente exibiu mensagem e tabela vazia; filtros simultâneos de não cancelados, alto risco, contrato mensal e fibra encontraram 519 registros IBM e 14 sintéticos. Paginação avança e retorna; intenção persiste ao recarregar e pode ser limpa. Recursos HTTPS bloqueados durante a verificação; o painel funciona sem CDN. Verificada largura de 390 px sem overflow da página; tabelas possuem rolagem própria. Captura em dashboard-mobile.png.
- `git diff --check`: sem problemas de whitespace. Nenhum push ou publicação.

## Ajustes no ambiente e limites dos testes

A instalação inicial sem acesso de rede falhou e foi repetida com a permissão de execução externa concedida pelo ambiente. O Windows restrito bloqueou a reutilização/exclusão de pastas temporárias do pytest. conftest.py passou a criar uma pasta exclusiva por execução em .pytest_tmp/ (ignorada no Git), sem depender do temporário global ou remover pastas anteriores. É possível limpar essas pastas manualmente após a auditoria conforme as permissões locais.

Falhas iniciais de regex vieram de acentos corrompidos durante gravação via PowerShell e foram corrigidas para UTF-8. A precisão de uma dobra sintética sem predições positivas gerava aviso; foi definida explicitamente como zero nesse caso, em vez de silenciar avisos globalmente.

Verificações de navegador usam a instalação local de Playwright/Chrome e são opcionais para executar o pipeline. `verificar_dashboard.cjs` registra a auditoria de interface; fora deste ambiente pode exigir instalação separada do Playwright e adaptação do caminho do navegador. A suíte Python não exige navegador.

Não há cobertura de todos os navegadores, validade externa, calibração, análise causal, custos de intervenção ou garantia de retenção. O botão registra intenção local, sem contato real. As métricas medem o recorte reservado da base pública, não desempenho empresarial futuro. Os arquivos de execução ficam ignorados em resultados/ e resultados-alternativos/; os documentos de evidência são versionáveis.

Execução final da suíte após os ajustes: 22 passed in 129.20s (0:02:09), sem avisos.
