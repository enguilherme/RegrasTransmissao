# Cálculos: Parcela Variável, prazos e indicadores

Leia este arquivo quando a pergunta pedir um número: valor de PVI/PVRO, data de vencimento de um prazo ou valor de um indicador. A conta é a parte fácil; o que dá errado é usar fator, faixa, teto ou regra de contagem que não está no documento vigente. Por isso os scripts **não trazem parâmetros normativos embutidos**: você lê o documento, anota cada parâmetro com o item de onde veio e só então roda a conta.

## Parcela Variável (PVI e PVRO) — `scripts/calcular_pv.py`

### 1. Junte as regras no documento vigente

Abra o **Módulo 4 da RSTE** vigente (ver `aneel-rste.md`) e anote, com o número do item:

- a fórmula da PVI e, se for o caso, da PVRO;
- os fatores K por tipo de desligamento (programado, outros desligamentos, restrição operativa…), incluindo faixas de duração em que o fator muda e se a faixa vale **por evento** ou **acumulada no mês**;
- as hipóteses de exclusão e as franquias;
- os limites ou tetos de desconto, se houver (mensal, anual, em fração do PB ou da RAP);
- o que conta como pagamento base (PB) e como se trata o evento que atravessa a virada do mês.

Depois, no **SM 6.7** vigente (`python3 scripts/resolver_vigente.py --tema "parcela variável"`), confira como o ONS apura a duração e classifica os eventos.

Se não conseguir abrir o Módulo 4, peça o PDF à pessoa. Se ela mesma informar os fatores, registre na fonte "informado pela pessoa, não conferido no documento". Nunca preencha K, faixa ou teto de memória.

### 2. Confira se a fórmula cabe no script

O script calcula:

```
valor por minuto = PB ÷ (minutos por dia × D)                 D = dias do mês de apuração
PV do evento     = valor por minuto × fator de redução × Σ (K × minutos na faixa)
PV do mês        = Σ PV dos eventos não excluídos, limitada ao teto (se houver)
```

O "fator de redução" é a parcela da capacidade afetada (1 = indisponibilidade total). Use-o para a PVRO se o documento calcular a restrição operativa proporcionalmente à redução de capacidade.

Se a fórmula do documento tiver outra estrutura (outro denominador, fator que depende de outra variável, teto anual etc.), **não force o script**: faça a conta passo a passo, em código, seguindo a fórmula transcrita do documento.

### 3. Junte os dados do caso

Pergunte o que faltar; não invente:

- **Pagamento base (PB)** mensal da função de transmissão. Ele não está nos quatro acervos (vem do contrato, do AVC/ONS ou da própria transmissora): peça à pessoa e registre a fonte.
- **Mês de apuração.**
- **Eventos**: início e fim (ou duração em minutos), tipo e, para restrição, a parcela da capacidade afetada.
- **Classificação de cada evento** (programado, outros, excluído/franquia): é interpretação. Mostre o critério do documento e marque como "Interpretação:" na resposta.

### 4. Rode

Modelo de entrada para preencher:

```
python3 scripts/calcular_pv.py --modelo > /tmp/pv.json
python3 scripts/calcular_pv.py /tmp/pv.json
```

Formato do JSON (os K, faixas e teto abaixo são marcadores, não valores reais):

```json
{
  "funcao_transmissao": "LT 500 kV A – B C1",
  "mes_apuracao": "2026-11",
  "pagamento_base": 1250000.00,
  "fonte_pagamento_base": "informado pela pessoa",
  "parametros": {
    "fonte": "RSTE, Módulo 4, rev02, item <n>",
    "fatores": {
      "programado": {"faixas": [{"k": "<K>"}], "fonte": "item <n>"},
      "outros": {"faixas": [{"ate_min": "<N>", "k": "<K1>"}, {"k": "<K2>"}], "acumulo": "evento", "fonte": "item <n>"}
    },
    "teto": {"fracao_pb": "<fração>", "fonte": "item <n>"}
  },
  "eventos": [
    {"id": "E1", "tipo": "outros", "inicio": "2026-11-10T08:00", "fim": "2026-11-10T14:00"},
    {"id": "E2", "tipo": "programado", "duracao_min": 120},
    {"id": "E3", "tipo": "outros", "duracao_min": 90, "fator_reducao": 0.5},
    {"id": "E4", "tipo": "programado", "duracao_min": 60, "excluido": true, "motivo_exclusao": "item <n>"}
  ]
}
```

- `faixas`: lista em ordem; cada faixa, menos a última, tem `ate_min` (limite superior em minutos, crescente). A última vale para o resto da duração.
- `acumulo`: `"evento"` (padrão) aplica as faixas a cada evento separadamente; `"mes"` consome as faixas na soma dos eventos do mês, em ordem cronológica.
- Eventos com `inicio`/`fim` que atravessam a virada do mês entram só com a parte dentro do mês, e o script avisa.
- Para uma conta rápida sem JSON: `python3 scripts/calcular_pv.py --pb 1250000 --mes 2026-11 --fator "outros=K1@N,K2" --evento "outros,360" --fonte "RSTE Mód. 4, rev02, item <n>"`.
- `--json` devolve o resultado em JSON.

O script recusa calcular sem `parametros.fonte`.

### 5. Responda

Use o formato normal da skill e coloque a memória de cálculo gerada pelo script (premissas com fonte, fórmula, eventos e resultado) depois do **Fundamento**. Na seção **Atenção**, diga quais premissas vieram da pessoa e não do documento.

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
