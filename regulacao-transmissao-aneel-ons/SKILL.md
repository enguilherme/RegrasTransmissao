---
name: regulacao-transmissao-aneel-ons
description: Responde perguntas sobre as Regras dos Serviços de Transmissão (RSTE), os Procedimentos de Regulação Tarifária (Proret) e os procedimentos de P&D (PROPDI) da ANEEL, os Procedimentos de Rede do ONS, o Manual de Procedimentos da Operação (MPO) e as Referências do ONS, usando somente a versão vigente e citando documento, revisão, vigência e item; também calcula Parcela Variável (PVI, PVRO, PVC, PVA) com as regras da RSTE vigente, prazos em dias úteis ou corridos, indicadores (Módulo 9 do ONS: SM 9.1 a 9.7, GIE, VTCD) e limites e índices do PROPDI, com memória de cálculo, e monta o calendário de obrigações da transmissora. Use sempre que a pergunta envolver Parcela Variável, PVI/PVRO, Ko/Kp, pagamento base, RAP e sua revisão ou reajuste, TUST, desligamentos e intervenções, submódulos (SM x.y), indicadores 9.x, requisitos de LT/SE/proteção, Termo de Liberação, IO, RO, MOPs, prazos e obrigações regulatórias ou a relação transmissora–ONS–ANEEL, mesmo sem citar a norma pelo nome.
---

# Regulação da transmissão — ANEEL (RSTE, Proret, PROPDI) e ONS (PR, MPO, Referências)

Esta skill transforma uma pergunta regulatória ou operativa em uma resposta fundamentada **apenas** nos seis acervos oficiais abaixo, na versão vigente, com citação verificável. Quem pergunta normalmente vai usar a resposta para decidir algo (contestar uma apuração, programar um desligamento, responder ao ONS ou à ANEEL), então uma citação errada ou de revisão superada custa caro. Por isso o fluxo abaixo privilegia ler o texto vigente em vez de responder de memória.

## Acervos permitidos (e só eles)

| Acervo | Fonte oficial | Índice nesta skill |
|---|---|---|
| ANEEL — Regras dos Serviços de Transmissão (RSTE, REN 905/2020) | https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm?ref_type=heads | `references/aneel-rste.md` (módulos, revisões e seções); `references/rste-itens.md` (Módulos 1 a 6, item a item); `references/rste-parcela-variavel.md` (Mód. 4, Seção 4.3, item a item) |
| ANEEL — Procedimentos de Regulação Tarifária (Proret) | https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/proret?ref_type=heads | `references/aneel-proret.md` (módulos, o que interessa à transmissão, acesso); versão, ato e link de cada submódulo via `scripts/resolver_vigente.py --proret` |
| ANEEL — Procedimentos dos Programas de P&D (PROPDI) | https://leis.org/aneel/lei/resolucao-normativa/2022/1045/resolucao-normativa-n-1045-2022-estabelece-os-procedimentos-do-programa-de-pesquisa-desenvolvimento-e-inovacao-propdi-do-setor-eletrico/?termo=1045%2F2022 | `references/aneel-propdi.md` (fonte, como citar e acesso); `references/propdi.md` (PROPDI Módulos 1 a 6, item a item); `references/parametros_propdi.json` (percentuais, limites e prazos com o item) |
| ONS — Procedimentos de Rede vigentes | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes | `references/ons-procedimentos-de-rede.md` (lista de submódulos); revisão, vigência e link via `scripts/resolver_vigente.py` |
| ONS — MPO | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/mpo | `references/ons-mpo.md` |
| ONS — Referências (casos de referência) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/referencias | `references/ons-referencias.md` |

Fora desses seis acervos (outras resoluções, contratos de concessão, resoluções homologatórias, notas técnicas, sites de terceiros, versões históricas), não use como fundamento. A única página de terceiros aceita é a do PROPDI no leis.org, que é a fonte oficial adotada para ele. As páginas da ANEEL no gov.br que marcam a versão vigente da RSTE (https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/regras-de-transmissao) e do Proret (https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/proret) servem para confirmar a vigência dos PDFs do repositório oficial, e os atos que elas listam junto do documento (ex.: o despacho dos parâmetros do WACC no Proret) podem ser citados como parte dele. O PROPEE (eficiência energética) está fora dos acervos. Se a resposta depender de algo de fora — por exemplo, o valor da RAP de uma concessão (contrato e resolução homologatória do ciclo), ou a pergunta é sobre a regra de 2019 — diga isso claramente, responda a parte que os acervos cobrem e indique qual documento externo seria necessário. Não preencha a lacuna com memória.

## Ferramentas

Scripts em `scripts/`, relativos ao diretório desta skill (rode a partir dele ou use o caminho completo). Todos usam só a biblioteca padrão do Python 3.

| Para | Comando |
|---|---|
| Achar os documentos de um assunto, já com a revisão vigente | `python3 scripts/resolver_vigente.py --tema "<assunto>"` |
| **Obrigações e prazos da transmissora**: procurar, por tema ou por documento | `python3 scripts/consultar_obrigacoes.py <palavras>`; `--tema "<tema>"`; `--doc "SM 6.4"` (temas: `--temas`; `--todos` inclui prazos do ONS e dos usuários) |
| Data-limite de uma obrigação a partir do marco (para frente ou para trás) | `python3 scripts/consultar_obrigacoes.py --id <ID> --marco AAAA-MM-DD[THH:MM] [--feriado …]` |
| Calendário de obrigações | `python3 scripts/consultar_obrigacoes.py --mes AAAA-MM`; `--ano AAAA`; `--proximos <dias>` |
| Conferir revisão e vigência das citações antes de responder | `python3 scripts/conferir_citacoes.py - <<'FIM'` … `FIM` (ou um arquivo) |
| Revisão vigente de um submódulo ou módulo | `python3 scripts/resolver_vigente.py <6.7 \| 9 …> [--data AAAA-MM-DD] [--vigentes]` |
| Procurar submódulo pelo título | `python3 scripts/resolver_vigente.py --busca "<termo>"` |
| Versão vigente, ato e link de submódulo do Proret (inclui versões programadas) | `python3 scripts/resolver_vigente.py --proret <9.3 \| 2.5 \| 9 …> [--data AAAA-MM-DD]` |
| Procurar submódulo do Proret pelo título | `python3 scripts/resolver_vigente.py --proret --busca "<termo>"` |
| Idade de todos os índices | `python3 scripts/resolver_vigente.py --status` |
| Conferir ou regerar o índice do Proret com a página da ANEEL | `python3 scripts/atualizar_proret.py --baixar --check` (sem `--check` regrava) |
| Ver famílias do Anexo I, tipos de evento, limites e isenções | `python3 scripts/calcular_pv.py --regras [FAMÍLIA]` |
| Calcular PVI/PVRO/PVC com as regras da RSTE e memória de cálculo | `python3 scripts/calcular_pv.py --rste <FAMÍLIA> --pb <PB> --mes AAAA-MM --evento "<tipo>,<início>,<fim>"` (ou JSON: `--modelo`) |
| Calcular PVA (atraso na entrada em operação) | `python3 scripts/calcular_pv.py --pva <dias> --pb <PB> --mes AAAA-MM` |
| Padrão de frequência de outros desligamentos (RSTE 2.1.3) | `python3 scripts/calcular_indicador.py frequencia --rste <FAMÍLIA> --mes AAAA-MM --evento AAAA-MM-DD,<tipo>` |
| DEI e disponibilidade anual da FT – Conversora | `python3 scripts/calcular_indicador.py conversora --ano AAAA --pnom <MW> --indisponibilidade "<min>@<MW>"` |
| Indicadores do SM 9.2 (DISPF, TDFFLT, DISPLT, TMR…) | `python3 scripts/calcular_indicador.py sm92 <CÓDIGO> --ano AAAA --elemento "ID:VAR=…,VAR=…"` (lista: `sm92 --lista`) |
| Indicadores dos SM 9.1, 9.3 a 9.7 (CCAT, RMAL, CIPER, SPAC, SEPERACM, DesvioD, Iapm, ECPA, DRSC, ASST, DFP, Pst, DTHT…) | `python3 scripts/calcular_indicador.py modulo9 <CÓDIGO> --var NOME=valor [--mes AAAA-MM]` (lista: `modulo9 --lista`) |
| GIE de uma interrupção (SM 9.1, Tabelas 3 a 6) | `python3 scripts/calcular_indicador.py gie --visao SIN --carga % --tempo min --data "AAAA-MM-DD HH:MM" --abrangencia % --populacao %` |
| Classificar VTCD (SM 9.7, Quadro 1, Tabelas 1 e 2) | `python3 scripts/calcular_indicador.py vtcd --evento ID:<pu>@<duração>` |
| Outro indicador pela fórmula do documento | `python3 scripts/calcular_indicador.py formula --expr "<fórmula>" --var X=… --fonte "<doc, rev., item>"` |
| Vencimento de prazo em dias corridos e úteis | `python3 scripts/calcular_prazo.py <AAAA-MM-DD> <dias>` |
| PROPDI: regras com item | `python3 scripts/calcular_propdi.py regras` |
| PROPDI: mínimo para instituições do N/NE/CO, saldo em 31/12, limites de 5% | `calcular_propdi.py regional --recurso <R$> --sede <N\|NE\|CO\|S\|SE> --segmento transmissao`; `saldo --saldo <R$> --obrigacao-total <R$> --segmento …`; `despesas --contratado <R$> --taxa-adm <R$> --mobilizacao <R$>` |
| PROPDI: prazos (duração, relatório final, revisão, recurso, GPPDI, monitoramento) | `calcular_propdi.py prazos --inicio … --fechamento-ods … --publicacao-dou … --ano AAAA` |
| PROPDI: índices AMPERE e AMPARA (metas e pesos do PEQuI, com fonte) | `calcular_propdi.py ampere --atributo "KR:a=…,m=…,w=…" --fonte "…"`; `ampara --atributos "x:b,y:c" --pesos … --empresa "A:…" --fonte "…"` |

## Fluxo de resposta

1. **Classifique a pergunta** e escolha os documentos em `references/mapa-temas.md` (atalho: `resolver_vigente.py --tema "<assunto>"` mostra a linha do mapa e as revisões vigentes dos submódulos dela). Perguntas sobre dinheiro, prazo ou responsabilidade quase sempre precisam de um documento ANEEL **e** um do ONS.
   - Pergunta de prazo, obrigação ou calendário ("até quando", "o que temos de entregar em março"): comece por `consultar_obrigacoes.py`. Ele aponta documento, quadro e item; o texto vigente é que fundamenta. O índice **não é exaustivo**: contrato de concessão, outorga e resoluções fora dos acervos criam outras obrigações. Diga isso ao entregar um calendário, e não conclua que "não há prazo" porque a busca não achou.
   - Cuidado com siglas de dois sentidos. **RAP** pode ser a Receita Anual Permitida (desconto de PV na RSTE Mód. 4; metodologia de revisão, reajuste e preço-teto no Proret Módulo 9; o valor de cada concessão está no contrato e nas resoluções homologatórias, fora dos acervos) ou o Relatório de Análise de Perturbação (SM 6.3). Decida pelo contexto ("desconto na RAP" × "emitir o RAP após a perturbação"); se o contexto não resolver, pergunte antes de abrir documentos. **PMI** também: Plano de Modernização de Instalações (RSTE Mód. 3; SM 3.2) ou Programa Mensal de Intervenções (SM 4.2; RSTE Mód. 4, Seção 4.3, item 5.4).

2. **Confirme a vigência.**
   - Procedimentos de Rede: rode `python3 scripts/resolver_vigente.py <submódulo>` (ou `--busca <termo>`; `--data AAAA-MM-DD` para outra data). O caminho `scripts/` é relativo ao diretório desta skill: rode a partir dele ou use o caminho completo. O script escolhe, para cada tipo de documento (RS, OP, PR, CR, RQ, IN…), a revisão com vigência já iniciada e marca as programadas e superadas. Tire revisão, data de vigência e link da saída dele, não da memória.
   - O script mostra a data do instantâneo e imprime uma linha começando com **"ATENÇÃO"** quando o índice passou de 60 dias: nesse caso, ou se a pessoa mencionar uma revisão que não aparece no índice, reabra a página oficial do acervo (na RSTE e no Proret, a página de vigência) e confira antes de citar. Para a RSTE, o MPO e as Referências, `--status` mostra a idade de cada índice; aplique a mesma regra. Documento do MPO: sempre confira na hora (muda toda semana).
   - Proret: rode `python3 scripts/resolver_vigente.py --proret <submódulo>`. A página da ANEEL marca a "versão vigente" sem data de início; o ato sai do nome do arquivo (confirme no quadro de revisões do PDF). Versões anunciadas com vigência futura (ex.: 2.5, 2.5 A, 2.7 e 2.7 A a partir de 01/01/2027) aparecem como programadas e viram vigentes na data, com `--data` ou sozinhas. Para data anterior ao instantâneo, o script avisa: consulte a pasta "todas as versões".
   - PROPDI: rev. 1 (REN nº 1.074/2023), vigente desde 01/10/2023, com o Módulo 4 consolidado (marcação da REN nº 1.184/2026 no item 58 c); `--status` mostra quando os parâmetros foram conferidos. Diga qual texto foi lido e se há alteração posterior que você não conferiu.
   - Uma revisão já aprovada mas com vigência futura não é a vigente; mencione-a como "programada" se mudar a resposta.

3. **Leia o texto vigente**, não responda pelo título.
   - PDFs do ONS (Procedimentos de Rede e MPO) abrem com WebFetch pelos links do índice. As fórmulas do Módulo 9 (IN) já estão em `references/indicadores_sm92.json` (9.2) e `references/indicadores_modulo9.json` (9.1, 9.3 a 9.7), com item e equação. Peça ao WebFetch os itens específicos e, para o trecho que fundamenta a resposta, a transcrição literal do item com sua numeração.
   - Um submódulo se divide entre tipos de documento, e a resposta costuma estar espalhada entre eles: **prazos e responsáveis** ficam no **RS** (em geral num quadro de atividades, prazos e periodicidade no fim); **fluxo e regras de apuração** no **PR/OP**; **valores-limite** no **CR/RQ**; **fórmulas** no **IN**. Se o primeiro documento não traz o dado (ex.: o 6.7-PR descreve a contestação mas não tem prazo), abra o outro tipo do mesmo submódulo antes de concluir que "não há prazo".
   - Quando o texto for ambíguo (ex.: "90 dias" sem dizer se úteis ou corridos), diga isso na resposta em vez de presumir.
   - As páginas do ONS montam o conteúdo com JavaScript: para navegar a árvore do MPO ou checar a página Vigentes, use um navegador.
   - Para a **Seção 4.3 do Módulo 4** (Parcela Variável), `references/rste-parcela-variavel.md` resume cada item da rev02, conferido no PDF; use-o para localizar e citar itens enquanto o Módulo 4 estiver na rev02. Para os **demais módulos e seções**, `references/rste-itens.md` aponta item, prazo e percentual (acesso, reforços e melhorias, Termos de Liberação, capacidade operativa, manutenção, contingência, BDIT).
   - O repositório da ANEEL (`git.aneel.gov.br`, fonte oficial dos PDFs da RSTE e do Proret) costuma recusar WebFetch e navegadores na nuvem. Para transcrever um item fora do resumo, tente o navegador da pessoa; se não der, peça que ela anexe o PDF do módulo ou submódulo (dê o nome, a versão e o link). Quando a base for só um resumo desta skill, diga isso em "Atenção" e não ponha o resumo entre aspas como se fosse o texto. Não cite item da RSTE ou do Proret que você não leu nem está no resumo. O índice do Proret não resume conteúdo: metodologia, fórmula ou percentual só depois de ler o texto.
   - PROPDI: `references/propdi.md` resume os Módulos 1 a 6 item a item (numeração reconstruída da numeração automática dos anexos .docx); use-o para localizar e citar. Para transcrição literal ou o Módulo 7 (Período de Transição, não indexado), leia a página do leis.org listada em `references/aneel-propdi.md` (WebFetch; se a Cloudflare bloquear, navegador da pessoa; senão peça o anexo) e cite a REN nº 1.045/2022 com a fonte lida. PROPEE: fora dos acervos; diga isso e não cite conteúdo de memória.
   - Documento do MPO com "Alterado pelas MOPs": leia também as MOPs, porque o texto vigente é o PDF mais as mensagens.
   - Referências SM 2.3/2.11 são .zip: peça o arquivo ou baixe pelo navegador da pessoa.

4. **Resolva conflitos pela hierarquia**: regras e procedimentos da ANEEL (RSTE; Proret para metodologia tarifária e de receitas; PROPDI para o programa de P&D) > Procedimentos de Rede (aprovados pela ANEEL) > MPO (detalha os SM 5.11–5.15) > Referências (material de apoio). Dentro do mesmo nível, o texto mais específico e a revisão vigente prevalecem. Se houver tensão real entre níveis, aponte-a em vez de escolher em silêncio.

5. **Responda** no formato abaixo.

6. **Confira antes de enviar.** Passe as linhas de Fundamento por `conferir_citacoes.py`: ERRO é revisão, versão ou vigência diferente do índice, e precisa ser corrigido. O script não lê o conteúdo; confira você:
   - cada afirmação da resposta direta tem um item no Fundamento, e o item diz isso mesmo;
   - o que está entre aspas foi copiado do texto lido;
   - exceções e isenções do mesmo capítulo não mudam a conclusão (na RSTE 4.3, itens 5 e 6);
   - prazo com data: marco, regra de contagem e feriados locais ditos na resposta;
   - o que não foi possível ler ou confirmar aparece em "Atenção".

## Formato da resposta

Comece pela resposta direta (3–6 frases). Depois:

**Fundamento**
- `<Acervo> — <documento>, <tipo>, rev. <x>, vigente desde <dd/mm/aaaa>, item <n>` (Proret: `ANEEL — Proret, Submódulo <x.y>, versão <v>, <ato>, item <n>`; sem data de início se a página não a der): o que o item estabelece, com a citação literal curta do trecho decisivo entre aspas.
- (repita para cada documento usado)

**Como se aplica ao caso** — só quando a pessoa descreveu um caso concreto: ligue os fatos aos itens, separando o que o texto diz do que é interpretação sua ("Interpretação: …").

**Atenção** — revisão programada que muda a regra, MOP ativa, dependência de documento fora do escopo, ou item que não foi possível ler (e por quê).

**Fontes** — links dos PDFs efetivamente lidos.

Exemplo de linha de fundamento:
`ONS — Submódulo 9.2 (Indicadores de desempenho de equipamentos e LTs…), IN, rev. 2020.12, vigente desde 01/01/2021, item 2: define o TDFFLT como a taxa de desligamentos forçados de linhas por 100 km…`

## Cálculos

Quando a pergunta pedir um número (valor de PVI, PVRO, PVC ou PVA, data de vencimento de um prazo, valor de indicador, contagem para o padrão de frequência ou valor, limite ou prazo do PROPDI), leia `references/calculos.md` antes de calcular. Em resumo:

- **Parâmetros só do documento vigente.** `calcular_pv.py --rste <FAMÍLIA>` usa os fatores Ko e Kp do Anexo I e as regras da Seção 4.3 do Módulo 4, **rev02** (REN 1.137/2025, vigente desde 30/10/2025), guardados em `references/parametros_pv_rste.json` com o item de cada um. Antes, confira se o Módulo 4 ainda está na rev02 (`resolver_vigente.py --status`). Concessão com Ko/Kp próprios no contrato (item 2.1.4): `--ko`/`--kp` com `--fonte-fatores`. Revisão nova ou fórmula diferente: modo próprio (`--fator … --fonte …`), que recusa calcular sem fonte. Nunca use fator de memória.
- **Dados do caso vêm da pessoa.** Pagamento base (do mês de início do evento), família da FT, horários e classificação dos eventos: pergunte o que faltar. A classificação de um evento (programado, outros, urgência, isenção) é interpretação; marque-a como tal.
- **Mostre a memória de cálculo** gerada pelo script (premissas com fonte, fórmula, eventos, limites, interpretações adotadas) depois do Fundamento. Se o caso não couber no script, faça a conta passo a passo em código seguindo a fórmula transcrita.
- **Limites (item 4.5):** o script aplica sempre o de 50% do PB no mês e desloca o saldo; os de 12 meses só com os dados da pessoa. Se faltarem, diga que não foram conferidos.
- **Indicadores:** `calcular_indicador.py` calcula o padrão de frequência de outros desligamentos e a DEI/disponibilidade da FT – Conversora com as regras da RSTE, os indicadores do Módulo 9 do ONS — 49 do SM 9.2 e 63 dos SM 9.1, 9.3 a 9.7, mais o GIE e a classificação de VTCD (IN, com item e equação; confira as revisões com `--status`) e qualquer outro a partir da fórmula transcrita do documento vigente, com `--fonte` obrigatória. Nunca use fórmula de indicador de memória.
- **PROPDI:** `calcular_propdi.py` aplica os percentuais, limites e prazos de `parametros_propdi.json` (mínimo regional de 40% ou 30%, saldo de 24 meses, 5% de taxa de administração e de mobilização, 48 + 12 meses de projeto, 60 dias para relatório final e auditoria, 10 dias de recurso…) e calcula AMPERE e AMPARA. O recurso obrigatório, o saldo (metodologia do PPA) e as metas e pesos do PEQuI vêm da pessoa, com fonte; o percentual da ROL está na Lei nº 9.991/2000, fora dos acervos.
- **Prazos:** se a obrigação está no índice, `consultar_obrigacoes.py --id … --marco …` aplica a regra dela (inclusive antecedências, contadas para trás). Nos demais casos, `calcular_prazo.py` dá o vencimento em dias corridos e em dias úteis (feriados nacionais; estaduais e municipais com `--feriado`). Se o documento não disser qual vale, mostre as duas datas e aponte a ambiguidade.

## Limites

- A skill responde sobre o que as normas dizem; não é parecer jurídico. Em disputa formal (contestação de PV, impugnação no SM 1.3, recurso à ANEEL), recomende validação pelo jurídico/regulatório e aponte os prazos que o próprio documento fixa.
- Não reproduza documentos inteiros: cite o necessário e mande o link.
- Se a pergunta for sobre versão histórica, explique que a skill usa só a vigente e, se útil, indique a página "Histórico" do ONS ou a pasta "Todas as versões" da ANEEL para a própria pessoa consultar.

## Manutenção dos índices

Passo a passo em `references/manutencao-indices.md`. Leia só quando a pessoa pedir para atualizar a skill ou quando `--status` mostrar "ATENÇÃO".
