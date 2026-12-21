# regulacao-transmissao-aneel-ons

Skill do Claude que responde perguntas sobre a regulação da transmissão de energia elétrica no Brasil, usando **somente a versão vigente** de quatro acervos oficiais:

| Acervo | Fonte oficial |
|---|---|
| ANEEL — Regras dos Serviços de Transmissão (RSTE, REN 905/2020) | https://www.gov.br/aneel/pt-br/centrais-de-conteudos/procedimentos-regulatorios/regras-de-transmissao |
| ONS — Procedimentos de Rede vigentes | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/vigentes |
| ONS — Manual de Procedimentos da Operação (MPO) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/mpo |
| ONS — Referências (casos de referência) | https://www.ons.org.br/paginas/sobre-o-ons/procedimentos-de-rede/referencias |

> **Aviso importante.** Esta skill é uma ferramenta de apoio à consulta. Ela **não substitui a leitura das normas oficiais** nem constitui parecer jurídico ou regulatório. Antes de usar uma resposta para contestar apuração, programar intervenção, responder ao ONS ou à ANEEL, confira o texto no documento oficial vigente. Este projeto não tem vínculo com a ANEEL nem com o ONS.

## O que a skill faz

Quando você faz uma pergunta regulatória ou operativa, a skill segue um fluxo fixo:

1. **Classifica a pergunta** e escolhe os documentos pelo mapa de temas (por exemplo, Parcela Variável → RSTE Módulo 4 + Submódulo 6.7 + Submódulo 8.3).
2. **Confirma a vigência**: para os Procedimentos de Rede, o script `resolver_vigente.py` escolhe a revisão já vigente de cada tipo de documento (RS, OP, PR, CR, RQ, IN…) e marca as revisões programadas e superadas.
3. **Lê o texto vigente** no PDF oficial, em vez de responder de memória.
4. **Resolve conflitos pela hierarquia**: RSTE (ANEEL) > Procedimentos de Rede > MPO > Referências.
5. **Responde com citação verificável**: resposta direta, depois o fundamento com acervo, documento, tipo, revisão, data de vigência e item, com um trecho curto entre aspas e o link do PDF lido.

Ela se recusa a usar fontes fora desses quatro acervos. Se a resposta depender de outro documento (contrato de concessão, despacho, nota técnica, versão histórica), ela avisa e diz qual documento seria necessário.

## Conteúdo

```
regulacao-transmissao-aneel-ons/
├── SKILL.md                         # instruções da skill (fluxo, formato, limites)
├── references/
│   ├── aneel-rste.md                # índice dos 6 módulos da RSTE e revisões vigentes
│   ├── ons-procedimentos-de-rede.md # índice dos Procedimentos de Rede
│   ├── pr_vigentes.tsv              # submódulo, tipo, revisão, vigência e arquivo
│   ├── ons-mpo.md                   # como navegar o MPO e as MOPs
│   ├── ons-referencias.md           # pacotes de referência dos SM 2.3 e 2.11
│   └── mapa-temas.md                # tema → documentos
└── scripts/
    └── resolver_vigente.py          # escolhe a revisão vigente por data
```

Os arquivos de referência contêm **apenas índices, metadados e links** para os documentos oficiais. O texto das normas não é redistribuído aqui: a skill lê os PDFs diretamente nos sites da ANEEL e do ONS.

## Como instalar

### No Claude (app ou web)

1. Baixe o arquivo `.zip` (ou `.skill`) da página de **Releases** deste repositório, ou compacte a pasta `regulacao-transmissao-aneel-ons/` em um `.zip`.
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
- Python 3 para o script `resolver_vigente.py` (só biblioteca padrão).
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

## Limites

- **Só a versão vigente.** A skill não responde sobre regras históricas. Para isso, consulte a página "Histórico" do ONS ou a pasta "Todas as versões" da ANEEL.
- **Índices com data.** Os índices são um retrato de **20/12/2026**. Depois de cerca de 60 dias, a skill volta às páginas oficiais para conferir a vigência antes de citar. Documentos do MPO são sempre conferidos na hora.
- **Só os quatro acervos.** Contratos de concessão, despachos, notas técnicas e outras resoluções ficam fora. Valores como a RAP de uma concessão não estão nos acervos.
- **Não lê o que não consegue abrir.** Se não conseguir abrir um PDF da ANEEL, a skill não cita o item e pede o arquivo.
- **Ambiguidades.** Quando o texto é ambíguo (por exemplo, "90 dias" sem dizer se úteis ou corridos), a skill aponta a dúvida em vez de presumir.
- **Não é parecer jurídico.** Em disputa formal (contestação de PV, impugnação, recurso à ANEEL), valide com o jurídico ou o regulatório da sua empresa.

## Como atualizar os índices

1. Abra a página de Procedimentos de Rede vigentes num navegador, expanda módulos e submódulos e registre, para cada documento: submódulo, tipo, revisão, vigência e nome do arquivo do link "Baixar".
2. Atualize `references/pr_vigentes.tsv` e os outros arquivos de referência que mudaram.
3. Atualize a linha "Instantâneo levantado em" no topo de cada arquivo de referência.
4. Registre a mudança no `CHANGELOG.md`.

Contribuições são bem-vindas por issue ou pull request, sempre com o link do documento oficial que justifica a mudança.

## Licença

O código e os textos próprios deste repositório estão sob a licença MIT (veja `LICENSE`). A licença **não** se aplica às normas e documentos da ANEEL e do ONS, que pertencem aos seus titulares e devem ser consultados nas fontes oficiais.
