# regulacao-transmissao-aneel-ons

Skill do Claude que responde perguntas sobre a regulação da transmissão de energia elétrica no Brasil, usando **somente a versão vigente** de seis acervos oficiais:

| Acervo | Fonte oficial |
|---|---|
| ANEEL — Regras dos Serviços de Transmissão (RSTE, REN 905/2020) | https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/regtransm?ref_type=heads |
| ANEEL — Procedimentos de Regulação Tarifária (Proret) | https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/proret?ref_type=heads |
| ANEEL — Procedimentos dos Programas de P&D (PROPDI) | https://leis.org/aneel/lei/resolucao-normativa/2022/1045/resolucao-normativa-n-1045-2022-estabelece-os-procedimentos-do-programa-de-pesquisa-desenvolvimento-e-inovacao-propdi-do-setor-eletrico/?termo=1045%2F2022 |
| ONS — Procedimentos de Rede vigentes | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes |
| ONS — Manual de Procedimentos da Operação (MPO) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/mpo |
| ONS — Referências (casos de referência) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/referencias |

Os repositórios da ANEEL guardam todas as versões dos PDFs, mas não dizem qual está vigente. Para isso a skill usa as páginas de vigência da ANEEL no gov.br ([RSTE](https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/regras-de-transmissao), [Proret](https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/proret)); a do Proret é a entrada do `atualizar_proret.py`. O PROPEE (eficiência energética) não faz parte dos acervos.

> **Aviso importante.** Esta skill é uma ferramenta de apoio à consulta. Ela **não substitui a leitura das normas oficiais** nem constitui parecer jurídico ou regulatório. Antes de usar uma resposta para contestar apuração, programar intervenção, responder ao ONS ou à ANEEL, confira o texto no documento oficial vigente. Este projeto não tem vínculo com a ANEEL nem com o ONS.

## O que a skill faz

Quando você faz uma pergunta regulatória ou operativa, a skill segue um fluxo fixo:

1. **Classifica a pergunta** e escolhe os documentos pelo mapa de temas (por exemplo, Parcela Variável → RSTE Módulo 4 + Submódulo 6.7 + Submódulo 8.3).
2. **Confirma a vigência**: para os Procedimentos de Rede, o script `resolver_vigente.py` escolhe a revisão já vigente de cada tipo de documento (RS, OP, PR, CR, RQ, IN…), marca as revisões programadas e superadas e avisa quando o índice tem mais de 60 dias. Para o Proret, `--proret` mostra a versão vigente de cada submódulo, o ato que a aprovou e as versões já anunciadas para data futura (ex.: Fator X a partir de 01/01/2027).
3. **Lê o texto vigente** no PDF oficial, em vez de responder de memória.
4. **Resolve conflitos pela hierarquia**: ANEEL (RSTE, Proret, PROPDI) > Procedimentos de Rede > MPO > Referências.
5. **Responde com citação verificável**: resposta direta, depois o fundamento com acervo, documento, tipo, revisão, data de vigência e item, com um trecho curto entre aspas e o link do PDF lido.
6. **Calcula quando a pergunta pede um número**: Parcela Variável (PVI, PVRO, PVC e PVA) com memória de cálculo, vencimento de prazos em dias corridos e úteis, e indicadores (padrão de frequência de outros desligamentos, disponibilidade da FT – Conversora, os indicadores dos Submódulos 9.1 a 9.7 do ONS, com item e equação) e as regras do PROPDI (mínimo regional, saldo, limites de despesas, prazos, AMPERE e AMPARA). Na PV, usa os fatores Ko e Kp do Anexo I e as regras da Seção 4.3 do Módulo 4 da RSTE (rev02, conferida no PDF), cada um com o seu item; para concessões com fatores próprios no contrato, aceita os fatores informados com a fonte.
7. **Controla obrigações e prazos**: um índice com 158 prazos da RSTE, dos quadros de prazos dos Procedimentos de Rede e do PROPDI, cada um com documento, revisão e item. Responde "até quando", monta o calendário do mês ou do ano e avisa quando a revisão de um documento muda.
8. **Confere as próprias citações** antes de responder: um script compara revisão e vigência citadas com os índices.

Ela se recusa a usar fontes fora desses seis acervos. Se a resposta depender de outro documento (contrato de concessão, resolução homologatória, nota técnica, versão histórica), ela avisa e diz qual documento seria necessário.

## Conteúdo

```
regulacao-transmissao-aneel-ons/
├── SKILL.md                         # instruções da skill (fluxo, formato, limites)
├── references/
│   ├── aneel-rste.md                # módulos da RSTE: revisão, REN, vigência e seções
│   ├── aneel-proret.md              # Proret: módulos, mudanças programadas, o que interessa à transmissão, acesso
│   ├── proret_vigentes.tsv          # Proret: versão vigente, ato, situação e links de cada submódulo
│   ├── aneel-propdi.md              # PROPDI: fonte (leis.org), como citar e como obter o texto
│   ├── propdi.md                    # PROPDI Módulos 1 a 6 resumidos item a item
│   ├── parametros_propdi.json       # PROPDI: percentuais, limites, prazos e fórmulas com o item (usado pela calculadora)
│   ├── rste-itens.md                # RSTE Módulos 1 a 6: itens, prazos e percentuais de cada seção
│   ├── obrigacoes.tsv               # obrigações e prazos: regra, marco, documento, revisão, quadro ou item
│   ├── rste-parcela-variavel.md     # Mód. 4, Seção 4.3 (PV) resumida item a item
│   ├── parametros_pv_rste.json      # Ko/Kp do Anexo I, tipos de evento, limites e isenções (usado pela calculadora)
│   ├── indicadores_sm92.json        # fórmulas do SM 9.2-IN (rev. 2020.12) com item e equação
│   ├── indicadores_modulo9.json     # fórmulas dos SM 9.1, 9.3 a 9.7 (IN), GIE e VTCD
│   ├── ons-procedimentos-de-rede.md # lista de submódulos e tipos (gerada a partir do TSV)
│   ├── pr_vigentes.tsv              # fonte única: submódulo, tipo, revisão, vigência e link
│   ├── ons-mpo.md                   # como navegar o MPO e as MOPs
│   ├── ons-referencias.md           # pacotes de referência dos SM 2.3 e 2.11
│   ├── mapa-temas.md                # tema → documentos
│   ├── calculos.md                  # como calcular PV, prazos e indicadores
│   └── manutencao-indices.md        # como atualizar cada índice
├── scripts/
│   ├── resolver_vigente.py          # revisão vigente (PR e Proret), busca por tema/título, idade dos índices
│   ├── consultar_obrigacoes.py      # obrigações por tema ou documento, data-limite e calendário
│   ├── conferir_citacoes.py         # confere revisão e vigência citadas num rascunho
│   ├── calcular_pv.py               # Parcela Variável (PVI, PVRO, PVC, PVA) com memória de cálculo
│   ├── calcular_indicador.py        # frequência, conversora, Módulo 9 do ONS, GIE, VTCD, fórmula
│   ├── calcular_prazo.py            # vencimento em dias corridos e úteis
│   ├── calcular_propdi.py           # PROPDI: mínimo regional, saldo, limites de 5%, prazos, AMPERE e AMPARA
│   ├── atualizar_proret.py          # confere ou regera o índice do Proret a partir da página da ANEEL
│   └── gerar_indice_md.py           # regera a lista do .md a partir do TSV
└── evals/                           # casos de teste da skill (não precisam ir no .zip)
tests/
├── test_indices.py                  # resolver e consistência dos índices
├── test_obrigacoes.py               # obrigações, conferidor de citações e guia da RSTE
└── test_calculos.py                 # calculadoras e novas opções do resolver
```

Os arquivos de referência contêm **apenas índices, metadados e links** para os documentos oficiais. O texto das normas não é redistribuído aqui: a skill lê os PDFs diretamente nos sites da ANEEL e do ONS.

## Como instalar

### No Claude (app ou web)

1. Baixe o arquivo `.zip` (ou `.skill`) da página de **Releases** deste repositório, ou compacte a pasta `regulacao-transmissao-aneel-ons/` em um `.zip` (a pasta `evals/` pode ficar de fora: `zip -r regulacao-transmissao-aneel-ons.zip regulacao-transmissao-aneel-ons -x '*/evals/*'`).
2. Nas configurações do Claude, abra a área de **Skills** e envie o arquivo.
3. Ative a skill. Ela entra em ação sozinha quando a pergunta tratar de transmissão, ANEEL ou ONS.

O recurso de skills precisa estar disponível no seu plano. Em contas de organização, o administrador pode precisar liberá-lo.

### No Claude Code

Copie a pasta da skill para um destes lugares:

```bash
# para todos os seus projetos
cp -r regulacao-transmissao-aneel-ons ~/.claude/skills/

# só para um projeto
cp -r regulacao-transmissao-aneel-ons /caminho/do/projeto/.claude/skills/
```

Abra uma nova sessão do Claude Code e faça a pergunta normalmente.

### Requisitos

- Acesso à internet com busca e leitura de páginas (WebFetch) habilitadas, porque a skill lê os PDFs vigentes na hora.
- Python 3 para os scripts (só biblioteca padrão).
- As páginas do ONS montam o conteúdo com JavaScript e o repositório da ANEEL costuma bloquear acesso automatizado. Quando isso acontecer, a skill pede que você anexe o PDF do módulo.

## Exemplos de perguntas

- Qual o prazo para a transmissora contestar a apuração de indisponibilidade do ONS?
- Como é calculada a Parcela Variável por Indisponibilidade de uma função de transmissão?
- Um desligamento programado que excedeu o horário previsto vira desligamento forçado para fins de PV?
- O que o Submódulo 9.2 define como TDFFLT e como ele é calculado?
- Quais são as responsabilidades da transmissora na solicitação de intervenção ao ONS?
- Qual a revisão vigente do Submódulo 8.3 e o que mudou em relação à anterior?
- Onde estão os requisitos mínimos de proteção para linhas de transmissão?
- Esta instrução de operação do MPO tem alguma MOP ativa que a altere?
- O pagamento base da FT é R$ 850.000,00 e tivemos um desligamento forçado de 6h30 em novembro. Monte a memória de cálculo da PVI.
- Recebemos a notificação em 05/01/2027 e o prazo é de 90 dias. Até quando podemos protocolar?

## Comandos por funcionalidade

Na conversa, basta perguntar: a skill escolhe e roda os scripts sozinha. Os comandos abaixo servem para rodar as mesmas funções direto no terminal, a partir da pasta da skill (`cd regulacao-transmissao-aneel-ons`). Todos usam só Python 3 e aceitam `--help`.

| Funcionalidade | Comando | Como pedir na conversa |
|---|---|---|
| Documentos de um assunto | `python3 scripts/resolver_vigente.py --tema "parcela variável"` | "Onde está a regra de PV?" |
| Revisão vigente de submódulo | `python3 scripts/resolver_vigente.py 6.7` | "Qual a revisão vigente do 6.7?" |
| Busca pelo título | `python3 scripts/resolver_vigente.py --busca proteção` | "Qual submódulo trata de proteção?" |
| Versão vigente de submódulo do Proret | `python3 scripts/resolver_vigente.py --proret 9.3` | "Qual versão do Proret rege o reajuste da RAP?" |
| Busca no Proret pelo título | `python3 scripts/resolver_vigente.py --proret --busca TUST` | "Onde o Proret trata da TUST?" |
| Idade dos índices | `python3 scripts/resolver_vigente.py --status` | "Os índices da skill estão atualizados?" |
| Obrigações e prazos por assunto | `python3 scripts/consultar_obrigacoes.py RAF` | "Quais os prazos do RAF?" |
| Data-limite de uma obrigação | `python3 scripts/consultar_obrigacoes.py --id PE-12 --marco 2027-01-04` | "O ONS liberou o link do RAF em 04/01. Até quando entregamos?" |
| Calendário de obrigações | `python3 scripts/consultar_obrigacoes.py --mes 2027-03` | "O que temos de entregar em março?" |
| Conferir citações de um texto | `python3 scripts/conferir_citacoes.py rascunho.md` | "As revisões citadas nesta carta estão vigentes?" |
| Regras de PV da RSTE (famílias, Ko/Kp, tipos, limites) | `python3 scripts/calcular_pv.py --regras LT-500kV` | "Quais os fatores Ko e Kp de uma LT 500 kV?" |
| Cálculo de PVI/PVRO/PVC | `python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 --evento "outros,390"` | "Calcule a PVI deste desligamento…" |
| Cálculo de PVA | `python3 scripts/calcular_pv.py --pva 75 --pb 600000 --mes 2026-11` | "Quanto pagamos de PVA por 75 dias de atraso?" |
| Padrão de frequência de outros desligamentos | `python3 scripts/calcular_indicador.py frequencia --rste LT-500kV --mes 2027-01 --evento 2026-03-10,outros` | "A LT já estourou o padrão de frequência?" |
| Disponibilidade da FT – Conversora | `python3 scripts/calcular_indicador.py conversora --ano 2026 --pnom 3150 --indisponibilidade "600@787.5"` | "Qual a disponibilidade anual da conversora?" |
| Indicadores do SM 9.2 | `python3 scripts/calcular_indicador.py sm92 TDFFLT --ano 2026 --elemento "C1:NDF=2,HD=8700,ext=180"` | "Calcule o TDFFLT da nossa LT" |
| Indicadores dos SM 9.1, 9.3 a 9.7 | `python3 scripts/calcular_indicador.py modulo9 RMAL --var NsccMAL=46 --var NtMAL=50` | "Qual a robustez da malha com estes números?" |
| GIE de uma interrupção | `python3 scripts/calcular_indicador.py gie --visao SIN --carga 25 --tempo 75 --data "2026-03-10 19:30" --abrangencia 30 --populacao 22` | "Como essa perturbação se classifica?" |
| Classificação de VTCD | `python3 scripts/calcular_indicador.py vtcd --evento B1:0.62@150ms` | "Esse afundamento entra em qual célula?" |
| Indicador por fórmula | `python3 scripts/calcular_indicador.py formula --expr "…" --var … --fonte "…"` | "Calcule a TEIP com esta fórmula…" |
| Vencimento de prazo | `python3 scripts/calcular_prazo.py 2027-01-05 90` | "Até quando vai o prazo de 90 dias?" |
| Lista de feriados | `python3 scripts/calcular_prazo.py --feriados 2027` | "Quais feriados entram na contagem?" |
| Regras do PROPDI | `python3 scripts/calcular_propdi.py regras` | "Quais os prazos e limites do PROPDI?" |
| Mínimo de PDI para o N/NE/CO | `python3 scripts/calcular_propdi.py regional --recurso 3000000 --sede SE --segmento transmissao` | "Quanto do PDI tem que ir para o Norte e Nordeste?" |
| Saldo de PDI em 31/12 | `python3 scripts/calcular_propdi.py saldo --saldo 6400000 --obrigacao-total 5800000 --segmento transmissao` | "Nosso saldo de PDI está acima do limite?" |
| Taxa de administração e mobilização | `python3 scripts/calcular_propdi.py despesas --contratado 1000000 --taxa-adm 40000 --mobilizacao 60000` | "A taxa da universidade passa do limite?" |
| Prazos do PROPDI | `python3 scripts/calcular_propdi.py prazos --inicio 2025-03-10 --fechamento-ods 2027-02-28 --ano 2026` | "Até quando entregamos o relatório final?" |
| AMPERE e AMPARA | `python3 scripts/calcular_propdi.py ampere --atributo "KR1:a=12,m=10,w=0.6" --atributo "KR2:a=3,m=4,w=0.4" --fonte "PEQuI …"` | "Qual o nosso AMPERE com estes KRs?" |
| Atualizar a lista de submódulos | `python3 scripts/gerar_indice_md.py` | (manutenção) |
| Conferir o índice do Proret com a página da ANEEL | `python3 scripts/atualizar_proret.py --baixar --check` | (manutenção) |
| Rodar os testes | `python3 -m unittest discover -s tests -v` (na raiz) | (manutenção) |

### 1. Documentos de um assunto (`--tema`)

Procura o assunto no mapa de temas e mostra os documentos da ANEEL, do ONS e do MPO, já com a revisão vigente de cada submódulo citado (Procedimentos de Rede e Proret).

```bash
python3 scripts/resolver_vigente.py --tema "parcela variável"
python3 scripts/resolver_vigente.py --tema recomposição
python3 scripts/resolver_vigente.py --tema "termo de liberação"
python3 scripts/resolver_vigente.py --tema "receita anual permitida"   # Proret 9.1, 9.2, 9.3 e 10.4
python3 scripts/resolver_vigente.py --tema "eficiência energética"     # PROPDI e Proret 5.6
```

### 2. Revisão vigente (`resolver_vigente.py`)

Para cada tipo de documento do submódulo (RS, OP, PR…), mostra a revisão vigente, as programadas e as superadas, com o link do PDF.

```bash
python3 scripts/resolver_vigente.py 6.7               # um submódulo
python3 scripts/resolver_vigente.py 2.11 9.2          # vários
python3 scripts/resolver_vigente.py 9                 # módulo inteiro
python3 scripts/resolver_vigente.py 1.2 --vigentes    # esconde as revisões superadas
python3 scripts/resolver_vigente.py 8.3 --data 2026-12-01   # vigência em outra data
python3 scripts/resolver_vigente.py --busca proteção  # procura no título (ignora acentos)
```

No Proret, a página da ANEEL marca a "versão vigente" de cada submódulo sem a data de início; o ato sai do nome do arquivo (ex.: `adsp20253606` = Despacho nº 3.606/2025). Versões anunciadas para data futura aparecem como programadas e passam a vigentes na data. Submódulos com sufixo "A" (2.5 A…) entram junto do número.

```bash
python3 scripts/resolver_vigente.py --proret 9.3                      # reajuste anual da RAP de transmissão
python3 scripts/resolver_vigente.py --proret 9                        # Módulo 9 inteiro (transmissão)
python3 scripts/resolver_vigente.py --proret 2.5 --data 2027-01-01    # Fator X: v5.0 vigente, v4.1 superada
python3 scripts/resolver_vigente.py --proret --busca "custo de capital"
```

### 3. Idade dos índices (`--status`)

Mostra a data de levantamento de cada índice (Procedimentos de Rede, RSTE, Proret, PROPDI, MPO e Referências), as versões programadas do Proret e avisa com "ATENÇÃO" os que passaram de 60 dias.

```bash
python3 scripts/resolver_vigente.py --status
```

### 4. Parcela Variável (`calcular_pv.py`)

Gera a memória de cálculo: premissas com fonte, fórmula, conta por evento, limites, interpretações adotadas e total do mês. Os parâmetros vêm de `references/parametros_pv_rste.json`, extraído da **Seção 4.3 do Módulo 4 da RSTE, rev02** (REN 1.137/2025, vigente desde 30/10/2025); a memória mostra a revisão usada. Detalhes em `references/calculos.md`.

**Consultar as regras**

```bash
python3 scripts/calcular_pv.py --regras              # famílias do Anexo I com Ko, Kp e padrão de frequência
python3 scripts/calcular_pv.py --regras LT-500kV     # tipos de evento com K resolvido, limites, isenções, critérios especiais
python3 scripts/calcular_pv.py --regras CONVERSORA   # tipos da PVC
```

**PVI e PVRO** (`--rste FAMÍLIA`). Exemplo: LT 500 kV, PB R$ 850.000,00, um desligamento forçado de 390 min e um programado de 480 min em novembro. Resultado: R$ 997.569,44, limitado a R$ 425.000,00 (50% do PB, item 4.5 a), com saldo de R$ 572.569,44 para os meses seguintes.

```bash
python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 \
  --ft "LT 500 kV A – B C1" --fonte-pb "AVC de novembro" \
  --evento "outros,2026-11-10T08:00,2026-11-10T14:30" \
  --evento "programado,2026-11-18T07:00,2026-11-18T15:00"
```

Tipos de evento: `programado`, `outros`, `outros_energizada` (4.2.1), `urgencia` (4.2.2), `atraso_programado` (4.2.3), `religamento_nao_atendido` (4.2.4/4.2.5), `programado_nao_utilizado` (4.2.6), `cancelamento_menos_5_dias` (6.5), `manutencao_20_a_30h` (5.3.3) e `restricao` (PVRO, Eq. 4).

```bash
# atraso de 40 min na devolução de um programado (Kp × 1,5 nos 30 primeiros, Kp × 5 depois)
python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 --evento "atraso_programado,40"

# restrição operativa de 30% da capacidade por 10 h (PVRO)
python3 scripts/calcular_pv.py --rste TR-acima345kV --pb 400000 --mes 2026-11 --evento "restricao,600,reducao=0.3"

# limites de 12 meses (item 4.5 b e d) com os dados da transmissora
python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 --evento "outros,60" \
  --soma-pb-12m 10200000 --descontos-12m 2500000 --rap-12m 120000000 --descontos-concessao-12m 9000000

# concessão com Ko/Kp próprios no contrato (item 2.1.4)
python3 scripts/calcular_pv.py --rste LT-500kV --ko 120 --kp 8 --fonte-fatores "Contrato nº …, cláusula …" \
  --pb 850000 --mes 2026-11 --evento "outros,360"
```

**PVC** (FT – Conversora, Eq. 5): `reducao=` é P/Pnom; o adicional de 0,025 por minuto entra sozinho.

```bash
python3 scripts/calcular_pv.py --rste CONVERSORA --pb 1000000 --mes 2026-11 --evento "conv_outras,400,reducao=0.5"
```

**PVA** (atraso na entrada em operação comercial, item 4.1): 25% do pro rata-dia do PB nos dias 1 a 60, 100% nos dias 61 a 90, 18 parcelas.

```bash
python3 scripts/calcular_pv.py --pva 75 --pb 600000 --mes 2026-11     # pro rata-dia = PB ÷ dias do mês
python3 scripts/calcular_pv.py --pva 75 --pb 600000 --pb-dia 20000     # valor diário informado
```

**JSON** para casos com muitos eventos:

```bash
python3 scripts/calcular_pv.py --modelo > pv.json   # preencha pagamento_base e os eventos
python3 scripts/calcular_pv.py pv.json
python3 scripts/calcular_pv.py pv.json --json
```

| Opção | Significado |
|---|---|
| `--rste FAMÍLIA` | regras da RSTE para a família do Anexo I (`--regras` lista os códigos) |
| `--evento TIPO,MINUTOS` ou `--evento TIPO,INICIO,FIM` | evento por duração ou por período (`AAAA-MM-DDTHH:MM`); a parte fora do mês é descontada |
| `,reducao=F` | fração da capacidade afetada (PVRO: ROL/ROC; PVC: P/Pnom) |
| `,grupo=G` | trechos da mesma indisponibilidade: a contagem dos 300 min continua |
| `--ko`, `--kp`, `--fonte-fatores` | fatores próprios da concessão (item 2.1.4), com a fonte |
| `--soma-pb-12m`, `--descontos-12m`, `--multiconcessao` | limites 4.5 b) e c) |
| `--rap-12m`, `--descontos-concessao-12m` | limite 4.5 d) |
| `--pva DIAS`, `--pb-dia` | PVA (item 4.1) |
| `--fator`, `--acumulo`, `--teto`, `--fonte` | modo próprio, para outra revisão ou fórmula: fatores e teto informados com a fonte (obrigatória) |

### 5. Indicadores (`calcular_indicador.py`)

**Padrão de frequência de outros desligamentos** (RSTE Mód. 4, Seção 4.3, item 2.1.3 e Anexo I): conta os outros desligamentos dos 12 meses anteriores ao mês de apuração e compara com o padrão da família. Urgência conta; intervenção energizada (4.2.1), atraso na devolução (4.2.3) e religamento não atendido (4.2.4 e 4.2.5) não contam.

```bash
python3 scripts/calcular_indicador.py frequencia --rste LT-500kV --mes 2027-01 \
  --evento 2026-03-10,outros --evento 2026-07-02,urgencia \
  --evento 2026-09-15,atraso_programado --evento "2026-11-05,outros,excluido=item 5.1"
python3 scripts/calcular_indicador.py frequencia --rste LT-500kV --mes 2027-01 --incluir-mes --evento 2027-01-10,outros
```

**FT – Conversora** (itens 3.4.1 e 3.5): DEI de cada indisponibilidade (trechos `MINUTOS@MW` reduzidos) e disponibilidade anual.

```bash
python3 scripts/calcular_indicador.py conversora --ano 2026 --pnom 3150 \
  --indisponibilidade "E1=120@3150+60@1575" --indisponibilidade "E2=600@787.5"
```

**Indicadores do Submódulo 9.2 do ONS** (IN, rev. 2020.12, vigente desde 01/01/2021): DISPF, DMDFF, FDFF, INDISPPF, INDISPFF, TDFFLT, TDFF e os de manutenção (DISP, INDISPMP, INDISPMF, TDF, TFM e TMR por tipo de equipamento e para LT). Cada `--elemento` é uma função, equipamento ou circuito; vários elementos formam a agregação.

```bash
python3 scripts/calcular_indicador.py sm92 --lista        # códigos, equações, itens e variáveis
python3 scripts/calcular_indicador.py sm92 TDFFLT --ano 2026 \
  --elemento "C1:NDF=2,HD=8700,ext=180" --elemento "C2:NDF=1,HD=8650,ext=95"
python3 scripts/calcular_indicador.py sm92 DISPLT --ano 2026 --elemento "C1:HD=8700,ext=200"
python3 scripts/calcular_indicador.py sm92 TMRTR --elemento "T1:HIR=30,NDF=2" --elemento "T2:HIR=10,NDF=2"
```

**Indicadores dos Submódulos 9.1, 9.3 a 9.7 do ONS** (IN, com as revisões vigentes do índice): confiabilidade da Rede Básica (CCAT, CCAL, DTRP, RMAL, RMCS, RRB, RRBCS, ATLS, CIPER, SM, FREQ, DREQ, ENS, COSEP), proteção (SPAC…SPAA, RPAC…RPAA, SEPAC…SEPAA, SEPERACD, SEPERACM, ERAAC…ERAFR), programações (DesvioD, DesvioM, Iapm, Icanc, Imurg, Imemr, Idtp, Isna, Ica, Ico, Iiurg, Iiemr, Ina), providências (ECPA, PCPA), supervisão e telecom (DRSCi, QRSCi, DRST, ASST, TELEASST, FPTELEASST) e qualidade de energia (DFP, Pst, Plt, K, KS95%, DTHI, DTHT, DTHTS95%). Variáveis com `--var`; nas que têm um valor por evento, hora, mês ou recurso, separe com `;`.

```bash
python3 scripts/calcular_indicador.py modulo9 --lista     # por submódulo, com equações, itens e variáveis
python3 scripts/calcular_indicador.py modulo9 RMAL --var NsccMAL=46 --var NtMAL=50
python3 scripts/calcular_indicador.py modulo9 DTRP --mes 2026-02 --var Nm=95
python3 scripts/calcular_indicador.py modulo9 CIPER --var "MWCI=150;900;40" --var "PS=1000;1500;200"
python3 scripts/calcular_indicador.py modulo9 Iapm --var "MEM=8;9;10" --var "MAM=10;10;12" --var "MCM=0;1;2"
python3 scripts/calcular_indicador.py modulo9 DRSC --mes 2026-04 --var NPRS=200 --var "TI=600;1200"
python3 scripts/calcular_indicador.py modulo9 Pst --var P0_1=2 --var P1=1.5 --var P3=1.2 --var P10=0.9 --var P50=0.5
```

**GIE** (SM 9.1, item 2.14): pontua os 5 fatores pelas Tabelas 3 ou 5 e classifica pelas Tabelas 4 ou 6.

```bash
python3 scripts/calcular_indicador.py gie --visao SIN --carga 25 --tempo 75 \
  --data "2026-03-10 19:30" --abrangencia 30 --populacao 22
python3 scripts/calcular_indicador.py gie --visao estado --carga 85 --tempo 300 \
  --data "2026-03-14 23:10" --abrangencia 20 --capital 60 --populacao 90
```

**VTCD** (SM 9.7, item 4): classifica cada evento pelo Quadro 1 e monta as Tabelas 1 e 2.

```bash
python3 scripts/calcular_indicador.py vtcd --evento B1:0.62@150ms --evento B2:1.2@2s --evento B3:0.05@40s
```

**Qualquer outro indicador** (ex.: TEIFa e TEIP, de geração): a fórmula vem do documento vigente, transcrita com o item; sem `--fonte`, o script não calcula. A fórmula abaixo é **fictícia**, só para mostrar a sintaxe:

```bash
python3 scripts/calcular_indicador.py formula --nome DISP --unidade % \
  --expr "100 * (1 - sum(HI) / HP)" --var "HI=12.5;3.25:horas indisponíveis" --var HP=8760 \
  --fonte "EXEMPLO FICTÍCIO"
```

Expressões aceitas: números, variáveis, `+ - * / **`, parênteses e `sum`, `min`, `max`, `abs`, `len`. Todos os subcomandos aceitam `--json`.

### 6. Prazos (`calcular_prazo.py`)

Calcula o vencimento em dias corridos e em dias úteis, com os feriados nacionais (inclusive Sexta-feira Santa, calculada a partir da Páscoa). Por padrão, exclui o dia do início e inclui o do vencimento.

```bash
python3 scripts/calcular_prazo.py 2027-01-05 90              # as duas contagens
python3 scripts/calcular_prazo.py 2027-01-05 10 --uteis      # só dias úteis
python3 scripts/calcular_prazo.py 2027-01-05 30 --corridos   # só dias corridos
python3 scripts/calcular_prazo.py 2027-01-05 10 --incluir-inicio
python3 scripts/calcular_prazo.py 2027-01-05 10 --uteis --feriado 2027-01-25   # feriado municipal
python3 scripts/calcular_prazo.py 2027-01-05 10 --uteis --pontos-facultativos  # Carnaval, Cinzas, Corpus Christi
python3 scripts/calcular_prazo.py 2026-12-21 --ate 2027-01-31   # dias corridos e úteis entre datas
python3 scripts/calcular_prazo.py --feriados 2027            # feriados do ano
```

A regra de contagem (úteis ou corridos, marco inicial, prorrogação) vem do documento que fixa o prazo. Quando ele não define, a skill mostra as duas datas e aponta a ambiguidade.

### 6a. Obrigações e calendário (`consultar_obrigacoes.py`)

Consulta `references/obrigacoes.tsv`. Cada item traz o prazo, o marco, o responsável, o fundamento e o link.

```bash
python3 scripts/consultar_obrigacoes.py --temas                       # temas do índice
python3 scripts/consultar_obrigacoes.py --tema "termo de liberação"   # tudo de um tema
python3 scripts/consultar_obrigacoes.py --doc "SM 4.2"                # tudo de um documento
python3 scripts/consultar_obrigacoes.py contingência                  # por palavra
python3 scripts/consultar_obrigacoes.py --id TL-08 --marco 2027-03-15 # antecedência: conta para trás
python3 scripts/consultar_obrigacoes.py --id PE-12 --marco 2027-01-04 --feriado 2027-01-20
python3 scripts/consultar_obrigacoes.py --mes 2027-03                 # datas fixas e mensais do mês
python3 scripts/consultar_obrigacoes.py --ano 2027                    # calendário anual
python3 scripts/consultar_obrigacoes.py --proximos 45                 # a partir de hoje
```

`--todos` inclui os prazos do ONS e dos usuários. O índice **não é exaustivo**: contrato de concessão, atos de outorga e resoluções fora dos acervos criam outras obrigações.

### 6b. PROPDI (`calcular_propdi.py`)

Aplica as regras do PROPDI (rev. 1, REN 1.074/2023, vigente desde 01/10/2023), cada uma com módulo, seção e item, e gera memória de cálculo. O recurso obrigatório, o saldo e as metas e pesos do PEQuI vêm de quem pergunta; AMPERE e AMPARA recusam calcular sem `--fonte`.

```bash
python3 scripts/calcular_propdi.py regras                                  # tudo, com o item
python3 scripts/calcular_propdi.py regional --recurso 3000000 --sede SE --segmento transmissao   # 30% → R$ 900.000 (Mód. 2, item 21 b)
python3 scripts/calcular_propdi.py saldo --saldo 6400000 --obrigacao-total 5800000 --segmento transmissao   # limite de 24 meses (Mód. 5, item 150)
python3 scripts/calcular_propdi.py despesas --contratado 1000000 --taxa-adm 40000 --mobilizacao 60000   # até 5% cada (Mód. 5, item 32)
python3 scripts/calcular_propdi.py prazos --inicio 2025-03-10 --fechamento-ods 2027-02-28 --publicacao-dou 2027-06-01 --ano 2026
python3 scripts/calcular_propdi.py ampere --atributo "KR1:a=12,m=10,w=0.6" --atributo "KR2:a=3,m=4,w=0.4" --fonte "PEQuI 2023-2028"
python3 scripts/calcular_propdi.py ampara --atributos "patentes:b,custo:c" --pesos 0.7,0.3 --empresa "A:4,50" --empresa "B:2,30" --fonte "PEQuI 2023-2028"
```

### 6c. Conferência de citações (`conferir_citacoes.py`)

Lê um texto e compara a revisão e a vigência de cada citação com os índices. Sai com código 1 se houver erro. Não confere o número do item nem a transcrição.

```bash
python3 scripts/conferir_citacoes.py rascunho.md
python3 scripts/conferir_citacoes.py - < rascunho.md
python3 scripts/conferir_citacoes.py rascunho.md --data 2026-07-01    # vigência em outra data
```

### 7. Manutenção

```bash
python3 scripts/gerar_indice_md.py           # regera a lista de ons-procedimentos-de-rede.md a partir do TSV
python3 scripts/gerar_indice_md.py --check   # só confere se o .md está em dia
python3 scripts/atualizar_proret.py --baixar --check     # confere proret_vigentes.tsv com a página da ANEEL
python3 scripts/atualizar_proret.py --baixar             # regrava o TSV (confira o git diff)
python3 scripts/atualizar_proret.py pagina.html          # a partir da página salva no navegador
```

## Limites

- **Só a versão vigente.** A skill não responde sobre regras históricas. Para isso, consulte a página "Histórico" do ONS ou a pasta "Todas as versões" da ANEEL.
- **Índices com data.** Os índices são um retrato de **20/12/2026** (Proret e PROPDI: **21/12/2026**). Depois de 60 dias, o script avisa e a skill volta às páginas oficiais para conferir a vigência antes de citar. Documentos do MPO são sempre conferidos na hora.
- **Só os seis acervos.** Contratos de concessão, resoluções homologatórias, notas técnicas e outras resoluções ficam fora (os atos que a página de um acervo lista junto do documento, como o despacho do WACC no Proret, contam como parte dele). Valores como a RAP de uma concessão não estão nos acervos: o Proret traz a metodologia, não o valor.
- **PROPDI resumido; PROPEE fora.** Os Módulos 1 a 6 do PROPDI estão resumidos item a item (lidos nos anexos da REN 1.045/2022, com o Módulo 4 consolidado); a numeração foi reconstruída da numeração automática dos arquivos. O Módulo 7 (Período de Transição) e o texto literal ficam na compilação do leis.org, a fonte oficial adotada (o site bloqueia acesso automatizado da nuvem). O PROPEE não faz parte dos acervos: a skill diz que a pergunta está fora do escopo.
- **Não lê o que não consegue abrir.** Os PDFs da RSTE e do Proret ficam no repositório oficial da ANEEL (`git.aneel.gov.br`), que costuma bloquear acesso automatizado. Se não conseguir abrir, a skill não cita o item e pede o arquivo.
- **Ambiguidades.** Quando o texto é ambíguo (por exemplo, "90 dias" sem dizer se úteis ou corridos), a skill aponta a dúvida em vez de presumir.
- **Não é parecer jurídico.** Em disputa formal (contestação de PV, impugnação, recurso à ANEEL), valide com o jurídico ou o regulatório da sua empresa.

## Como atualizar os índices

1. Abra a página de Procedimentos de Rede vigentes num navegador, expanda módulos e submódulos e registre, para cada documento: submódulo, tipo, revisão, vigência e link do botão "Baixar".
2. Atualize `references/pr_vigentes.tsv`, que é a única fonte de revisão, vigência e link, e a data na primeira linha dele (`# instantaneo: AAAA-MM-DD`). Se abrir o TSV numa planilha, preserve essa linha.
3. Rode `python3 regulacao-transmissao-aneel-ons/scripts/gerar_indice_md.py` para regerar a lista de `ons-procedimentos-de-rede.md`. Se surgir um módulo novo, acrescente o nome dele em `MODULOS` no script.
4. Proret: rode `python3 regulacao-transmissao-aneel-ons/scripts/atualizar_proret.py --baixar --check`; se acusar diferença, rode sem `--check`, confira o diff de `proret_vigentes.tsv` e atualize em `aneel-proret.md` o cabeçalho, a lista de módulos e as mudanças programadas. PROPDI: reabra a página do leis.org indicada em `aneel-propdi.md` e confira se há alteração posterior.
5. Obrigações: rode `python3 regulacao-transmissao-aneel-ons/scripts/resolver_vigente.py --status`. Ele lista os documentos de `obrigacoes.tsv` que mudaram de revisão; releia os quadros de prazos deles. O passo a passo de cada índice está em `references/manutencao-indices.md`.
6. Atualize os outros arquivos de referência que mudaram e a linha "Instantâneo levantado em" no topo de cada um.
7. Rode os testes (abaixo) e registre a mudança no `CHANGELOG.md`.

## Testes

**Testes automáticos** (só Python, sem rede), a partir da raiz do repositório:

```bash
python3 -m unittest discover -s tests -v
```

São 164 testes. Conferem:
- o `resolver_vigente.py`: revisão vigente, programada e superada; busca; `--tema`, `--status` e `--vigentes`; datas inválidas; aviso de índice velho; `--proret` (Módulo 9, Fator X antes e depois de 01/01/2027, sufixo "A", busca, data anterior ao instantâneo) e o tema que resolve submódulos do Proret;
- o `atualizar_proret.py` sobre uma página de exemplo: versão vigente, ato pelo nome do arquivo, versão programada, outros atos, cancelado e revogado;
- as calculadoras, com resultados conferidos à mão: fatores do Anexo I da RSTE, tipos especiais (urgência, atraso, devolução antecipada), PVC com adicional, PVA, limites do item 4.5 com saldo deslocado, fatores próprios com fonte, faixas por evento e acumuladas no mês, evento na virada do mês, eventos excluídos, recusa sem fonte, padrão de frequência (janela, tipos que contam e não contam), DEI e disponibilidade da conversora, indicadores do SM 9.2 (ponderações por potência e extensão, ano bissexto), indicadores dos SM 9.1 e 9.3 a 9.7 (um ou mais por submódulo, faixas do CIPER e do SM, patamar do SEPERACM, minutos e dias do mês, dados incoerentes recusados), GIE (visões SIN e Estado, limites das faixas, feriado, capital), classificação de VTCD, avaliação segura de fórmulas, dias úteis com feriados e Páscoa;
- o `calcular_propdi.py`: mínimo regional (Sudeste, Nordeste, isenção que não alcança transmissora), saldo de 24 e 36 meses e janela mensal, limites de 5%, prazos e calendário de monitoramento, AMPERE e AMPARA (TOPSIS conferido à mão), recusa sem fonte;
- o índice de obrigações: campos, regra de prazo coerente com o texto, revisões vigentes na data da conferência, datas contadas à mão (dias úteis para frente e para trás, horas, meses com tolerância, prorrogação, feriado local) e calendário;
- o conferidor de citações: revisão, vigência e versão certas e erradas, documento inexistente, versão programada;
- o `--help` de todos os scripts e subcomandos (um `%` sem escape na ajuda quebra o script no Python 3.15);
- as fontes oficiais: os seis acervos e as fontes da ANEEL (repositório para RSTE e Proret, leis.org para o PROPDI) iguais no `SKILL.md`, no README e nos arquivos de referência, sem o PROPEE;
- o formato da resposta: o intervalo de frases da resposta direta no `SKILL.md` é o mesmo dos critérios dos evals;
- a consistência dos índices: campos do TSV, lista do `.md` em dia com o TSV, ato do Proret igual ao do nome do arquivo e uma versão vigente por submódulo, submódulos citados no mapa de temas, exemplo do `SKILL.md`.

**Evals da skill** (`regulacao-transmissao-aneel-ons/evals/`): 27 perguntas reais, uma pasta por caso, com o resultado esperado (`case.yaml`) e critérios verificáveis (`graders/`). Cobrem as perguntas de exemplo acima e casos de borda: troca de revisão do glossário (SM 1.2), sigla RAP com dois sentidos, valor de RAP fora dos acervos, regra histórica, cálculo de PVI com dados completos, PVA, padrão de frequência, TDFFLT, GIE, SEPERACM do ERAC, vencimento de prazo, versão do Proret para o reajuste da RAP e percentual e prazo do PROPDI (o percentual está na lei, não no PROPDI), mínimo regional e saldo de PDI de uma transmissora, pergunta sobre o PROPEE, que está fora dos acervos, calendário de obrigações do mês, prazo do RAF, receita com pendências (TLP) e periodicidade de manutenção com tolerância. Os critérios checam o processo e a citação (documento, tipo, revisão vigente, trecho literal, separação entre texto e interpretação) e, nos casos de PV, os itens e valores conferidos na Seção 4.3 do Módulo 4 (rev02).

Com o Claude Code, rode a partir da pasta da skill:

```bash
cd regulacao-transmissao-aneel-ons
claude plugin eval . --allow-tools Bash,WebFetch
```

São execuções reais do modelo (cobradas) e precisam de acesso a `ons.org.br`. Alguns casos dependem da data: `glossario-transicao-revisao` e `revisao-vigente-8-3` supõem o índice de 20/12/2026 e `proret-reajuste-rap-vigente` o do Proret de 21/12/2026; atualize-os junto com o índice.

Contribuições são bem-vindas por issue ou pull request, sempre com o link do documento oficial que justifica a mudança.

## Como publicar uma versão

O release é publicado automaticamente pela GitHub Action `.github/workflows/release.yml` quando uma tag `v*` chega ao GitHub.

1. Registre a versão no `CHANGELOG.md`, com o título no formato `## [1.2.0] - AAAA-MM-DD`, e mescle no `main`.
2. Crie e envie a tag a partir do `main`:

   ```bash
   git fetch origin main
   git tag v1.2.0 origin/main
   git push origin v1.2.0
   ```

   Pelo site também funciona: em **Releases**, **Draft a new release**, digite a tag nova com destino `main` e publique; a Action anexa o `.zip` e as notas.
3. A Action confere que a tag está no `main` e no `CHANGELOG.md`, roda os testes, gera `regulacao-transmissao-aneel-ons.zip` (sem `evals/`) e publica o release com a seção da versão no CHANGELOG. Uma tag com hífen (ex.: `v1.2.0-rc1`) sai como pré-lançamento.

Se algum passo falhar, o release não é publicado: veja o erro na aba **Actions**, corrija, apague a tag (`git push origin :v1.2.0`) e crie de novo.

## Licença

O código e os textos próprios deste repositório estão sob a licença MIT (veja `LICENSE`). A licença **não** se aplica às normas e documentos da ANEEL e do ONS, que pertencem aos seus titulares e devem ser consultados nas fontes oficiais.
