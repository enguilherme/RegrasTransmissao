# ANEEL — Procedimentos de Regulação Tarifária (Proret)

Fonte oficial: https://git.aneel.gov.br/publico/centralconteudo/-/tree/main/procreg/proret?ref_type=heads
Página de vigência: https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/proret (marca a "versão vigente" de cada submódulo e as versões programadas; é dela que `atualizar_proret.py` gera o índice)
Instantâneo levantado em **21/12/2026** (a página de vigência mostrava "Modificado em 15/12/2026").

O Proret reúne as metodologias de cálculo tarifário da ANEEL: revisão e reajuste das distribuidoras, componentes financeiros, encargos setoriais, estrutura tarifária e, no **Módulo 9**, as receitas das **concessionárias de transmissão** (revisão periódica, reajuste anual, TUST, melhorias e reforços, preço-teto da RAP em leilão). Os PDFs ficam no repositório oficial da ANEEL (`procreg/proret`, uma pasta por submódulo, com todas as versões). A página de vigência lista, para cada submódulo, o link "versão vigente" e a pasta "todas as versões" do repositório; há também o [histórico de atualizações](https://git.aneel.gov.br/publico/centralconteudo/-/raw/main/procreg/proret/historico_de_atualizacoes_submodulos_proret.pdf).

**Índice estruturado:** `proret_vigentes.tsv` (versão, ato, situação, links e notas de cada submódulo). Consulte com `python3 scripts/resolver_vigente.py --proret <submódulo | módulo>` ou `--proret --busca <termo>`.

O que a página de vigência **não** traz, e como o índice trata:
- **Data de início da versão vigente**: não aparece. O índice registra a versão marcada como "versão vigente" em 15/12/2026, sem data. Para uma data passada, consulte a pasta "todas as versões" e o histórico.
- **Ato que aprovou a versão**: deduzido do nome do arquivo (`aren20241096` = REN nº 1.096/2024; `adsp20253606` = Despacho nº 3.606/2025). Confirme no quadro de revisões do PDF antes de citar.
- **Sufixos**: os submódulos com "A" (2.1 A, 2.5 A, 3.1 A…) são documentos distintos dos sem sufixo — veja no próprio PDF a quem se aplicam. Algumas versões têm "C" no nome do arquivo (ex.: 2.0C); cite a versão como aparece.

## Mudanças programadas (anunciadas na página)

| Submódulo | Vigente até 31/12/2026 | A partir de 01/01/2027 | Ato |
|---|---|---|---|
| 2.5 – Fator X | v4.1 | v5.0 | REN nº 1.148/2026 |
| 2.5 A – Fator X | v3.1 | v4.0 | REN nº 1.148/2026 |
| 2.7 – Outras Receitas | v2.4 | v2.5 | REN nº 1.181/2026 |
| 2.7 A – Outras receitas | v1.3 | v1.4 | REN nº 1.181/2026 |

O `resolver_vigente.py --proret` passa a mostrar a nova versão como vigente a partir dessa data.

## Outros atos decisórios listados com os submódulos

- **Parâmetros do WACC**: Despacho nº 1.567/2026 — associado aos Submódulos 2.4 (Custo de Capital da distribuição), **9.1** (transmissão) e 12.3 (geração).
- **Parâmetro ϴref e Anexos I a V do Submódulo 2.2**: Despacho nº 4.086/2026.
- 2.2 A foi abrangido pelos Submódulos 2.2 e 2.6; 2.10 foi revogado pelo Despacho nº 3.312/2026; 4.2 A foi incorporado ao 4.2 (art. 2º da REN nº 1.091/2024); 6.4, 9.5 e 9.6 estão cancelados; 1.1 a 1.3, 5.7, 5.8 e 6.5 estão "previstos" (sem texto).

## Módulos e submódulos (instantâneo de 21/12/2026)

- **Módulo 1 – Introdução**: 1.1 Objetivos Gerais e Composição dos Módulos (previsto); 1.2 Fundamentos da Regulação (previsto); 1.3 Glossário e Termos Técnicos (previsto).
- **Módulo 2 – Revisão Tarifária Periódica das Concessionárias de Distribuição de Energia Elétrica**: 2.1 Procedimentos Gerais (v2.5); 2.1A Procedimentos Gerais (v2.2); 2.2 Custos Operacionais (v5.0); 2.2A Custos Operacionais e Receitas Irrecuperáveis (incorporado); 2.3 Base de Remuneração Regulatória (v2.0C); 2.4 Custo de Capital (v4.1C); 2.5 Fator X (v4.1); 2.5A Fator X (v3.1); 2.6 Perdas de Energia e Receitas Irrecuperáveis (v3.0); 2.6A Perdas de Energia e Receitas Irrecuperáveis (v2.0); 2.7 Outras Receitas (v2.4); 2.7A Outras receitas (v1.3); 2.8 Geração Própria de Energia (v1.2); 2.9 Rito de Revisão Extraordinária das Concessionárias de Distribuição (v1.0C); 2.10 Rito de Revisão Tarifária Extraordinária das Concessionárias de Distribuição Devido à Pandemia de Covid-19 (revogado).
- **Módulo 3 – Reajuste Tarifário Anual das Concessionárias de Distribuição de Energia Elétrica**: 3.1 Procedimentos Gerais (v1.6); 3.1A Procedimentos Gerais (v1.2); 3.2 Custos de Aquisição de Energia (v2.1); 3.2A Custos de Aquisição de Energia (v2.1); 3.3 Custos de Transmissão (v1.1); 3.3A Custos de Transmissão (v1.1); 3.4 Encargos Setoriais (v1.1); 3.4A Encargos Setoriais (v1.1).
- **Módulo 4 – Componentes Financeiros das Tarifas de Distribuição**: 4.1 Conceitos Gerais (v1.0C); 4.2 CVA (v1.4); 4.2A CVA (incorporado); 4.3 Sobrecontratação de Energia (v1.4); 4.4 Demais Componentes Financeiros (v2.1); 4.4A Demais Componentes Financeiros (v2.1).
- **Módulo 5 – Encargos Setoriais**: 5.1 Conta de Consumo de Combustíveis Fósseis – CCC (v1.0C); 5.2 Conta de Desenvolvimento Energético – CDE (v2.0); 5.3 Programa de Incentivo às Fontes Alternativas de Energia - Proinfa (v1.1); 5.4 Encargo de Serviço de Sistema – ESS e Encargo de Energia de Reserva – EER (v2.0); 5.5 Taxa de Fiscalização dos Serviços de Energia Elétrica - TFSEE (v1.2); 5.6 Pesquisa e Desenvolvimento – P&D e Eficiência Energética – EE (v1.4); 5.7 Reserva Global de Reversão – RGR (previsto); 5.8 Contribuição dos Associados – ONS (previsto); 5.9 Compensação Financeira pela Utilização de Recursos Hídricos - CFURH (v1.1C).
- **Módulo 6 – Demais Procedimentos**: 6.1 Limites de Repasse dos Custos de Compra de Energia (v1.0C); 6.2 Itaipu (v2.0); 6.3 Encargos de Conexão A1 (v2.0); 6.4 (cancelado); 6.5 Serviços Cobráveis (previsto); 6.6 Tarifa Atualizada de Referência - TAR (v2.1C); 6.7 Centrais de Geração Angra 1 e 2 (v5.0); 6.8 Bandeiras Tarifárias (v1.10C).
- **Módulo 7 – Estrutura Tarifária das Concessionárias de Distribuição de Energia Elétrica**: 7.1 Procedimentos Gerais (v3.0); 7.2 Tarifas de Referência (v2.6); 7.3 Tarifas de Aplicação (v2.6); 7.4 Tarifas para Centrais Geradoras (v2.3).
- **Módulo 8 – Permissionárias de Distribuição**: 8.1 Revisão Tarifária Periódica (v2.2); 8.2 Reajuste Tarifário Anual (v2.1); 8.3 Estrutura Tarifária (v2.2); 8.4 Reajuste e Revisão Tarifária Periódica (v1.2); 8.5 Subvenção para Cooperativas com Reduzida Densidade de Carga (v1.1); 8.6 Componentes Financeiros (v1.0).
- **Módulo 9 – Concessionárias de Transmissão**: 9.1 Revisão Periódica das Receitas das Concessionárias de Transmissão (v4.4); 9.2 Revisão Periódica das Receitas das Concessionárias de Transmissão Licitadas (v4.5); 9.3 Reajuste Anual das Receitas das Concessionárias de Transmissão (v1.2); 9.4 Cálculo das Tarifas de Uso do Sistema de Transmissão (TUST) e da Tarifa de Transporte de Itaipu (v1.3); 9.5 Cálculo da TUST para Geradores Participantes de Leilões de Energia Nova (cancelado); 9.6 Cálculo dos Encargos de Uso e Conexão (cancelado); 9.7 Implementação de Melhorias e Reforços em Instalações sob Responsabilidade de Concessionárias de Transmissão (v2.1); 9.8 Metodologia de Cálculo de Preço Teto da Receita Anual Permitida (RAP) dos Leilões de Concessão de Transmissão de Energia Elétrica (v1.2C).
- **Módulo 10 – Ordem e Condições de Realização dos Processos Tarifários e Requisitos de Informações e Obrigações**: 10.1 Ritos dos Processos de Revisões Tarifárias de Distribuidoras (v2.0); 10.2 Ritos dos Processos de Reajustes Tarifários de Distribuidoras (v2.0); 10.3 Revisões Tarifárias de Permissionárias (v1.0C); 10.4 Ritos dos Processos de Reajustes das Receitas das Transmissoras (v1.1); 10.5 Informações Periódicas para Cálculo da TUST e Encargos (v1.0C); 10.6 Informações Periódicas da Distribuição (v1.2).
- **Módulo 11 – Comercialização**: 11.1 Distribuidoras com Mercado Próprio Inferior a 700 GWh/Ano (v1.6); 11.2 Alocação de Cotas de Garantia Física das Usinas Enquadradas na Lei nº 12.783/2013 (v1.1C).
- **Módulo 12 – Concessionárias de Geração**: 12.1 Revisão Periódica da Receita Anual de Geração das Usinas Cotistas (v2.4); 12.2 Reajuste da Receita Anual de Geração das Usinas Cotistas (v1.0C); 12.3 Custo de Capital da Geração (v2.1C); 12.4 Ampliações em Instalações de Geração (v2.1); 12.6 Cotas-partes de Angra 1 e 2 e Itaipu (v2.0).

## O que interessa à transmissão

| Assunto | Proret | Relação com os outros acervos |
|---|---|---|
| Revisão periódica da RAP — concessões de transmissão | Submódulo 9.1 (com o WACC do Despacho nº 1.567/2026) | O valor da RAP de cada concessão sai em ato próprio da ANEEL, fora destes acervos |
| Revisão periódica da RAP — concessões licitadas | Submódulo 9.2 | idem |
| Reajuste anual da RAP | Submódulo 9.3; rito no 10.4 | — |
| TUST e tarifa de transporte de Itaipu | Submódulo 9.4; informações no 10.5 | RSTE Mód. 6, Seção 6.2 (EUST/TUST); ONS SM 8.1 e 8.3 |
| Receita de melhorias e reforços | Submódulo 9.7 | RSTE Mód. 3, Seção 3.1; ONS SM 3.2 |
| Preço-teto da RAP nos leilões de transmissão | Submódulo 9.8 | — |
| Custos de transmissão na tarifa da distribuidora; encargos de conexão | Submódulos 3.3 e 3.3 A; 6.3 | — |
| P&D e Eficiência Energética no cálculo tarifário | Submódulo 5.6 | PROPDI (`aneel-propdi.md`); o PROPEE está fora dos acervos |

Sigla **RAP** no Proret é sempre a **Receita Anual Permitida**, não o Relatório de Análise de Perturbação do ONS.

## Acesso ao texto

Os PDFs ficam em `git.aneel.gov.br`, que costuma recusar WebFetch e navegadores na nuvem (proteção Cloudflare). Nessa ordem:
1. WebFetch no link da versão vigente (saída do `resolver_vigente.py --proret`).
2. Navegador da pessoa (Claude in Chrome ou navegador integrado), se houver.
3. Se nada funcionar, peça à pessoa que anexe o PDF do submódulo (diga qual, a versão e o link). Não responda a metodologia de memória como se fosse o texto vigente.

Para saber se a ANEEL publicou versão nova depois deste instantâneo, rode `python3 scripts/atualizar_proret.py --baixar --check` (ou reabra a página de vigência e compare as versões com o índice).
