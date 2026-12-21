# Mapa de temas → documentos

Use para decidir **onde abrir primeiro**. Quase toda pergunta de transmissão cruza dois níveis: a regra da ANEEL (o que é devido/descontado e por quê) e o procedimento do ONS (como se apura, se programa ou se opera). Abra os dois quando a pergunta tocar dinheiro, prazo ou responsabilidade.

| Tema da pergunta | ANEEL (RSTE) | ONS — Procedimentos de Rede | ONS — MPO / Referências |
|---|---|---|---|
| Definição de termo (função de transmissão, desligamento programado, reforço, melhoria, Rede de Operação…) | Mód. 1 | SM 1.2 (glossário do ONS) | — |
| Parcela Variável (PVI, PVRO), indisponibilidade, restrição operativa, franquias, adicional à RAP | Mód. 4 | SM 6.7 (apuração de indisponibilidade/restrição/sobrecarga); SM 8.3 (apuração mensal de encargos) | Rotinas de pós-operação (MPO 4.3) |
| Pedido/programação de desligamento e intervenções | Mód. 4 e Mód. 6 | SM 4.2 (programação de intervenções); SM 5.2 (execução); SM 9.4 (indicadores de programação) | Rotinas pré-operação (MPO 4.2); Instruções 3.1.3 / 3.7 |
| Indicadores de desempenho de equipamentos e LTs (DISPF, TDFF, TDFFLT, INDISPFF…) | Mód. 4 (efeito regulatório) | SM 9.2 | — |
| Desempenho de proteção | — | SM 9.3; SM 6.12; SM 6.13 | Referências SM 2.11 |
| Requisitos de proteção, oscilografia/registro de perturbações, teleproteção | Mód. 3 | SM 2.11; SM 7.6; SM 7.10 | Referências SM 2.11 |
| Perturbações, RAP (Relatório de Análise de Perturbação), providências | Mód. 6 | SM 6.2; SM 6.3; SM 6.4; SM 9.5 | Rotinas pós-operação (MPO 4.3) |
| Requisitos mínimos de subestações e equipamentos | Mód. 3 | SM 2.6 | — |
| Requisitos mínimos de linhas de transmissão | Mód. 3 | SM 2.7 | — |
| Supervisão e controle, SSC, telecom | Mód. 6 | SM 2.12; 2.15; 2.16; 5.9; 6.10; 6.11; 7.9; 7.12; 9.6 | MPO 4.4 (SSC e Telecom); RT 7.12 |
| Operação teleassistida | Mód. 6 | SM 5.10; SM 2.16 | — |
| Operação normal, limites, controle de carregamento e tensão de uma área | — | SM 5.1; SM 5.4; SM 2.5 | MPO 3.1.1.<região>; Cadastros 2.2 e 2.6 |
| Operação em contingência, emergência, colapso de estrutura/LT | Mód. 6 | SM 5.6; SM 5.8 | MPO 3.3; 3.4 |
| Recomposição | — | SM 5.8 | MPO 3.4; RT 7.5 |
| Gerenciamento de carga, ERAC | — | SM 5.7; SM 6.14 | MPO 3.5 |
| Integração de nova instalação, Termo de Liberação, comissionamento | Mód. 3 e Mód. 5 | SM 7.1; 7.3; 7.4; 7.15; 7.16 | — |
| Classificação Rede Básica / DIT / ICG | Mód. 2 | SM 2.1 | — |
| Acesso, CUST/CCT/CCI, MUST | Mód. 5 | SM 7.1; SM 8.1; SM 6.8 | — |
| Modernização / fim de vida útil / reforços e melhorias | Mód. 3 | SM 3.2 | — |
| Qualidade de energia | — | SM 2.9; 6.15; 7.8; 9.7 | — |
| Medição para faturamento (SMF) | — | SM 2.14; 6.16; 6.17; 7.11 | — |
| Estudos elétricos, critérios (N-1 etc.), curto-circuito | — | SM 2.3; 3.10; 3.12 | Referências SM 2.3 |
| Manutenção de equipamentos e LTs (acompanhamento pelo ONS) | Mód. 3 | SM 6.9 | — |
| Não conformidade com Procedimentos de Rede, impugnação | — | SM 1.3 | — |
| Confiabilidade da Rede Básica | — | SM 9.1 | — |

Se o tema não estiver aqui, procure pelo título em `ons-procedimentos-de-rede.md` (ou `python3 scripts/resolver_vigente.py --busca <termo>`) e pela árvore do MPO em `ons-mpo.md`.
