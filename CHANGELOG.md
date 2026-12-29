# Changelog

## [1.4.2] - 2026-12-29

### Adicionado
- Índice de obrigações e prazos (`references/obrigacoes.tsv`), com 158 itens da RSTE, dos quadros de prazos dos Procedimentos de Rede (documentos RS) e do PROPDI. Cada um traz regra, marco, documento, revisão e quadro ou item.
- `scripts/consultar_obrigacoes.py`: procura por palavra, tema ou documento; calcula a data-limite a partir do marco, para frente ou para trás; monta o calendário do mês, do ano ou dos próximos dias; avisa quando a revisão do documento mudou.
- `scripts/conferir_citacoes.py`: compara a revisão, a versão e a vigência citadas num texto com os índices.
- `references/rste-itens.md`: itens, prazos e percentuais dos Módulos 1 a 6 da RSTE, incluindo ressarcimentos do Módulo 3, periodicidades de manutenção e fatores de emergência de linhas do Módulo 4 e a correspondência de itens entre as seções do Módulo 5.
- Tipo `conv_cancelamento_menos_5_dias` na calculadora de PV (FT – Conversora, Seção 4.3, item 6.9).
- `--status` mostra a idade do índice de obrigações e os documentos que mudaram de revisão.
- 40 testes e 4 evals: calendário do mês, prazo do RAF, receita com pendências (TLP) e periodicidade da termografia.

### Corrigido
- `mapa-temas.md`: a BDIT agora aponta para o SM 7.3, o CPST para o SM 8.1 e o PAR para o SM 3.1. Há linhas novas para obrigações, compartilhamento, conexão de terceiros e ADS.
- `rste-parcela-variavel.md`: faltavam os itens 6.8 a 6.10 (os itens 6.1 a 6.7 não valem para a FT – Conversora), 3.7.3 (relatório de queimadas até 31/12), 3.2, 3.6 e 2.1.2.

### Alterado
- `SKILL.md`: o fluxo ganhou uma conferência final das citações e das exceções, e a resposta passa a dizer quando a base foi só um resumo da skill. PMI entra nas siglas de dois sentidos.
- A manutenção dos índices saiu do `SKILL.md` e foi para `references/manutencao-indices.md`.

## [1.4.1] - 2026-12-21

### Alterado
- Formato da resposta (`SKILL.md`): a resposta direta passa a ter de 3 a 6 frases (era de 1 a 3). Os critérios dos 8 evals que conferem o formato foram ajustados para o mesmo intervalo.

### Adicionado
- Teste que confere se o intervalo de frases do `SKILL.md` e o dos critérios dos evals são o mesmo.

## [1.4.0] - 2026-12-21

### Alterado
- Fontes oficiais dos acervos da ANEEL:
  - RSTE: repositório oficial `git.aneel.gov.br/publico/centralconteudo`, pasta `procreg/regtransm`;
  - Proret: mesmo repositório, pasta `procreg/proret`;
  - PROPDI: página da REN nº 1.045/2022 no leis.org.
  As páginas do gov.br da RSTE e do Proret continuam em uso só para confirmar qual versão está vigente (o repositório guarda todas as versões sem dizer qual vale), e a do Proret segue como entrada do `atualizar_proret.py`.
- O terceiro acervo da ANEEL passa a ser só o PROPDI ("Procedimentos dos Programas de P&D"). O **PROPEE** saiu dos acervos: pergunta sobre ele é tratada como fora do escopo. `aneel-propee-propdi.md` virou `aneel-propdi.md`.
- O texto das notas do release lista os acervos da ANEEL (RSTE, Proret e PROPDI).

### Adicionado
- Teste que confere se `SKILL.md`, README e os arquivos de referência trazem as mesmas fontes oficiais.
- Eval `propee-fora-do-escopo`.

## [1.3.1] - 2026-12-21

### Corrigido
- `calcular_indicador.py` não rodava no Python 3.15: seis textos de ajuda do `argparse` (`--unidade` e as opções do `gie`) tinham `%` sem escape, e a partir dessa versão o `argparse` recusa a ajuda malformada já ao definir a opção. Foi isso que fez a Action de release da v1.3.0 falhar nos testes. Os `%` agora estão escapados (`%%`).

### Adicionado
- Teste que roda o `--help` de todos os scripts e subcomandos, para pegar esse erro em qualquer versão do Python.

## [1.3.0] - 2026-12-21

### Adicionado
- Calculadora de indicadores `scripts/calcular_indicador.py`, com memória de cálculo em Markdown ou JSON:
  - `frequencia`: padrão de frequência de outros desligamentos (RSTE Mód. 4, Seção 4.3, item 2.1.3 e Anexo I), com os tipos que não entram na contagem (4.2.1, 4.2.3, 4.2.4 e 4.2.5), janela de 12 meses e padrão próprio da concessão com fonte;
  - `conversora`: DEI (Eq. 1, item 3.4.1) e disponibilidade anual (Eq. 2, item 3.5) da FT – Conversora;
  - `sm92`: os 49 indicadores do Submódulo 9.2 do ONS (IN, rev. 2020.12), com fórmulas conferidas no PDF em `references/indicadores_sm92.json`, item e número da equação, agregação por função, equipamento ou circuito e fator de anualização do ano;
  - `modulo9`: os 63 indicadores com fórmula dos Submódulos 9.1 (rev. 2026.04), 9.3 (2020.12), 9.4 (2020.12), 9.5 (2021.06), 9.6 (2026.04) e 9.7 (2026.04) do ONS (IN), conferidos nos PDFs em `references/indicadores_modulo9.json`, com item e equação, listas por evento, hora, mês ou recurso, faixas das Tabelas 1 e 2 do 9.1, patamar do SEPERACM, minutos e dias do mês por `--mes`, verificação de coerência dos dados e encaminhamento dos códigos do 9.2 ao `sm92`;
  - `gie`: Grau de Impacto de Interrupção de Energia (SM 9.1, item 2.14), com as Tabelas 3 a 6 e o critério de capital e polo industrial;
  - `vtcd`: classificação de VTCD pelo Quadro 1 e contagem nas Tabelas 1 e 2 do SM 9.7;
  - `formula`: qualquer outro indicador a partir da fórmula transcrita do documento vigente, com avaliação segura da expressão e fonte obrigatória.
- Regras dos indicadores da RSTE em `parametros_pv_rste.json` (bloco `indicadores`).
- `resolver_vigente.py --status` confere se as fórmulas do Módulo 9 (9.1 a 9.7) ainda são das revisões vigentes no índice.
- Dois acervos novos da ANEEL:
  - **Proret** (Procedimentos de Regulação Tarifária): `references/proret_vigentes.tsv` com versão vigente, ato (deduzido do nome do arquivo), situação (vigente, programada, prevista, cancelada, revogada, incorporada), links e outros atos de cada submódulo, levantado em 21/12/2026; `references/aneel-proret.md` com módulos, mudanças programadas para 01/01/2027 (2.5, 2.5 A, 2.7 e 2.7 A), o que interessa à transmissão (Módulo 9: revisão e reajuste da RAP, TUST, melhorias e reforços, preço-teto) e como obter o texto;
  - **PROPEE e PROPDI** (Procedimentos dos Programas de Eficiência Energética e de P&D): `references/aneel-propee-propdi.md` com as normas de aprovação indicadas pela ANEEL (REN 920/2021 e REN 1.045/2022), a situação dos links e o protocolo para obter o texto; o PROPDI tem como fonte a compilação da REN 1.045/2022 no leis.org indicada pela ANEEL.
- `resolver_vigente.py --proret <submódulo | módulo>` e `--proret --busca`: versão vigente e programada por data, sufixo "A", aviso para data anterior ao instantâneo; `--tema` resolve as referências "Proret x.y" do mapa; `--status` inclui os índices novos e lista as versões programadas do Proret.
- **PROPDI com conteúdo**: Módulos 1 a 6 (Anexos I a VI da REN 1.045/2022, rev. 1 — REN 1.074/2023, vigente desde 01/10/2023; Módulo 4 consolidado, com a marcação da REN 1.184/2026 no item 58 c) lidos e resumidos item a item em `references/propdi.md`, com o que interessa à transmissora; regras estruturadas em `references/parametros_propdi.json`.
- Calculadora `scripts/calcular_propdi.py`, com memória de cálculo em Markdown ou JSON: `regras`, `regional` (mínimo de 40% ou 30% para instituições do N/NE/CO e isenção do item 21 c), `saldo` (limite de 24 ou 36 meses em 31/12, com conferência da janela mensal), `despesas` (5% de taxa de administração e de mobilização), `prazos` (48 + 12 meses, ODS/ODI, relatório final, revisão, recurso, GPPDI, aviso de evento e calendário de monitoramento), `ampere` e `ampara` (TOPSIS), com fonte obrigatória para metas e pesos do PEQuI.
- `resolver_vigente.py --status` mostra quando os parâmetros do PROPDI foram conferidos.
- `scripts/atualizar_proret.py`: confere (`--check`) ou regera o índice do Proret a partir da página da ANEEL, baixada (`--baixar`) ou salva no navegador.
- Mapa de temas com a coluna ANEEL (RSTE; Proret; PROPEE/PROPDI) e temas novos: RAP, preço-teto, distribuidoras, encargos setoriais, P&D e eficiência energética.
- 27 testes e 4 evals (`indicador-padrao-frequencia`, `indicador-tdfflt-calculo`, `indicador-gie-classificacao`, `indicador-seperacm-erac`); critério novo em `tdfflt-submodulo-9-2`. Para os acervos novos, 31 testes e 3 evals (`proret-reajuste-rap-vigente`, `propdi-percentual-prazo`, `propdi-regional-saldo-transmissora`).

### Alterado
- `SKILL.md`, `calculos.md`, `mapa-temas.md` e README com os comandos de indicadores e os seis acervos.
- Eval `fora-do-escopo-valor-rap`: o valor da RAP está no contrato ou na resolução homologatória; o Proret traz só a metodologia.
- O avaliador de expressões opera com listas posição a posição no `modulo9`; no `formula`, listas continuam exigindo `sum`, `min`, `max` ou `len`.

## [1.2.0] - 2026-12-21

### Adicionado
- Calculadora de Parcela Variável `scripts/calcular_pv.py`, com memória de cálculo em Markdown ou JSON:
  - modo RSTE (`--rste FAMÍLIA`): fatores Ko e Kp do Anexo I e regras da Seção 4.3 do Módulo 4, rev02 (REN 1.137/2025), cada uma com o seu item — desligamento programado, outros desligamentos (Ko até o 300º minuto), intervenção energizada (4.2.1), urgência (4.2.2), atraso na devolução (4.2.3), religamento não atendido (4.2.4/4.2.5), devolução antecipada (4.2.6), cancelamento com menos de 5 dias (6.5), manutenção de 20 a 30 h (5.3.3) e restrição operativa (PVRO, Eq. 4);
  - PVC da FT – Conversora (Eq. 5, com o adicional de 0,025) e PVA (item 4.1, com 18 parcelas);
  - limites do item 4.5: 50% do PB no mês com saldo deslocado e, com os dados da transmissora, os de 12 meses;
  - Ko/Kp próprios da concessão (item 2.1.4) com fonte obrigatória, e modo com parâmetros próprios para outra revisão;
  - `--regras [FAMÍLIA]` lista famílias, tipos de evento, limites, isenções e critérios especiais.
- `references/parametros_pv_rste.json` e `references/rste-parcela-variavel.md`: Seção 4.3 do Módulo 4 conferida no PDF, item a item.
- Calculadora de prazos `scripts/calcular_prazo.py`: vencimento em dias corridos e úteis, dias entre duas datas, feriados nacionais (com Sexta-feira Santa pela Páscoa), pontos facultativos e feriados locais opcionais.
- `resolver_vigente.py --tema`: do assunto da pergunta aos documentos do mapa de temas, com a revisão vigente de cada submódulo.
- `resolver_vigente.py --status`: data e idade de todos os índices e dos parâmetros da PV; `--vigentes` esconde revisões superadas.
- Guia `references/calculos.md` com o fluxo de cálculo, os tipos de evento e o formato de entrada.
- README: seção "Comandos por funcionalidade".
- 43 testes novos (`tests/test_calculos.py`) e 3 evals novos (cálculo de PVI com dados, PVA e vencimento de prazo).

### Alterado
- `references/aneel-rste.md`: instrumento (REN) e data de vigência de cada módulo e lista de seções, conferidos nos PDFs de 21/12/2026. A descrição do Módulo 6 foi corrigida: ele trata das obrigações do ONS (acesso, contratos, MUST, medição, BDIT), não de intervenções.
- `references/mapa-temas.md`: referências à RSTE por seção e item; retiradas as que apontavam o Módulo 6 para intervenções, perturbações, supervisão, teleassistência e contingência; novas linhas para PVA, PVC, capacidade operativa, encargos, BDIT, queimadas, equipamento reserva e força maior.
- `SKILL.md`: tabela de ferramentas, seção "Cálculos" com o modo RSTE e a conferência da revisão, e descrição que menciona os cálculos.
- Evals de PV (`calculo-pvi`, `calculo-pvi-com-dados`, `desligamento-programado-excedido`) e outros três com os itens e valores conferidos na Seção 4.3.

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
