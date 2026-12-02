# Demonstração ao professor

1. Ative o ambiente virtual e execute `python churn.py --data-referencia 2026-12-02`. Mostre a base bruta e o hash no relatório, sem editar o CSV.
2. Explique a sequência: limpeza determinística, teste estratificado reservado, cinco dobras no treino, transformação supervisionada dentro do Pipeline e seleção por recall.
3. Abra `resultados/dashboard.html`. Mostre fonte, execução, modelo selecionado e a separação entre métricas de CV e teste. Compare recall com precisão e os erros da matriz de confusão.
4. Mostre todos os registros históricos, depois somente os não cancelados no recorte. Pesquise um ID de fim da lista, combine os três filtros e navegue entre páginas.
5. Registre uma intenção, recarregue a página e limpe o registro. Explique que se trata de registro local ao navegador, sem envio ou retenção efetiva.
6. Desconecte a internet: gráficos HTML, busca e tabela continuam disponíveis. Mostre as cobranças em UM e explique as fórmulas e populações.
7. Execute `python churn.py --csv resultados-alternativos/entrada.csv --saida resultados-alternativos/execucao --sem-graficos` (entrada sintética criada na auditoria). Mostre que são 400 registros e que o modelo escolhido pode mudar. Para reprodução sem esse arquivo local, use qualquer CSV com o esquema descrito no README.
8. Execute inferência com CSV sem Churn e o modelo da mesma entrada. Mostre `predicoes_novos.csv`, sem confundir esses scores com métricas de avaliação.
9. Encerre com as limitações: snapshot histórico, sem calibração, sem causalidade ou retorno financeiro demonstrado, redundância das features e sinais de overfitting sobretudo na Random Forest.

Materiais técnicos foram gerados para revisão do grupo. Não há atribuição automática de autoria ou de contribuições dos integrantes.
