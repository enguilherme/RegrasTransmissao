# Cálculos: Parcela Variável, prazos e indicadores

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

Para FT – Conversora (`--rste CONVERSORA`, PVC, Eq. 5): `conv_programada` (5), `conv_programada_excedente` (7,5), `conv_urgencia` (25 até 300 min, depois 5), `conv_outras` (75 até 300 min, depois 5), `conv_outras_durante_programada` (5), `conv_ppm_excedente` (1). Use `reducao=` com P/Pnom; o adicional de 0,025 por minuto entra sozinho.

Três tipos dependem de interpretação (o item não diz o fator ou só fixa parte dele): `urgencia` após 300 min, `programado_nao_utilizado` e `cancelamento_menos_5_dias`. A memória de cálculo lista as interpretações adotadas; repita-as na resposta como "Interpretação:".

### 3. Junte os dados do caso

Pergunte o que faltar; não invente:

- **Pagamento base (PB)** mensal da FT, do mês de início do evento (item 4.2). Não está nos acervos (vem do AVC do ONS, do contrato ou da transmissora): peça e registre a fonte.
- **Família da FT** no Anexo I (tipo de equipamento, tensão e, para LT, extensão). Se a concessão tiver Ko/Kp próprios no contrato (item 2.1.4), use `--ko`/`--kp` com `--fonte-fatores`.
- **Eventos**: início e fim (ou minutos), tipo e, para restrição ou conversora, a fração da capacidade afetada. Trechos da mesma indisponibilidade em linhas diferentes recebem o mesmo `grupo=` para a contagem dos 300 minutos continuar.
- **Isenções** (itens 5.1 a 5.20) e critérios especiais (itens 3.6, 3.7, 6.1 a 6.7): marque o evento como excluído e cite o item (`"excluido": true, "motivo_exclusao": "item 5.1 — solicitado pelo ONS"`). A classificação de cada evento é interpretação.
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

## Indicadores (SM 9.x e outros)

Não há script, porque cada indicador tem fórmula própria. Transcreva a fórmula do documento IN vigente com o item, liste as variáveis e de onde vem cada valor, e faça a conta em código (Python inline) ou passo a passo, mostrando as unidades. Se faltar dado de entrada, pergunte ou declare a premissa.
