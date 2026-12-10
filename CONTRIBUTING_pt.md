# Como contribuir com Puerto Bravo

Estas são as orientações de contribuição do autor, traduzidas do [original em espanhol](CONTRIBUTING.md).

> **Resumo.** Esta tradução é um resumo: faltam, por exemplo, as regras dos truques, de `tr()` e do gênero dos textos, e a norma de arquitetura. Para programar, a referência é o [original em espanhol](CONTRIBUTING.md), o capítulo para desenvolvedores do README em [espanhol](README.md) ou [inglês](README_en.md) e o [AGENTS.md](AGENTS.md).

Obrigado por querer ajudar. Não é preciso saber programar: neste momento, a maior necessidade é de sons.

## Sons: a ajuda mais valiosa

Os sons do jogo podem melhorar bastante, e isso faz muita diferença em um jogo feito para ser ouvido. Você pode ajudar de três formas:

- Um som avulso: substitua o arquivo em `data\sonidos\por_defecto` e informe qual alterou.
- Um pacote completo ou parcial: crie uma pasta dentro de `data\sonidos` com os sons que quiser trocar. Os sons ausentes usam os arquivos originais.
- Conte quais sons incomodam, confundem ou são difíceis de distinguir.

A guia `data\docs\cambiar_sonidos_pt.html` descreve os sons e explica como preparar cada tipo. Dois pontos importantes:

- Os efeitos devem ser mono, pois o jogo os posiciona ao redor do jogador. Os sons ambientes (`amb_...`) e a chuva permanecem em estéreo.
- Só podem ser incluídos sons que possam ser distribuídos livremente: gravados por você, de domínio público ou com licença CC0. Informe a origem de cada um.

## Vozes

Qualquer missão pode ter vozes gravadas. No editor de mods, Ctrl G gera o roteiro: cada frase, quem a diz e o nome do arquivo correspondente. Grave com sua voz ou com vozes sintéticas que você tenha autorização para usar. Não são aceitas vozes clonadas de pessoas reais nem retiradas de outros jogos ou filmes.

## Mods

Com `EditorMods.exe`, você cria lugares, missões, veículos, armas e cidades inteiras sem programar. O conteúdo precisa ser original: não são aceitos mods que copiem mapas, personagens, nomes ou missões de outros jogos.

## Relatar uma falha

Abra uma issue e anexe a pasta compactada da sessão em que ocorreu a falha. Ela fica em `data\logs`, com uma pasta por sessão, e não contém dados pessoais. Se perceber algo estranho durante o jogo, pressione F12 para deixar uma marca no registro.

## Código

- Python 3.15. `entorno.bat` cria o ambiente e `python -m pytest pruebas` executa os testes, que devem continuar passando.
- A acessibilidade é obrigatória: tudo que for novo precisa ser falado, ter seu som e funcionar apenas com teclado.
- Toda mudança percebida pelo jogador deve ser registrada nas novidades, `data\docs\novedades_<idioma>.html` (`novedades_es.html`, `novedades_en.html`...), e no manual.
- Dados do jogador não devem aparecer no registro: use `registro.privado()` ou `registro.ocultar()`.
- O README explica a estrutura, a compilação e a publicação.

## Arquitetura: a norma desde a 1.8.5

O jogo cresceu depressa e `Partida` chegou a herdar de 102 classes que compartilham o mesmo `self`. Para que cada mecânica nova não custe mais que a anterior, desde a 1.8.5 vale esta norma, verificada por `pruebas/test_arquitectura.py`:

1. **Nenhuma mecânica nova é adicionada como outra classe base de `Partida`.** Cada uma é um subsistema: uma classe com seu código e poucos métodos públicos, que herda de `Subsistema` e se registra com `@registrar` (em `juego/subsistemas.py`). A partida cria um de cada em `p.sis.<nome>`. Para falar com outro, chame-o por `p.sis.<nome>`.
2. **As mecânicas se avisam por eventos, sem chamar umas às outras diretamente.** Cada partida tem seu barramento em `p.eventos` (`juego/eventos.py`): `p.eventos.escuchar("dia_nuevo", funcao)` e `p.eventos.emitir("dia_nuevo", dia=...)`. Todo evento emitido é explicado no cabeçalho de `eventos.py`, com o que leva.
3. **O que uma mecânica guarda do jogador não é adicionado solto em `Jugador`.** Vai num `Estado` (também em `subsistemas.py`), em `j.<nome>`. O estado declara seus campos com a chave que têm no jogo salvo, e `Jugador.a_dict()` e `de_dict()` os salvam e leem sozinhos. No arquivo ficam soltos, como antes, então os jogos salvos e os personagens dos servidores são lidos igual por qualquer versão.
4. **Nenhum arquivo de `juego/` passa de 2000 linhas**, e os que já passavam não crescem. Para dividir um sem mudar nada do que faz existe `herramientas/partir_modulo.py`: move as funções para módulos novos, o original volta a importá-las e tudo continua com o mesmo nome. O que é alterado de fora (uma pasta, uma variável) tem que viver num só módulo.

As mecânicas antigas passam para esse modelo quando for preciso mexer nelas de qualquer forma. A primeira foi a loteria: o subsistema está em `loteria.py` e o estado em `estado_loteria.py`. É o exemplo a copiar.

## O que falta

O trabalho pendente está no `README.md` e nas issues abertas. As maiores necessidades mencionadas pelo autor são sons, tradução para inglês e jogo on-line sem abrir portas.
