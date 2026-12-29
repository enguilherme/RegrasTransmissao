# Cálculos: Parcela Variável, prazos, indicadores e PROPDI

Leia este arquivo quando a pergunta pedir um número: valor de PVI, PVRO, PVC ou PVA, data de vencimento de um prazo ou valor de um indicador. A conta é a parte fácil; o que dá errado é usar fator, faixa, limite ou regra de contagem que não está no documento vigente.

## Parcela Variável (PVI, PVRO, PVC e PVA) — `scripts/calcular_pv.py`

A calculadora tem dois modos:

- **Modo RSTE** (`--rste FAMÍLIA`): usa `parametros_pv_rste.json`, extraído da **Seção 4.3 do Módulo 4, revisão 2** (REN 1.137/2025, vigente desde 30/10/2025) e conferido no PDF. Traz os fatores Ko e Kp do Anexo I, os tipos de evento da Seção 4.3 com seus itens, o adicional de 0,025 da PVC, os limites do item 4.5 e a PVA do item 4.1. Resumo das regras, com os itens, em `rste-parcela-variavel.md`.
- **Modo próprio** (`--fator` ou `"parametros": {"fonte": …, "fatores": …}`): para concessão licitada com Ko e Kp próprios no edital ou no contrato (item 2.1.4) quando a estrutura dos tipos também for outra, ou para uma revisão do Módulo 4 posterior à 2. Cada parâmetro precisa de fonte; o script recusa calcular sem ela.

### 1. Confira a revisão

Antes do modo RSTE, confira em `aneel-rste.md` (ou na página da ANEEL, se o índice tiver mais de 60 dias — `resolver_vigente.py --status`) se o Módulo 4 ainda está na **rev02**. Se houver revisão nova, leia a Seção 4.3 nova e use o modo próprio até atualizar o JSON. A memória de cálculo sempre imprime a revisão dos parâmetros usados.

### 2. Identifique a família e os tipos de evento

```
python3 scripts/calcular_pv.py --regras              # famílias do Anexo I (código, Ko, Kp, padrão de frequência)
python3 scripts/calcular_pv.py --regras LT-500kV     # tipos de evento com os K já resolvidos, limites, isenções
```

Tipos de evento da PVI/PVRO (o código vai em `--evento TIPO,…`):

| Tipo | Quando | K | Item |
|---|---|---|---|
| `programado` | Desligamento programado | Kp | 4.2 |
| `outros` | Outros desligamentos | Ko até 300 min, depois Kp | 4.2 |
| `outros_energizada` | Intervenção programada em instalação energizada que desliga a FT | Kp | 4.2.1 |
| `urgencia` | Intervenção de urgência (pedido com menos de 24 h, ou 24–48 h sem o ONS conseguir programar) | 50 até 300 min, depois Kp | 4.2.2 |
| `atraso_programado` | Atraso na devolução do programado, por responsabilidade da transmissora | 1,5 × Kp nos 30 primeiros min, depois 5 × Kp | 4.2.3 |
| `religamento_nao_atendido` | FT apta não religada após pedido do ONS | como `outros` | 4.2.4 e 4.2.5 |
| `programado_nao_utilizado` | Parte não usada do período programado (devolução antecipada) | 20% de Kp | 4.2.6 |
| `cancelamento_menos_5_dias` | Cancelamento com menos de 5 dias de desligamento aprovado | 20% de Kp sobre o período programado | 6.5 |
| `manutencao_20_a_30h` | Manutenção preventiva cadastrada, período acima de 20 h e até 30 h | 1 | 5.3.3 |
| `restricao` | Restrição operativa (PVRO, Eq. 4) — use `reducao=` com a fração da capacidade restrita | 1 | 4.3 |

Para FT – Conversora (`--rste CONVERSORA`, PVC, Eq. 5): `conv_programada` (5), `conv_programada_excedente` (7,5), `conv_urgencia` (25 até 300 min, depois 5), `conv_outras` (75 até 300 min, depois 5), `conv_outras_durante_programada` (5), `conv_ppm_excedente` (1), `conv_cancelamento_menos_5_dias` (20% do período programado, item 6.9). Use `reducao=` com P/Pnom; o adicional de 0,025 por minuto entra sozinho.

Quatro tipos dependem de interpretação (o item não diz o fator ou só fixa parte dele): `urgencia` após 300 min, `programado_nao_utilizado`, `cancelamento_menos_5_dias` e `conv_cancelamento_menos_5_dias`. A memória de cálculo lista as interpretações adotadas; repita-as na resposta como "Interpretação:".

### 3. Junte os dados do caso

Pergunte o que faltar; não invente:

- **Pagamento base (PB)** mensal da FT, do mês de início do evento (item 4.2). Não está nos acervos (vem do AVC do ONS, do contrato ou da transmissora): peça e registre a fonte.
- **Família da FT** no Anexo I (tipo de equipamento, tensão e, para LT, extensão). Se a concessão tiver Ko/Kp próprios no contrato (item 2.1.4), use `--ko`/`--kp` com `--fonte-fatores`.
- **Eventos**: início e fim (ou minutos), tipo e, para restrição ou conversora, a fração da capacidade afetada. Trechos da mesma indisponibilidade em linhas diferentes recebem o mesmo `grupo=` para a contagem dos 300 minutos continuar.
- **Isenções** (itens 5.1 a 5.20) e critérios especiais (itens 3.6, 3.7 e 6.1 a 6.7; os itens 6.1 a 6.7 não valem para a FT – Conversora, que segue 6.9 e 6.10): marque o evento como excluído e cite o item (`"excluido": true, "motivo_exclusao": "item 5.1 — solicitado pelo ONS"`). A classificação de cada evento é interpretação.
- **Limites de 12 meses** (item 4.5 b, c, d), se a pessoa tiver os dados: soma dos PB da FT e PV já descontada nos 12 meses; RAP da concessão e PVI+PVRO já descontadas. Sem eles, o script aplica só o limite a) (50% do PB no mês, com saldo deslocado) e avisa.

### 4. Rode

```
python3 scripts/calcular_pv.py --rste LT-500kV --pb 850000 --mes 2026-11 \
    --evento "outros,2026-11-10T08:00,2026-11-10T14:30" \
    --evento "programado,2026-11-18T07:00,2026-11-18T15:00"

python3 scripts/calcular_pv.py --modelo > /tmp/pv.json    # JSON para casos maiores; preencha e rode:
python3 scripts/calcular_pv.py /tmp/pv.json [--json]
```

Opções de evento: `TIPO,MINUTOS` ou `TIPO,INICIO,FIM` (AAAA-MM-DDTHH:MM), seguidos de `reducao=F`, `grupo=G` ou `id=X`. Evento que atravessa a virada do mês entra só com a parte dentro do mês, e o script avisa. Limites de 12 meses: `--soma-pb-12m`, `--descontos-12m`, `--multiconcessao`, `--rap-12m`, `--descontos-concessao-12m`.

**PVA** (atraso na entrada em operação comercial, item 4.1):

```
python3 scripts/calcular_pv.py --pva 75 --pb 850000 --mes 2026-11    # pro rata-dia = PB ÷ dias do mês
python3 scripts/calcular_pv.py --pva 75 --pb 850000 --pb-dia 28000   # se o valor diário já for conhecido
```

Dias 1 a 60 a 25% do valor diário, dias 61 a 90 a 100%, limite de 90 dias, desconto em 18 parcelas. O divisor do "pro rata-dia" não está definido no item: é interpretação; diga isso.

**Modo próprio** (fatores do contrato ou de outra revisão): `--fator "outros=K1@N,K2" --fator "programado=K" [--acumulo outros=mes] [--teto FRAÇÃO] --fonte "documento, revisão, item"`; no JSON, `"parametros": {"fonte": …, "fatores": {"tipo": {"faixas": [{"ate_min": N, "k": K1}, {"k": K2}], "acumulo": "evento", "fonte": "item"}}, "teto": {"fracao_pb": F}}`. As faixas são crescentes e a última não tem `ate_min`; `acumulo: "mes"` consome as faixas na soma do mês, em ordem cronológica.

### 5. Responda

Use o formato normal da skill e coloque a memória de cálculo (premissas com fonte, fórmula, eventos, resultado, interpretações, avisos) depois do **Fundamento**. Na seção **Atenção**, diga quais premissas vieram da pessoa, quais classificações são interpretação e se os limites de 12 meses ficaram sem conferir. A apuração oficial é do ONS (SM 6.7 e SM 8.3); a conta da skill serve para conferir ou estimar.

## Prazos — `scripts/calcular_prazo.py`

Use quando um documento fixa um prazo em dias e a pessoa quer a data de vencimento, ou quer saber se um prazo já passou.

```
python3 scripts/calcular_prazo.py 2026-12-21 90              # vencimento em dias corridos e em dias úteis
python3 scripts/calcular_prazo.py 2026-12-21 5 --uteis       # só dias úteis
python3 scripts/calcular_prazo.py 2026-12-21 --ate 2027-01-31   # dias corridos e úteis entre duas datas
python3 scripts/calcular_prazo.py --feriados 2027            # feriados nacionais do ano
```

- Por padrão exclui o dia do início e inclui o do vencimento; `--incluir-inicio` muda isso.
- Não úteis: sábados, domingos e feriados nacionais. `--pontos-facultativos` acrescenta Carnaval, Quarta-feira de Cinzas e Corpus Christi; `--feriado AAAA-MM-DD` acrescenta feriado estadual ou municipal (pergunte o local da instalação ou do órgão, se importar).
- Se o documento não disser se os dias são úteis ou corridos, mostre as duas datas e aponte a ambiguidade.
- O marco inicial (ciência, publicação, fim do mês de apuração…) vem do documento. Se ele não for claro, diga qual data você adotou como premissa.

## Indicadores — `scripts/calcular_indicador.py`

Quatro subcomandos, todos com memória de cálculo (premissas com fonte, conta, resultado) e `--json`.

### Padrão de frequência de outros desligamentos (RSTE)

Item 2.1.3 e Anexo I da Seção 4.3 do Módulo 4: quando o número de outros desligamentos de uma FT, nos 12 meses anteriores ao mês de apuração, **ultrapassa** o padrão da família, o ONS informa a ANEEL para fiscalização. O padrão não gera desconto por si só.

```
python3 scripts/calcular_indicador.py frequencia --rste LT-500kV --mes 2027-01 \
    --evento 2026-03-10,outros --evento 2026-07-02,urgencia --evento 2026-09-15,atraso_programado
```

- Tipos de evento iguais aos da calculadora de PV. Contam: `outros` e `urgencia`. Não contam: `outros_energizada` (4.2.1), `atraso_programado` (4.2.3), `religamento_nao_atendido` (4.2.4 e 4.2.5). Desligamento programado, restrição e demais tipos não são outros desligamentos.
- Evento isento de PVI (item 5) pode ser marcado com `,excluido=item 5.x — motivo`; a memória registra que tirá-lo da contagem é interpretação.
- Janela: os 12 meses civis anteriores ao mês de apuração; `--incluir-mes` usa a janela móvel que termina no próprio mês. A escolha é interpretação e aparece na memória.
- Famílias sem padrão no Anexo I (Módulo Geral, cabo isolado): o script informa que não há padrão. Padrão próprio da concessão: `--padrao N --fonte "contrato…"`.

### FT – Conversora: DEI e disponibilidade anual (RSTE)

DEI (item 3.4.1, Eq. 1) = Σ dj × Pj ÷ Pnom; DISPa (item 3.5, Eq. 2) = 100 × [1 − Σ DEI ÷ (24 × 60 × D)], D = dias do ano.

```
python3 scripts/calcular_indicador.py conversora --ano 2026 --pnom 3150 \
    --indisponibilidade "E1=120@3150+60@1575" --indisponibilidade "E2=600@787.5"
```

Cada `--indisponibilidade` lista os trechos `MINUTOS@MW` (capacidade reduzida no trecho). Indisponibilidades simultâneas: informe só a redução incremental de cada uma (item 3.4.2). Sem `--ano`, calcula só as DEI.

### Indicadores do Submódulo 9.2 do ONS — `sm92`

As fórmulas do **Submódulo 9.2, tipo IN, rev. 2020.12** (vigente desde 01/01/2021) estão em `indicadores_sm92.json`, conferidas no PDF, com item e número da equação. São 49 indicadores:

- **Operação (funções transmissão e geração, sem expurgos — item 1.1.1):** DISPF (Eq. 1), DMDFF (2), FDFF (3), INDISPPF (4), INDISPFF (5), TDFFLT (6), TDFF (7).
- **Manutenção (equipamentos e LT):** DISP de GT/GH/CS/CE (12, ponderado pela potência), DISPTR/DISPRT (13), DISPLT (14, ponderado pela extensão), INDISPMP (15 a 17), INDISPMF (18 a 20), TDF (21), TDFLT (22), TFM (23), TFMLT (24), TMR (25), por tipo de equipamento.

```
python3 scripts/calcular_indicador.py sm92 --lista                   # códigos, equações, itens e variáveis
python3 scripts/calcular_indicador.py sm92 TDFFLT --ano 2026 \
    --elemento "C1:NDF=2,HD=8700,ext=180" --elemento "C2:NDF=1,HD=8650,ext=95"
python3 scripts/calcular_indicador.py sm92 DISPLT --ano 2026 --elemento "C1:HD=8700,ext=200"
```

- Cada `--elemento` é uma função, um equipamento ou um circuito, com as variáveis da fórmula (`--lista` mostra quais). Vários elementos formam a agregação (somas no numerador e no denominador, como nas equações).
- O significado de cada símbolo muda entre indicadores: no TDFFLT, `HD` são horas **de serviço**; no TDFLT e no DISPLT, horas **disponíveis**. A memória de cálculo mostra a definição usada.
- `--ano` escolhe 8.760 ou 8.784 h (item 2.1.2.2) e, se `HP` faltar, adota o ano inteiro — para equipamento que entrou em operação no período, informe `HP` desde a entrada (item 2.1.2.3).
- Nas Eq. 21 a 24 o documento diz "8.748 para anos bissextos"; o script usa 8.784, como o item 2.1.2.2, e registra isso como interpretação.
- As faixas normal, alerta e insatisfatória (item 3.15) não estão no documento: o ONS as fixa provisoriamente.
- Antes de usar, `resolver_vigente.py --status` confere se o 9.2-IN do índice ainda é a rev. 2020.12.

### Indicadores dos Submódulos 9.1, 9.3 a 9.7 do ONS — `modulo9`

As fórmulas estão em `indicadores_modulo9.json`, conferidas nos PDFs, com item e número da equação, por submódulo:

| Submódulo (IN) | Revisão (vigência) | Indicadores |
|---|---|---|
| 9.1 Confiabilidade da Rede Básica | 2026.04 (01/05/2026) | CCAT (Eq. 1), CCAL (2), DTRP (3), RMAL (4), RMCS (5), RRB (6), RRBCS (7), ATLS (8), CIPER (9, com faixas da Tabela 1), SM (10, faixas da Tabela 2), FREQ (11), DREQ (12), ENS (13), COSEP (15); GIE (14) no subcomando `gie` |
| 9.3 Sistemas de proteção | 2020.12 (01/01/2021) | SPAC, SPAI, SPRA, SPAA (1 a 4); RPAC, RPAI, RPRA, RPAA (5 a 8); SEPAC, SEPAI, SEPRA, SEPAA (9 a 12); SEPERACD (13), SEPERACM (14, com patamar do item 4.6.6.1); ERAAC, ERAAI, ERARA, ERARS, ERARI, ERAFR (15 a 20) |
| 9.4 Programações | 2020.12 (01/01/2021) | DesvioD (1), DesvioM (2), Iapm (3), Icanc (4), Imurg (5), Imemr (6), Idtp (7), Isna (8), Ica (9), Ico (10), Iiurg (11), Iiemr (12), Ina (13) |
| 9.5 Providências | 2021.06 (02/07/2021) | ECPA (1), PCPA (2) |
| 9.6 Supervisão, controle e telecom | 2026.04 (01/05/2026) | DRSCi (1 e 2), QRSCi (3 e 4), DRST (5), ASST (6), TELEASST (7), FPTELEASST (8) |
| 9.7 Qualidade de energia | 2026.04 (01/05/2026) | DFP (1), Pst (3), Plt (4), K (5), KS95% (5.2.2.2), DTHI (6), DTHT (7), DTHTS95% (5.3.2.4); VTCD no subcomando `vtcd` |

```
python3 scripts/calcular_indicador.py modulo9 --lista
python3 scripts/calcular_indicador.py modulo9 RMAL --var NsccMAL=46 --var NtMAL=50
python3 scripts/calcular_indicador.py modulo9 DTRP --mes 2026-02 --var Nm=95
python3 scripts/calcular_indicador.py modulo9 CIPER --var "MWCI=150;900" --var "PS=1000;1500"
python3 scripts/calcular_indicador.py modulo9 SEPERACM --mes 2026-04 --estagio 4 --var "SEPERACD=1;1;…;0.5"
python3 scripts/calcular_indicador.py modulo9 DRSC --mes 2026-04 --var NPRS=200 --var "TI=600;1200"
```

- Cada `--var NOME=valor` é uma variável da fórmula; nas que valem por evento, hora, mês ou recurso, use `;` entre os valores (`--lista` mostra as variáveis). As contas com listas são feitas posição a posição.
- `--mes` preenche os minutos do mês (DTRP, DRSCi, QRSCi) e os dias do mês (SEPERACM) quando não informados; no DFP, `X` (minutos com distúrbio) vale 0 se omitido.
- O script recusa dados incoerentes (ex.: mais perturbações sem corte que o total, DesvioD sem 24 horas, Plt sem 12 valores de Pst, SEPERACM sem um valor por dia do mês).
- Os critérios de apuração do documento (violações com menos de 10 minutos, distúrbios, banda morta, expurgos do Submódulo 2.12) entram antes, nos dados; a memória de cálculo os lista.
- PstD95%, PltS95%, KS95% e DTHTS95% partem de valores diários do medidor (percentil de 95%); o script só toma o maior dos 7 dias.
- Códigos do 9.2 também funcionam em `modulo9`, com `--elemento`, como no `sm92`.

### GIE — `gie` (SM 9.1, item 2.14)

Soma as pontuações dos 5 fatores pelas Tabelas 3 (visão SIN) ou 5 (visão Estado) e classifica pelas Tabelas 4 ou 6:

```
python3 scripts/calcular_indicador.py gie --visao SIN --carga 25 --tempo 75 \
    --data "2026-03-10 19:30" --abrangencia 30 --populacao 22
```

- Percentuais da macro-região (SIN) ou do estado; `--tempo` é o tempo médio de interrupção em minutos; `--data` é o início, que define dia útil, sábado ou domingo (`--feriado` para feriado) e a faixa do horário.
- Com `--capital` ou `--polo`, pontua-se o maior entre a área atingida e o critério de capital/polo (2.14.3.4). `--duas-macro` dá 2,00 quando a abrangência passa de 70% das duas macro-regiões.
- Interpretações registradas na memória: limite superior de cada faixa entra nela; horários como [início, fim); na Tabela 3, "até 50% da capital" lido como < 50%.
- Interrupção em duas macro-regiões: rode para as duas e adote a classificação mais severa (2.14.3.2 b).

### VTCD — `vtcd` (SM 9.7, item 4)

Classifica cada evento (amplitude em pu, duração em ms, s ou min) pelo Quadro 1 e conta nas Tabelas 1 (afundamentos e interrupções) e 2 (elevações):

```
python3 scripts/calcular_indicador.py vtcd --evento B1:0.62@150ms --evento B2:1.2@2s --evento B3:0.05@40s
```

- Informe eventos já agregados por fases e no tempo (6.1.18 a 6.1.22). Eventos acima de 1 minuto, entre 0,9 e 1,1 pu ou com afundamento/elevação menor que 1 ciclo não são VTCD.

### Outros indicadores — `formula`

Para indicador sem fórmula embutida (TEIFa, TEIP, TEIFOPER e TEIPOPER do SM 9.2, uma revisão nova de submódulo ainda não conferida, ou outro documento):

1. Rode `python3 scripts/resolver_vigente.py <submódulo>` e abra o documento vigente (no ONS, o tipo IN traz as fórmulas).
2. Transcreva a fórmula do item, com a definição de cada variável e a unidade.
3. Junte os valores com a pessoa (ou do documento do ONS que os publica) e registre a origem.
4. Rode:

```
python3 scripts/calcular_indicador.py formula --nome TEIP --expr "sum(PHDP) / sum(PHP)" \
    --var "PHDP=…" --var "PHP=…" --fonte "ONS, Submódulo 9.2, IN, rev. 2020.12, item 2.9.2.1 (Eq. 9)"
```

- Expressões aceitas: números, variáveis, `+ - * / **`, parênteses e `sum`, `min`, `max`, `abs`, `len`. Variável com vários valores: `--var "HI=12.5;3.25"` e use `sum(HI)`.
- O script recusa calcular sem `--fonte` ou com fonte de modelo não preenchida.
- Se o indicador depender de regra que a expressão não representa (ex.: escolha de eventos por critério), aplique o critério antes, mostre quais eventos entraram e por quê, e use o script só para a conta.

## PROPDI — `scripts/calcular_propdi.py`

Regras do PROPDI (rev. 1, REN nº 1.074/2023, vigente desde 01/10/2023) em `parametros_propdi.json`, cada uma com módulo, seção e item; resumo em `propdi.md`. `calcular_propdi.py regras` lista tudo.

| Pergunta | Comando | Regra |
|---|---|---|
| Quanto, no mínimo, vai para instituições do N/NE/CO? | `regional --recurso 2000000 --sede SE --segmento transmissao [--aplicado-nnc 450000]` | Mód. 2, item 21: 40% (sede N/NE/CO) ou 30% (S/SE); isenção só para distribuição e geração < 1.000 GWh/ano |
| O saldo a aplicar em 31/12 está no limite? | `saldo --saldo 9000000 --obrigacao-total 7200000 --segmento transmissao` (ou `--ano 2026 --mensal AAAA-MM=valor` …) | Mód. 5, itens 150 e 151: obrigação dos 24 meses anteriores (36 para distribuição e geração < 1.000 GWh/ano) |
| Taxa de administração e mobilização da executora | `despesas --contratado 1000000 --taxa-adm 40000 --mobilizacao 60000` | Mód. 5, item 32: até 5% do valor contratado, cada |
| Prazos | `prazos --inicio … --fechamento-ods … --avaliacao … --publicacao-dou … --fim-pequi … --evento … --ano …` | Mód. 4, itens 14, 18, 20 e 27; Mód. 5, itens 109, 147 e 149; Mód. 6, item 11 |
| Índice AMPERE | `ampere --atributo "KR1:a=12,m=10,w=0.6" … --fonte "PEQuI …"` | Mód. 4, item 44 (Eq. 1) |
| Índice AMPARA | `ampara --atributos "x:b,y:c" --pesos 0.6,0.4 --empresa "A:…" --empresa "B:…" --fonte "PEQuI …"` | Mód. 4, itens 45 a 49 (TOPSIS, Eqs. 2 a 9) |

Cuidados:
- **Base de cálculo vem da pessoa.** O recurso obrigatório sai da ROL (percentual da Lei nº 9.991/2000 e cálculo do Proret 5.6, fora do PROPDI), e o saldo a aplicar segue a metodologia do PPA. Pergunte os valores; não estime.
- **Transmissora**: não está na isenção do item 21 c) nem no limite de 36 meses do item 151. O script marca isso na memória.
- **Prazos em dias**: o PROPDI não diz se são corridos ou úteis. O script mostra os dois, com os corridos como leitura literal; o marco do pedido de revisão (item 147) não está no texto, então a data informada é interpretação. Datas do monitoramento que caem em dia não útil aparecem marcadas.
- **AMPERE e AMPARA**: atributos, metas e pesos vêm do PEQuI, fora dos acervos; o script recusa calcular sem `--fonte`. A Equação 1 está em caixa de texto no documento; a fórmula segue o texto do item 44 ("soma de cada atributo, normalizado pela sua meta, multiplicado pelo seu respectivo peso").
- **Numeração**: os itens foram reconstruídos da numeração automática dos anexos .docx. Em disputa formal, confira no documento.
