# Jogo Espacial

Documentação gerada pelo GPT. Codigo majoritariamente humano com revisão de IA. Algumas partes como sistema de Thread e display de menus do curses feitos com ajuda do Gepeto, teve como não.
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Jogo de combate e sobrevivência espacial desenvolvido em Python, com interface de texto no terminal utilizando `curses`. O projeto foi desenvolvido como trabalho acadêmico e combina gerenciamento de recursos, combate em tempo real e geração pseudoaleatória de inimigos.

## Objetivo

Após perder sua tripulação, o jogador precisa pilotar uma nave em uma região cercada por piratas espaciais. Para vencer, é necessário alcançar o portal de transporte no final do mapa ou destruir todos os inimigos. O valor da carga preservada é apresentado ao final de uma partida vitoriosa. A destruição do casco resulta em derrota.

## Como executar

Recomenda-se Python 3.12 e um terminal com suporte a cores e caracteres Unicode, preferencialmente em tela cheia (mínimo de 80 colunas por 24 linhas).

Clone o repositório:

```bash
git clone https://github.com/241032680/teste
cd teste/Jogo_Espacial
```

### Linux

O jogo utiliza módulos da biblioteca padrão do Python, incluindo `curses`.

```bash
python3 mvp_jogavel.py
```

### Windows

Instale a implementação de `curses` para Windows:

```powershell
py -m pip install windows-curses
py mvp_jogavel.py
```

## Controles

| Tecla | Ação |
| --- | --- |
| Setas | Navegar pelos menus |
| Enter | Selecionar uma opção |
| Esc | Voltar ao menu anterior |
| Q | Termina / Reinicia Audio |
| M / F2 | Expandir ou recolher o mapa |
| I / F3 | Exibir ou ocultar o inventário |
| S | Exibir ou ocultar o status dos componentes |
| O | Ativar ou desativar o overclock |
| R | Recarregar as armas |
| C | Abrir o menu de reparos |
| P | Procurar ponto fraco de um inimigo |
| E | Alterar a distribuição de energia |
| D | Desviar |
| A | Acelerar |
| V | Procura Ponto fraco em um inimigo |
| Del / F12 | Encerrar o jogo |

Os disparos de torreta e torpedo são selecionados pelo menu principal. A tela final permanece visível por 10 segundos, podendo ser encerrada antecipadamente com Del ou F12.

## Mecânicas

- **Combate:** as ações do jogador possuem tempos próprios de execução. Os inimigos agem a cada ciclo, independentemente dos comandos do jogador.
- **Armamento:** a torreta é mais eficaz contra o casco, enquanto os torpedos causam mais dano aos escudos. As armas possuem, respectivamente, oito e cinco cargas antes da recarga.
- **Distribuição de energia:** quatro modos permitem priorizar escudos, propulsores ou torretas em detrimento de outros atributos, além do modo padrão.
- **Movimentação:** o mapa possui 400 casas, organizadas em 20 linhas e 20 colunas. A nave avança de acordo com sua velocidade, enquanto os inimigos a perseguem.
- **Avarias e reparos:** danos ao casco afetam os componentes da nave, comprometendo velocidade, defesa, armamento e carga. O reparo manual depende da gravidade do dano recebido; o autoreparo recupera HP a cada ciclo.
- **Overclock:** aumenta a capacidade dos escudos e dobra a velocidade, mas apresenta um risco crescente de destruir o gerador de energia.
- **Pontos fracos:** marcar um inimigo aumenta o dano causado a ele e prejudica a regeneração de seu escudo por 12 ciclos.
- **Inventário e reforços:** a carga tem valor variável e pode ser perdida em decorrência de avarias no armazém. Novos inimigos podem surgir durante a partida.

## Implementação

O código segue uma arquitetura predominantemente procedural. O estado da partida é mantido em dicionários, e os menus são representados por estruturas `opt`, com ações e submenus associados.

O relógio utiliza `threading.Thread` e `time.monotonic()`, com frequência de referência de 50 frames por segundo e ciclos de 256 frames (5,12 segundos). A thread secundária atualiza apenas o contador temporal. A thread principal processa os ciclos, as ações pendentes, as entradas do usuário e a renderização da interface, evitando alterações concorrentes no estado do jogo e no `curses`.

As ações demoradas são agendadas pela função `timer()`, que registra seu prazo de conclusão e o efeito correspondente. Durante a execução, os comandos do jogador são bloqueados, mas o relógio, o display e os ciclos continuam ativos.

A geração pseudoaleatória utiliza uma implementação própria de um gerador linear congruente (LCG), combinada com operações bit a bit e valores de `id()`. O projeto também implementa uma aproximação polinomial da função seno utilizada na geração de valores do jogo.
