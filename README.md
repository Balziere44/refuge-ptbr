# Refuge em português

Tradução do Refuge para português brasileiro, para quem ainda não lê inglês. É opcional: cada pessoa instala no próprio jogo, e nada muda para os outros.

![O aplicativo](imagens/app.png)

## Download pausado

Antivírus estão acusando o instalador, então ele saiu do ar enquanto preparamos um formato que não precisa de programa. Se você já baixou, não libere o arquivo no antivírus: apague e espere a próxima versão.

## O que fica em português

![Item e skill em português](imagens/jogo.png)

Descrições de itens e skills, random options, buffs e debuffs, conversas com NPCs, conquistas, títulos, avisos do servidor, janelas e menus.

Ficam em inglês os nomes de itens, skills, classes, monstros e mapas, para você conversar com todo mundo e achar tudo no site e no market. Alguns botões do jogo são imagens e também continuam em inglês.

## Como funciona

O aplicativo liga a tradução movendo o `ptbr.asi` da pasta `PTBR` para a pasta do jogo, e desliga devolvendo o arquivo. O módulo troca o texto em inglês pela tradução na memória do jogo, só na sua tela. Ele não manda nada para o servidor. O único arquivo do jogo que muda é a lista de conquistas, e o original fica guardado para a remoção.

Quando sai um patch, o que for novo aparece em inglês até a próxima atualização da tradução.

O código está aqui: o módulo em [modulo](modulo) e o aplicativo em [app](app). A pasta [dist](dist) é de onde o aplicativo baixa as atualizações: são só textos, nunca programas, e cada versão é assinada.

## Achou algo errado?

Mande um print para o Balziere no Discord do Refuge ou abra uma [issue](https://github.com/Balziere44/refuge-ptbr/issues).

Projeto de fã, gratuito e sem ligação oficial com o jogo.
