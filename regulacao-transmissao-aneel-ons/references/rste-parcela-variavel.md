# RSTE — Parcela Variável (Módulo 4, Seção 4.3 – Qualidade)

Resumo de navegação da **revisão 2 do Módulo 4** (REN ANEEL nº 1.137/2025, **vigente desde 30/10/2025**), conferido no PDF em **29/12/2026**. Os mesmos parâmetros estão em `parametros_pv_rste.json`, que a calculadora usa.

Este arquivo indica **onde** está cada regra e resume o que ela diz. Para fundamentar uma resposta, cite o item e, sempre que possível, confira a redação no PDF vigente (link em `aneel-rste.md`). Antes de usar, confira em `aneel-rste.md` (ou na página da ANEEL) se o Módulo 4 ainda está na revisão 2: se houver revisão nova, este resumo pode estar superado.

## Tipos de Parcela Variável (item 3)

| Sigla | Quando se aplica | Item |
|---|---|---|
| PVA | Atraso na entrada em operação da FT | 3.1.1 |
| PVI | Desligamento programado ou outros desligamentos da FT | 3.1.2 |
| PVI (parâmetros de outros desligamentos) | FT assistida remotamente, energizada, sem possibilidade de manobra ou operação | 3.1.3 |
| PVRO | Restrição da capacidade operativa da FT | 3.1.4 |
| PVC | Indisponibilidade na FT – Conversora (não se aplica PVI nem PVRO) | 3.3, 3.3.1 |

- O ONS apura cada evento com duração **igual ou superior a 1 minuto** (3.1).
- FT com instalações de mais de uma concessão: desconto na parcela da transmissora responsável pelo evento (3.1.5).
- FT – Conversora: a transmissora informa ao ONS o início, o término e a redução de capacidade de cada indisponibilidade (3.2).
- Equipamento reserva remunerado: a transmissora informa ao ONS o uso, a indisponibilidade e o retorno (3.6). Em vez da PVI, desconta-se a parcela da RAP do equipamento substituído, enquanto não estiver em uso, ou a do reserva, enquanto indisponível (3.6.1). Reserva informado como disponível que não puder ser usado: o período aumenta (3.6.2).
- Queimada ou incêndio florestal: aplica-se PVI ou PVRO; restrição de 100% se impedir o uso de FT disponível; recontabilização possível nos casos de 3.7.4 e 3.7.5. A transmissora com instalações em regiões de maior risco envia à ANEEL e ao ONS, **até 31 de dezembro**, relatório das ações planejadas e executadas (3.7.3).

## Fórmulas (item 4)

**PVI (item 4.2, Eq. 3)**

```
PVI = PB / (24·60·D) × ( Kp · Σ PADPi  +  Σ (Koj · PAODj) )
```

- **PB**: pagamento base da FT do **mês de início da ocorrência**; **D**: dias do mês da ocorrência.
- **PADP**: período, em minutos, associado a desligamento programado; **PAOD**: período, em minutos, associado a outro desligamento.
- **Ko** é reduzido para **Kp após o 300º minuto** (de cada outro desligamento).
- Glossário (Mód. 1): DESLIGAMENTO PROGRAMADO é a indisponibilidade "programada antecipadamente em conformidade com o estabelecido nos PROCEDIMENTOS DE REDE"; OUTROS DESLIGAMENTOS são "quaisquer indisponibilidades de FT não considerada como DESLIGAMENTO PROGRAMADO".

**Regras especiais da PVI**

| Situação | Tratamento | Item |
|---|---|---|
| Intervenção programada em instalação energizada | Outros desligamentos com **Ko = Kp**; não conta no padrão de frequência | 4.2.1 |
| Intervenção de urgência | Outros desligamentos com **Ko = 50** | 4.2.2 |
| Desligamento programado que excede o período, por responsabilidade da transmissora | O atraso é outros desligamentos com **Kp × 1,5 nos primeiros 30 min** e **Kp × 5 no restante**; não conta no padrão de frequência | 4.2.3 |
| FT apta, religamento pedido pelo ONS e não feito | Indisponível; período após a informação da transmissora vira outros desligamentos; não conta no padrão | 4.2.4 |
| FT desligada por conveniência operativa, religamento pedido pelo ONS e não feito | Idem, a partir do pedido do ONS | 4.2.5 |
| Desligamento programado mais curto que o programado | PVI sobre **20% do período programado e não utilizado** | 4.2.6 |
| Cancelamento pela transmissora com menos de 5 dias | Desconto equivalente a **20% do período programado**; exceções por clima adverso ou urgências, com relatório técnico | 6.5, 6.5.1 |

Glossário: INTERVENÇÃO DE URGÊNCIA é a solicitada com antecedência inferior a 24 h do desligamento, ou entre 24 h e 48 h sem que o ONS consiga programar as condições operativas do SIN.

**PVRO (item 4.3, Eq. 4)** — sem fator K:

```
PVRO = PB / (24·60·D) × ( Σ (ROLi · DROLi)  +  Σ (ROCc · DROCc) )
```

- ROL/ROC: redução proporcional da capacidade operativa de longa/curta duração, **em relação ao valor contratado** (4.3.1); DROL/DROC: duração em minutos.
- Mudança da restrição: recalcula a partir do momento da mudança (4.3.2). Indisponibilidade só do terciário: PVRO proporcional à capacidade do terciário (4.3.3). Cessa quando a transmissora informa a eliminação ou a restrição devida a terceiro (4.3.4).

**PVC — FT – Conversora (item 4.4, Eq. 5)**

```
PVC = PB / (24·60·D) × Σi Σj dij × (0,025 + Kij × Pij / Pnom)
```

| Indisponibilidade na FT – Conversora | K | Item |
|---|---|---|
| Programada, dentro do período programado | 5 | 4.4.1 |
| Programada, no que excede o programado | 7,5 | 4.4.1 |
| De urgência | 25 nos primeiros 300 min; 5 depois | 4.4.2 |
| Outras | 75 nos primeiros 300 min; 5 depois | 4.4.3 |
| Outras, durante programada sem redução de capacidade, com riscos informados | 5 | 4.4.4 |

Indisponibilidades simultâneas: considera-se a parcela incremental de redução (4.4.5). Duração equivalente e disponibilidade anual: itens 3.4 e 3.5; o ONS envia a disponibilidade anual à ANEEL até 31 de março (2.1.2).

Cancelamento pela transmissora com menos de 5 dias de antecedência: PVC sobre **20% do período programado**, com a redução de capacidade prevista (6.9). O ONS pode dispensar com relatório técnico de clima adverso (6.10).

**PVA (item 4.1)**: atraso limitado a 90 dias; dias 1 a 60 a 25% do valor pro rata-dia do PB; dias 61 a 90 ao valor pro rata-dia; desconto em 18 parcelas iguais a partir da entrada em operação comercial (4.1.1); recontabilização se a ANEEL isentar a transmissora (4.1.2).

## Fatores Ko e Kp (Anexo I)

| FT | Família | Padrão de frequência de outros desligamentos (desl./ano) | Ko | Kp |
|---|---|---|---|---|
| MG | qualquer tensão | não possui | 150 | 10 |
| LT | ≤ 5 km; > 5 km e ≤ 50 km (qualquer tensão) | 1 | 150 | 10 |
| LT | > 50 km – 230 kV | 3 | 150 | 10 |
| LT | 345 kV; 440 kV; 500 kV | 2 | 150 | 10 |
| LT | 750 kV | 3 | 150 | 10 |
| LT | Cabo isolado | não possui | 50 | 2,5 |
| LT | CCAT | 3 | 50 | 10 |
| TR | Trifásico | 1 | 50 | 5,0 |
| TR | ≤ 345 kV; > 345 kV | 1 | 150 | 10 |
| CR | Reator ≤ 345 kV; > 345 kV | 1 | 150 | 10 |
| CR | Compensador estático | 3 | 150 | 7,5 |
| CR | Compensador síncrono | 3 | 50 | 2,5 |
| CR | Banco de capacitor | 3 | 100 | 5,0 |
| CR | Compensação série | 3 | 150 | 7,5 |

- **Concessões licitadas com fatores próprios** no edital, no contrato ou em resolução autorizativa não usam este Anexo (2.1.4): pergunte os fatores do contrato.
- Outros desligamentos acima do padrão de frequência em 12 meses: o ONS informa a ANEEL para fiscalização (2.1.3).

## Limites (item 4.5)

A soma de PVC, PVI e PVRO não pode ultrapassar:

- a) **50% do PB da FT no mês de apuração**, deslocando-se o saldo para os meses seguintes;
- b) **25% da soma dos PB da FT em 12 meses contínuos**, incluindo o mês anterior ao da apuração;
- c) **50% da soma dos PB** da FT com equipamentos de mais de uma concessão, em 12 meses;
- d) **12,5% da RAP da concessão em 12 meses**, considerando PVI e PVRO de todas as FT da concessão.

Atingido b), c) ou d) com a FT ainda indisponível ou restrita, o ONS informa a ANEEL (4.5.1); após 30 dias consecutivos sem retorno, o ONS suspende o PB da FT (4.5.2; FT – Conversora em 4.5.3).

## Isenções (item 5)

Não se aplica PVI em:

| Item | Situação |
|---|---|
| 5.1 | Desligamento solicitado pelo ONS |
| 5.2 | Desligamento programado já iniciado e suspenso a pedido do ONS |
| 5.3 | Manutenção preventiva cadastrada no sistema do ONS: 20 h por intervenção a cada 3 anos (FT-TR e FT-CR, exceto compensador síncrono); 20 h a cada 6 anos (FT-LT); 1.080 h a cada 5 anos (compensador síncrono). Pode ser dividida em duas intervenções (5.3.1, 5.3.2). **De 20 h a 30 h: Kp = 1** (5.3.3) |
| 5.4 | Programa Mensal de Intervenção para ampliação, reforço ou melhoria do PMI ou do Plano de Outorgas |
| 5.5 | Pedido da transmissora por segurança de terceiros ou obras de utilidade pública |
| 5.6 | Contingência em instalação de terceiro, com proteção ajustada e atuando corretamente |
| 5.7 | Atuação correta de Sistema Especial de Proteção |
| 5.8 | Falha em FT cujo desligamento pedido pela transmissora não foi atendido pelo ONS, a partir da data originalmente pedida |
| 5.9 | Até 3 h iniciais por falha de transformador ou reator substituído por reserva |
| 5.10 | Até 120 h iniciais por falha permanente em FT-LT Cabo Isolado enterrado ou submerso |
| 5.11 | Religamento manual de FT-LT com religamento automático desativado ou não instalado por restrição sistêmica ou determinação do ONS |
| 5.12 | FT desenergizada por intervenção em outra FT, nas condições das alíneas a) a e) |
| 5.13 | Projeto de P&D cadastrado na ANEEL, nas condições das alíneas a) a c) |
| 5.14 | 72 h contínuas após falha de transformador ou reator, para trazer outro de fora da subestação |
| 5.15 | Limitação técnica de religamento de compensadores, capacitores e compensação série, declarada e validada |
| 5.16 | Investigação solicitada pela ANEEL |
| 5.17 | PVI e PVRO: 6 meses após a entrada em operação comercial de nova FT ou novo equipamento principal (5.17.1, 5.17.2) |

FT – Conversora: isenções próprias em 5.18 (período preferencial de manutenção: 80 horas equivalentes; K = 1 até mais 40), 5.19 (até 20 horas equivalentes em 12 meses) e 5.20 (12 meses após a entrada em operação).

## Critérios especiais (item 6)

| Item | Regra |
|---|---|
| 6.1 | Uso parcial de FT a pedido do ONS: PVI sobre o PB dos terminais ou equipamentos indisponíveis (exceto FT – Módulo Geral) |
| 6.2 | FT – Módulo Geral: PB × (FT indisponíveis ÷ total de FT da subestação); disjuntores: razão de disjuntores no arranjo disjuntor e meio, 50% nos demais (6.2.2) |
| 6.3 | FT-LT com reator não manobrável indisponível: PVI sobre a parcela do PB do reator, com Ko ou Kp da FT-LT; PVRO no restante se houver restrição (6.3.1) |
| 6.4 | Compensação série com módulo de controle indisponível: PVI sobre 80% do PB |
| 6.5 | Cancelamento com menos de 5 dias: 20% do período programado |
| 6.6 | ONS não viabiliza manutenção: reprogramação e possível ressarcimento por dano (6.6.1, 6.6.2) |
| 6.7 | Caso fortuito ou força maior: requerimento com relatório técnico ao ONS; em FT-LT, prazos de recomposição antes de contar como outros desligamentos — queda ou dano de estrutura: 20 h + 40 h por estrutura (circuito simples) ou 50 h (circuito duplo); queda de cabo sem dano de estrutura: 8 h por fase ou para-raios e por vão (6.7.3); prorrogação em 6.7.3.1 |
| 6.8 | Os itens 6.1 a 6.7 **não se aplicam à FT – Conversora** |
| 6.9, 6.10 | FT – Conversora: cancelamento com menos de 5 dias e dispensa por clima adverso (veja PVC) |

## Liquidação (item 7)

- Apuração concluída até o **15º dia útil do mês seguinte** ao da ocorrência; descontos a partir do mês seguinte ao da apuração (7.1).
- Descontos rateados entre os usuários na proporção dos encargos de uso do mês anterior (7.2.1); valores suspensos ou recontabilizados são atualizados pelo índice contratual da RAP (7.2.2, 7.2.3).
- Relatório anual do ONS com os descontos de junho a maio: até o 5º dia útil de junho (2.1.1).
