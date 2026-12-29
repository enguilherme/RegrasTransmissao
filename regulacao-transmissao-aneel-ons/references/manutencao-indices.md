# Manutenção dos índices

Leia só para atualizar a skill. Para saber o que está velho: `python3 scripts/resolver_vigente.py --status`. Depois de qualquer mudança, rode os testes (`python3 -m unittest discover -s tests`, a partir da raiz do repositório).

| O que mudou | O que fazer |
|---|---|
| **Procedimentos de Rede** (`pr_vigentes.tsv`) | Abra a página Vigentes num navegador, expanda módulos e submódulos e registre, para cada documento, submódulo, tipo, revisão, vigência e nome do arquivo do link "Baixar". Atualize a data na primeira linha (`# instantaneo: AAAA-MM-DD`) e rode `python3 scripts/gerar_indice_md.py` para regerar a lista de `ons-procedimentos-de-rede.md`. |
| **Documento RS com quadro de prazos** (o `--status` lista os que mudaram) | Releia o quadro e corrija as linhas em `obrigacoes.tsv`: prazo, regra, revisão e local. Atualize `# conferido_em:`. As regras de prazo aceitas estão no início de `scripts/consultar_obrigacoes.py`. |
| **RSTE, qualquer módulo** | Atualize a tabela de `aneel-rste.md`, releia o módulo e corrija `rste-itens.md` e as linhas dele em `obrigacoes.tsv`. |
| **RSTE, Módulo 4** | Além disso, releia a Seção 4.3 e atualize juntos `parametros_pv_rste.json` (revisão, vigência, `conferido_em`, fatores, tipos, limites) e `rste-parcela-variavel.md`. |
| **Proret** | Rode `python3 scripts/atualizar_proret.py --baixar --check`. Se acusar diferença, rode sem `--check` (ou passe o HTML salvo da página, se a rede não alcançar `www.gov.br`), confira o `git diff` de `proret_vigentes.tsv` e atualize em `aneel-proret.md` o cabeçalho, a lista de módulos e a tabela de mudanças programadas. |
| **PROPDI** | Reabra a página do leis.org e confira se há alteração posterior. Se um anexo mudar (nova revisão ou consolidação), releia-o e atualize juntos `propdi.md` e `parametros_propdi.json` (`revisao`, `conferido_em`, `alteracoes_posteriores`, valores). |
| **Submódulo do Módulo 9 (IN)** | Confira as fórmulas e atualize `indicadores_sm92.json` (9.2) ou o bloco do submódulo em `indicadores_modulo9.json`. |
| **Demais arquivos de referência** | Atualize à mão o cabeçalho "Instantâneo levantado em". |
