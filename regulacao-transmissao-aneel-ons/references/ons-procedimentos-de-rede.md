# ONS — Procedimentos de Rede vigentes (índice)

Fonte única: https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes
Instantâneo levantado em **20/12/2026**. A página informa que os submódulos na versão 2020.12, aprovados pela **REN ANEEL nº 903/2020**, estão vigentes desde 01/01/2021; desde então cada submódulo é revisado em separado.

## Revisão, vigência e link: use o script

Esta página lista só **quais submódulos existem e em que tipos de documento** cada um se divide. Revisão, data de vigência e link do PDF ficam num lugar só, `pr_vigentes.tsv`, e são consultados com o script, que já escolhe a revisão vigente na data pedida:

```
python3 scripts/resolver_vigente.py 6.7               # um submódulo (ou vários: 2.11 9.2)
python3 scripts/resolver_vigente.py 9                 # módulo inteiro
python3 scripts/resolver_vigente.py --busca proteção  # procura no título
python3 scripts/resolver_vigente.py 8.3 --data 2026-12-01
```

Rode a partir do diretório da skill (ou use o caminho completo do script). Não tire revisão nem data da memória: cite o que o script mostrar.

## Como ler os tipos de documento

- Cada submódulo é publicado em um ou mais **tipos de documento**, cada um com revisão própria:
  RS = Responsabilidades · OP = Operacional · PR = Procedimental · DF = Definição · MT = Metodologia · CR = Critérios · RQ = Requisitos · IN = Indicadores.
  Uma pergunta sobre "quem faz o quê" costuma estar no RS; "como se faz/prazos/fluxos" no OP ou PR; valores-limite no CR/RQ; fórmulas de indicador no IN.
- A página "Vigentes" às vezes lista **duas revisões do mesmo tipo** (ex.: 1.2-PR 2025.02 e 2026.06). Vale a de maior data de vigência já iniciada; a outra fica listada durante a transição. O script faz essa escolha.
- "Retificado" e o asterisco em "2026.04*" são marcações do próprio ONS: a revisão foi corrigida depois de publicada, sem mudar o número.
- Os links que o script mostra abrem o PDF pelo proxy de documentos do ONS e funcionam com WebFetch. Se algum falhar, abra a página Vigentes no navegador, expanda o módulo e o submódulo e use "Baixar".

## Submódulos

<!-- INICIO: lista gerada por scripts/gerar_indice_md.py a partir de pr_vigentes.tsv. Não edite à mão. -->
### Módulo 1 — Relacionamento com Agentes

- **1.1** — Elaboração e manutenção do Manual de Procedimentos da Operação · OP, RS
- **1.2** — Glossário dos Procedimentos de Rede · PR
- **1.3** — Identificação, Tratamento das não conformidades e Procedimento de Impugnação · PR, RS

### Módulo 2 — Critérios e Requisitos

- **2.1** — Definição das redes do Sistema Interligado Nacional · DF
- **2.2** — Definição das instalações estratégicas · DF
- **2.3** — Premissas, critérios e metodologia para estudos elétricos · CR, MT
- **2.4** — Premissas, critérios e metodologias para estudos energéticos · CR, OP
- **2.5** — Critérios para Operação · CR
- **2.6** — Requisitos mínimos para subestações e seus equipamentos · RQ
- **2.7** — Requisitos mínimos para linhas de transmissão · RQ
- **2.8** — Requisitos mínimos para elos em corrente contínua · RQ
- **2.9** — Requisitos mínimos de qualidade de energia elétrica · RQ
- **2.10** — Requisitos técnicos mínimos para a conexão às instalações de transmissão · RQ
- **2.11** — Requisitos mínimos para os sistemas de proteção, de registro de perturbações e de teleproteção · RQ
- **2.12** — Requisitos mínimos de supervisão e controle para a operação · RQ
- **2.13** — Requisitos mínimos para Sistemas de Medição Sincronizada de Fasores · RQ
- **2.14** — Requisitos mínimos para o Sistema de Medição para Faturamento · RQ
- **2.15** — Requisitos mínimos para telecomunicações · RQ
- **2.16** — Requisitos operacionais para centros de operação e instalações da Rede de Operação · RQ

### Módulo 3 — Planejamento da Operação

- **3.1** — Planejamento da operação elétrica de médio prazo · PR, RS
- **3.2** — Modernização de instalações · PR, RS
- **3.3** — Planejamento da operação energética de médio prazo · PR, RS
- **3.4** — Planejamento da operação elétrica com horizonte quadrimestral · OP, RS
- **3.5** — Consolidação da previsão de carga para planejamento da operação eletroenergética · OP, RS
- **3.6** — Estimativa do montante financeiro com Encargos de Serviços do Sistema · OP, RS
- **3.7** — Planejamento anual de prevenção de cheias · OP, RS
- **3.8** — Atualização de dados técnicos dos aproveitamentos hidroelétricos · PR, RS
- **3.9** — Validação de dados e modelos de componentes para estudos elétricos · OP, RS
- **3.10** — Estudos para segurança operacional elétrica · OP, RS
- **3.11** — Análise técnica dos serviços ancilares de suporte de reativos, controle secundário de frequência e autorrestabelecimento integral · OP, RS
- **3.12** — Estudos de curto-circuito · OP, RS

### Módulo 4 — Programação da Operação

- **4.1** — Planejamento da operação elétrica com horizonte mensal · OP, RS
- **4.2** — Programação de intervenções em instalações da Rede de Operação · PR, RS
- **4.3** — Programação mensal da operação energética · PR, RS
- **4.4** — Consolidação da previsão de carga para programação eletroenergética · OP, RS
- **4.5** — Programação Diária da Operação · PR, RS
- **4.6** — Análise e tratamento dos dados hidroenergéticos e previsão e geração de cenários de vazões · PR, RS
- **4.7** — Inclusão e atualização de condicionantes operativos hidráulicos dos aproveitamentos hidroelétricos · OP, RS
- **4.8** — Acompanhamento e previsão meteorológica e climática · OP, RS

### Módulo 5 — Operação do Sistema

Os submódulos 5.11 a 5.15 estão no MPO (ver `ons-mpo.md`).

- **5.1** — Operação do Sistema e das instalações da Rede de Operação · OP, RS
- **5.2** — Execução de intervenções · OP, RS
- **5.3** — Controle da geração · OP, RS
- **5.4** — Controle da transmissão · OP, RS
- **5.5** — Operação hidráulica de reservatórios · OP, RS
- **5.6** — Operação em contingência · OP, RS
- **5.7** — Gerenciamento da carga · OP, RS
- **5.8** — Recomposição da Rede de Operação · OP, RS
- **5.9** — Manutenção dos serviços de telecomunicações que atendem a operação do Sistema Interligado Nacional · OP, RS
- **5.10** — Operação teleassistida das instalações da Rede de Operação · OP, RS

### Módulo 6 — Avaliação da Operação

- **6.1** — Elaboração dos informes e boletins da Operação · OP, RS
- **6.2** — Análise da operação, ocorrência e perturbações e acompanhamento das providências · OP, RS
- **6.3** — Elaboração do Relatório de Análise de Perturbação · PR, RS
- **6.4** — Análise de Falhas em Equipamentos e Linhas de Transmissão · OP, RS
- **6.5** — Apuração da geração e de indisponibilidade de empreendimentos de geração · PR, RS
- **6.6** — Apuração dos serviços ancilares · OP, RS
- **6.7** — Apuração de indisponibilidade, restrição da capacidade operativa e sobrecarga nas instalações de transmissão da Rede Básica e das Interligações Internacionais · PR, RS
- **6.8** — Apuração dos Montantes de Uso do Sistema de Transmissão · PR, RS
- **6.9** — Acompanhamento da manutenção de equipamentos e linhas de transmissão · PR, RS
- **6.10** — Avaliação do desempenho dos serviços de telecomunicações que atendem a operação do Sistema Interligado Nacional · OP, RS
- **6.11** — Manutenção e avaliação dos sistemas de supervisão e controle · OP, RS
- **6.12** — Análise estatística de desligamentos forçados e do desempenho dos sistemas de proteção · OP, RS
- **6.13** — Diagnóstico dos sistemas de proteção e controle · OP, RS
- **6.14** — Monitoramento dos Esquemas Regionais de Alívio de Carga · OP, RS
- **6.15** — Gerenciamento da qualidade da energia elétrica da Rede Básica · OP, RS
- **6.16** — Manutenção do Sistema de Medição para Faturamento · OP, RS
- **6.17** — Coleta de dados de medição para faturamento · OP, RS
- **6.18** — Auditagem dos dados de entrada do PMO e suas revisões semanais, dos dados de entrada para formação do CMO em base semi-horária e dos dados de geração apurados · OP, RS

### Módulo 7 — Integração de Instalações

- **7.1** — Acesso às instalações de transmissão · PR, RS
- **7.2** — Classificação de modalidade de operação de usinas · PR, RS
- **7.3** — Verificação da conformidade das instalações de transmissão aos requisitos · PR, RS
- **7.4** — Estudos pré-operacionais de integração de instalações da Rede de Operação · OP, RS
- **7.5** — Implantação de Sistemas Especiais de Proteção · OP, RS
- **7.6** — Implantação das proteções de caráter sistêmico · OP, RS
- **7.7** — Avaliação de enchimento de reservatório e emissão de declaração para integração de reservatório · PR, RS
- **7.8** — Avaliação do impacto do acesso ou integração à Rede Básica de instalações com elementos não lineares ou especiais · OP, RS
- **7.9** — Implantação dos sistemas de supervisão e controle para a operação · OP, RS
- **7.10** — Implantação e análise do sistema de registro de perturbações · OP, RS
- **7.11** — Implantação do Sistema de Medição para Faturamento · OP, RS
- **7.12** — Implantação dos serviços de telecomunicações para atendimento às necessidades do Sistema Interligado Nacional · OP, RS
- **7.13** — Emissão de Declaração de Situação Operacional e de Atendimento aos Procedimentos de Rede para instalações de geração · PR, RS
- **7.14** — Emissão de declaração de atendimento aos Procedimentos de Rede para instalações de distribuição, autoprodutor com carga maior que geração, consumidor livre e agente de exportação ou importação de energia · PR, RS
- **7.15** — Emissão de Termo de Liberação para instalações de transmissão · PR, RS
- **7.16** — Conexão à transmissão e inspeções e ensaios nas instalações de conexão · PR, RS

### Módulo 8 — Administração dos Contratos e Contabilização Financeira

- **8.1** — Administração dos Contratos · PR, RS
- **8.2** — Disponibilização de dados para cálculo tarifário · OP, RS
- **8.3** — Apuração mensal de serviços e encargos da transmissão e encargos setoriais · PR, RS

### Módulo 9 — Indicadores

- **9.1** — Indicadores de confiabilidade da Rede Básica · IN
- **9.2** — Indicadores de desempenho de equipamentos e linhas de transmissão e das funções transmissão e geração · IN
- **9.3** — Indicadores de desempenho dos sistemas de proteção · IN
- **9.4** — Indicadores de desempenho das programações eletroenergética, de manutenção e de intervenção · IN
- **9.5** — Indicadores de cumprimento de providências · IN
- **9.6** — Indicadores de desempenho dos sistemas de supervisão e controle e dos serviços de telecomunicações · IN
- **9.7** — Indicadores de qualidade da energia elétrica da Rede Básica · IN
<!-- FIM da lista gerada -->
