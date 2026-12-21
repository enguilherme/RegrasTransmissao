# Changelog

## [1.2.0] - 2026-12-21

### Adicionado
- Calculadora de Parcela Variável `scripts/calcular_pv.py` (PVI e PVRO): memória de cálculo em Markdown ou JSON, faixas de fator K por evento ou acumuladas no mês, fator de redução para restrição operativa, teto, eventos excluídos e eventos que atravessam a virada do mês. Não traz parâmetros normativos embutidos e recusa calcular sem a fonte de cada um.
- Calculadora de prazos `scripts/calcular_prazo.py`: vencimento em dias corridos e úteis, dias entre duas datas, feriados nacionais (com Sexta-feira Santa pela Páscoa), pontos facultativos e feriados locais opcionais.
- `resolver_vigente.py --tema`: do assunto da pergunta aos documentos do mapa de temas, com a revisão vigente de cada submódulo.
- `resolver_vigente.py --status`: data e idade de todos os índices; `--vigentes` esconde revisões superadas.
- Guia `references/calculos.md` com o fluxo de cálculo e o formato de entrada.
- README: seção "Comandos por funcionalidade".
- 31 testes novos (`tests/test_calculos.py`) e 2 evals novos (cálculo de PVI com dados e vencimento de prazo).

### Alterado
- `SKILL.md`: tabela de ferramentas, seção "Cálculos" e descrição que menciona os cálculos.
- Eval `calculo-pvi`: novo critério contra fatores de memória.

## [1.1.0] - 2026-12-21

### Adicionado
- Casos de teste (evals) em `regulacao-transmissao-aneel-ons/evals/`: 12 perguntas com resultado esperado e critérios verificáveis.
- Testes automáticos em `tests/test_indices.py` para o script e a consistência dos índices.
- Script `gerar_indice_md.py`, que regera a lista de `ons-procedimentos-de-rede.md` a partir do TSV.
- GitHub Action de release: ao enviar uma tag `v*`, roda os testes, gera o `.zip` da skill e publica o release com as notas do CHANGELOG.
- `resolver_vigente.py` mostra a data do instantâneo e avisa quando o índice passa de 60 dias (data registrada na primeira linha de `pr_vigentes.tsv`).

### Alterado
- `pr_vigentes.tsv` passa a ser a única fonte de revisão, vigência e link; `ons-procedimentos-de-rede.md` lista só submódulos e tipos (de 53 KB para 11 KB).
- `SKILL.md`: caminho do script relativo ao diretório da skill e alerta para a sigla RAP (Receita Anual Permitida × Relatório de Análise de Perturbação).

### Corrigido
- `resolver_vigente.py`: data inválida em `--data` gera mensagem clara em vez de erro do Python; saída cortada (`| head`) não gera erro.

## [1.0.0] - 2026-12-20

### Adicionado
- Primeira versão da skill `regulacao-transmissao-aneel-ons`.
- Índices da RSTE (ANEEL), dos Procedimentos de Rede, do MPO e das Referências do ONS, levantados em 20/12/2026.
- Script `resolver_vigente.py` para escolher a revisão vigente de cada documento.
